import copy
import hashlib
import json
import os
import shutil
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from . import auth
from .arbiter import CitationInvalid
from .ingestion import inspect_file, resolve_allowed, sanitize_svg
from .letters import letter_pdf
from .models import Claim, Incident, Policy
from .pipeline import load_example
from .repository import Repository
from .settings import DATA, MODE, ROOT, RULES, STORAGE
from .vision_models import availability as yolo_availability
from .workflow_repository import WorkflowConflict, utcnow
from .workflow_service import AnalysisWorker, perform_job, seed_policies

repository=Repository()


def import_example(identifier):
    claim,policy,base=load_example(identifier)
    folder=STORAGE/'raw'/identifier
    folder.mkdir(parents=True,exist_ok=True)
    refs=[]
    for i,ref in enumerate(claim['attachments']):
        reference=ref['path'] if isinstance(ref,dict) else ref
        source=resolve_allowed(base,reference,DATA)
        dest=folder/(str(i)+source.suffix.lower())
        if not dest.exists(): shutil.copy2(source,dest)
        refs.append(dest.name)
    claim['attachments']=refs
    repository.put_claim(identifier,{'claim':claim,'policy':policy,'folder':str(folder),'synthetic_example':True})


@asynccontextmanager
async def lifespan(app):
    repository.initialize()
    auth.bootstrap_manager(repository)
    seed_policies(repository)
    for identifier in ['CLM-SYN-001','CLM-SYN-002','CLM-SYN-003','CLM-SYN-004','CLM-DEMO-001']: import_example(identifier)
    worker=AnalysisWorker(repository)
    if os.getenv('WORKER_ENABLED','true')=='true': worker.start()
    try: yield
    finally: worker.stop()


app=FastAPI(title='VeriClaim · CELLUNOVA',version='1.1.0',lifespan=lifespan)


def principal(request:Request): return auth.authenticate(request,repository)


def authorize(user=Depends(principal)):
    auth.require_manager(user)
    return user


@app.middleware('http')
async def security_headers(request,call_next):
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Cache-Control']='no-store'
    return response


@app.exception_handler(ValidationError)
async def invalid_model(request,exc):
    return JSONResponse(status_code=422,content={'detail':'invalid_input: dossier ou police invalide'})


@app.exception_handler(KeyError)
async def not_found(request,exc):
    return JSONResponse(status_code=404,content={'detail':'Dossier ou résultat absent'})


@app.exception_handler(WorkflowConflict)
async def workflow_conflict(request,exc):
    return JSONResponse(status_code=409,content={'detail':str(exc)})


@app.exception_handler(CitationInvalid)
async def invalid_citation(request,exc):
    return JSONResponse(status_code=422,content={'detail':'citation_invalid: sortie rejetée, aucune lettre définitive'})


@app.get('/health')
def health():
    try: repository.healthy()
    except Exception: raise HTTPException(503,'database_unavailable')
    yolo=yolo_availability()
    return {'status':'ok','profile':'HACKATHON_AXA','mode':MODE,'features':{'documents':'TXT/PDF local','ocr_configured':os.getenv('PADDLE_OCR_ENABLED','false')=='true' and bool(os.getenv('PADDLE_API_URL')),'vision':'qualité locale ; modèle optionnel','gemini_configured':bool(os.getenv('GEMINI_API_KEY')),'yolo_configured':yolo['configured'],'yolo_model':yolo.get('model_id'),'audio':os.getenv('AUDIO_MODE','disabled'),'retrieval':'BM25'+('/E5 local configuré' if os.getenv('E5_MODEL_PATH') else ''),'access':'sessions_client_manager','workflow':'révisions, compléments, validation, file persistante'}}


class Credentials(BaseModel):
    model_config=ConfigDict(extra='forbid')
    username:str=Field(pattern=r'^[a-z0-9._-]{3,60}$')
    password:str=Field(min_length=10,max_length=128)


def session_response(user):
    public={key:user[key] for key in ('user_id','username','role')}
    response=JSONResponse(public)
    response.set_cookie(auth.COOKIE,auth.new_session(repository,user),max_age=43200,httponly=True,samesite='strict',secure=os.getenv('COOKIE_SECURE','false')=='true')
    return response


@app.post('/auth/register')
def register(body:Credentials,request:Request):
    auth.check_origin(request)
    if repository.user_by_name(body.username): raise HTTPException(409,'Identifiant déjà utilisé')
    user=repository.create_user(body.username,auth.password_hash(body.password))
    seed_policies(repository,user['user_id'])
    return session_response(user)


@app.post('/auth/login')
def login(body:Credentials,request:Request):
    auth.check_origin(request)
    user=repository.user_by_name(body.username)
    encoded=user['password_hash'] if user else auth.password_hash('unknown-account-placeholder')
    if not auth.password_matches(body.password,encoded) or not user: raise HTTPException(401,'Identifiants invalides')
    return session_response(user)


@app.post('/auth/logout')
def logout(request:Request,user=Depends(principal)):
    token=request.cookies.get(auth.COOKIE,'')
    if token: repository.delete_session(hashlib.sha256(token.encode()).hexdigest())
    response=JSONResponse({'logged_out':True})
    response.delete_cookie(auth.COOKIE)
    return response


@app.get('/auth/me')
def me(user=Depends(principal)): return user


@app.get('/policies')
def policies(user=Depends(principal)):
    return repository.policies(user['user_id'],all_policies=user['role']=='manager')


@app.get('/claims')
def claims(user=Depends(principal)):
    items=[]
    for item in repository.list_claims():
        workflow=repository.workflow(item['claim_id'])
        if user['role']=='manager' or workflow['owner_id']==user['user_id']: items.append(item|{'workflow':workflow})
    return items


@app.post('/examples/{identifier}',dependencies=[Depends(authorize)])
def example(identifier:str):
    import_example(identifier)
    return {'claim_id':identifier}


async def save_files(folder,files,existing=()):
    if len(files)+len(existing)>RULES['max_files']: raise HTTPException(413,'Trop de pièces')
    folder.mkdir(parents=True,exist_ok=True)
    refs=[]
    total=sum(resolve_allowed(folder,ref,STORAGE/'raw').stat().st_size for ref in existing)
    try:
        for upload in files:
            suffix=Path(upload.filename or '').suffix.lower()
            path=folder/(str(uuid.uuid4())+suffix)
            data=await upload.read(RULES['max_file_bytes']+1)
            total+=len(data)
            if len(data)>RULES['max_file_bytes'] or total>RULES['max_total_bytes']: raise HTTPException(413,'Pièces trop volumineuses')
            with path.open('xb') as output: output.write(data)
            refs.append(path.name)
            try: inspect_file(path)
            except Exception: raise HTTPException(422,'invalid_input: format ou signature de pièce invalide')
        return refs
    except Exception:
        for ref in refs: (folder/ref).unlink(missing_ok=True)
        raise


@app.post('/claims')
async def upload(claim:str=Form(...),policy:str=Form('{}'),files:list[UploadFile]=File(default=[]),synthetic_data:bool=Form(False),remote_consent:bool=Form(False),user=Depends(principal)):
    if len(claim)>100000 or len(policy)>20000: raise HTTPException(413,'invalid_input: limites dépassées')
    try:
        raw=json.loads(claim); pol=json.loads(policy)
        if not isinstance(raw,dict) or not isinstance(pol,dict): raise ValueError()
        parsed=Claim.model_validate(raw)
        if parsed.attachments: raise ValueError('paths')
    except (ValueError,TypeError): raise HTTPException(422,'invalid_input: JSON ou chemins invalides')
    if user['role']=='client':
        if pol or raw.get('policy'): raise HTTPException(403,'La police est issue du registre, elle ne peut pas être modifiée.')
        registered=repository.policy(parsed.policy_id)
        if registered['owner_id']!=user['user_id']: raise HTTPException(404,'Police absente')
        pol=registered['policy']
    elif not pol: pol=repository.policy(parsed.policy_id)['policy'] if parsed.policy_id else raw.get('policy')
    Policy.model_validate(pol)
    try: repository.get_claim(parsed.claim_id)
    except KeyError: pass
    else: raise HTTPException(409,'Identifiant déjà présent')
    folder=STORAGE/'raw'/str(uuid.uuid4())
    refs=await save_files(folder,files)
    raw=parsed.model_dump(mode='json',exclude_none=True)
    raw['attachments']=refs
    payload={'claim':raw,'policy':pol,'folder':str(folder),'synthetic_example':False,'synthetic_data':synthetic_data,'remote_consent':remote_consent,'owner_id':user['user_id'] if user['role']=='client' else None}
    if not repository.put_claim(parsed.claim_id,payload): raise HTTPException(409,'Identifiant déjà présent')
    repository.event(parsed.claim_id,'claim.received',{'pieces':len(refs)},actor_id=user['user_id'])
    return {'claim_id':parsed.claim_id,'state':'received','missing_evidence':not refs}


@app.get('/claims/{identifier}')
def claim_detail(identifier:str,user=Depends(principal)):
    workflow=auth.claim_access(repository,identifier,user)
    payload=repository.get_claim(identifier)
    reviews=[{k:r[k] for k in ('review_id','revision','run_id','approved_at','reason')} for r in repository.reviews(identifier)]
    return {'claim':payload['claim'],'policy':payload['policy'],'workflow':workflow,'complements':repository.complements(identifier),'reviews':reviews,'jobs':repository.jobs(identifier),'corrections':repository.history(identifier) if user['role']=='manager' else [],'synthetic_data':payload.get('synthetic_data',False),'remote_consent':payload.get('remote_consent',False)}


@app.post('/claims/{identifier}/jobs')
def enqueue(identifier:str,user=Depends(principal)):
    workflow=auth.claim_access(repository,identifier,user)
    if workflow['state']=='needs_information': raise WorkflowConflict('Répondez à la demande de complément avant de relancer.')
    job=repository.enqueue(identifier,user['user_id'])
    return {k:v for k,v in job.items() if k!='payload'}


@app.post('/claims/{identifier}/analyze')
def run(identifier:str,user=Depends(authorize)):
    auth.claim_access(repository,identifier,user)
    queued=repository.enqueue(identifier,user['user_id'])
    with repository.connection() as conn:
        cursor=repository.execute(conn,"UPDATE jobs SET state='running',attempts=attempts+1,started_at=? WHERE job_id=? AND state='queued'",(utcnow(),queued['job_id']))
        if cursor.rowcount!=1: raise WorkflowConflict('Analyse déjà prise en charge ; consultez sa progression.')
    value=perform_job(repository,repository.job(queued['job_id']))
    if value is None: raise HTTPException(422,'analysis_failed: consultez les événements du dossier')
    return value


@app.get('/claims/{identifier}/events')
def events(identifier:str,after:int=0,user=Depends(principal)):
    auth.claim_access(repository,identifier,user)
    values=repository.events(identifier,after)
    if user['role']=='client':
        for value in values: value.pop('actor_id',None)
    return values


def visible_result(identifier,user):
    workflow=auth.claim_access(repository,identifier,user)
    if workflow['state'] in ('queued','analyzing'): raise WorkflowConflict('Analyse en cours ; la proposition précédente est archivée.')
    if user['role']=='client' and workflow['state']!='approved': raise WorkflowConflict('La décision doit être validée par un gestionnaire.')
    value=repository.latest(identifier)
    if value.get('revision',1)!=workflow['revision'] or value['run_id']!=workflow['active_run_id']: raise WorkflowConflict('Analyse de cette révision en attente.')
    return value


@app.get('/claims/{identifier}/result')
def result(identifier:str,user=Depends(principal)):
    value=visible_result(identifier,user)
    if user['role']=='client': return {'decision':{k:v for k,v in value['decision'].items() if not k.startswith('fraud')},'run_id':value['run_id'],'revision':value.get('revision',1)}
    return value


@app.get('/claims/{identifier}/evidence')
def evidence(identifier:str,user=Depends(authorize)): return visible_result(identifier,user)['snapshot']


@app.get('/claims/{identifier}/sources/{piece_id}')
def source(identifier:str,piece_id:str,user=Depends(principal)):
    auth.claim_access(repository,identifier,user)
    payload=repository.get_claim(identifier)
    try: index=int(piece_id.removeprefix('piece-'))
    except ValueError: raise HTTPException(404,'Pièce absente')
    refs=payload['claim']['attachments']
    if not piece_id.startswith('piece-') or index<0 or index>=len(refs): raise HTTPException(404,'Pièce absente')
    path=resolve_allowed(Path(payload['folder']),refs[index],STORAGE/'raw')
    inspect_file(path)
    media={'.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.txt':'text/plain; charset=utf-8','.pdf':'application/pdf','.wav':'audio/wav','.mp3':'audio/mpeg','.m4a':'audio/mp4'}.get(path.suffix.lower(),'application/octet-stream')
    data=sanitize_svg(path.read_bytes()) if path.suffix.lower()=='.svg' else path.read_bytes()
    return Response(data,media_type=media,headers={'Content-Security-Policy':"sandbox; default-src 'none'; style-src 'unsafe-inline'",'Content-Disposition':f'inline; filename="piece{path.suffix.lower()}"'})


@app.get('/claims/{identifier}/evidence/{evidence_id}/source')
def evidence_source(identifier:str,evidence_id:str,user=Depends(authorize)):
    latest=visible_result(identifier,user)
    ev=next((e for e in latest['snapshot']['evidences'] if e['evidence_id']==evidence_id),None)
    if not ev: raise HTTPException(404,'Preuve absente')
    ref=ev['source_ref'].split('#')[0]
    piece=next((p for p in latest['attachments'] if p['name']==ref),None)
    if piece: return source(identifier,piece['id'],user)
    if ref=='claim.json': return JSONResponse(repository.get_claim(identifier)['claim'])
    if ref=='policies.json': return JSONResponse(repository.get_claim(identifier)['policy'])
    if ref=='auto-policy-synthetic.md': return Response((DATA/'synthetic-dataset/contracts/auto-policy-synthetic.md').read_text(encoding='utf-8'),media_type='text/plain; charset=utf-8')
    return JSONResponse({'source_ref':ev['source_ref'],'claim':ev['claim'],'attributes':ev['attributes']})


class Complement(BaseModel):
    message:str=Field(min_length=5,max_length=3000)
    fields:list[str]=Field(min_length=1,max_length=8)


@app.post('/claims/{identifier}/complements')
def complement(identifier:str,body:Complement,user=Depends(authorize)):
    auth.claim_access(repository,identifier,user)
    allowed={'description','date','estimated_amount_eur','vehicle','zone','estimate','photo','audio'}
    if any(field not in allowed for field in body.fields): raise HTTPException(422,'Champ de complément non pris en charge')
    return {'request_id':repository.request_complement(identifier,user['user_id'],body.message,body.fields)}


class Revision(BaseModel):
    model_config=ConfigDict(extra='forbid')
    expected_version:int=Field(ge=1)
    reason:str=Field(min_length=5,max_length=3000)
    incident:dict=Field(default_factory=dict)
    keep_attachments:list[str]|None=None
    synthetic_data:bool=False
    remote_consent:bool=False

    @model_validator(mode='after')
    def incident_fields(self):
        if set(self.incident)-set(Incident.model_fields): raise ValueError('Unknown incident fields')
        Incident.model_validate(self.incident)
        return self


@app.post('/claims/{identifier}/revisions')
async def revision(identifier:str,change:str=Form(...),files:list[UploadFile]=File(default=[]),user=Depends(principal)):
    current=auth.claim_access(repository,identifier,user)
    if len(change)>30000: raise HTTPException(413,'Modification trop volumineuse')
    try: body=Revision.model_validate_json(change)
    except ValueError: raise HTTPException(422,'Modification invalide')
    if user['role']=='client' and current['state'] not in ('received','needs_information','failed'): raise WorkflowConflict('Le gestionnaire doit demander un complément avant une nouvelle modification.')
    if current['version']!=body.expected_version: raise WorkflowConflict('Version périmée ; rechargez le dossier.')
    payload=copy.deepcopy(repository.get_claim(identifier))
    original_refs=payload['claim']['attachments']
    kept=body.keep_attachments if body.keep_attachments is not None else original_refs
    if any(ref not in original_refs for ref in kept) or len(kept)!=len(set(kept)): raise HTTPException(422,'Pièces non enregistrées')
    payload['claim']['incident'].update(body.incident)
    if 'estimated_amount_eur' in body.incident: payload['claim'].pop('estimated_amount_eur',None)
    Claim.model_validate(payload['claim'])
    folder=Path(payload['folder'])
    added=await save_files(folder,files,kept)
    payload['claim']['attachments']=kept+added
    # A fresh revision never inherits remote consent, even from a trusted kit case.
    payload.update(synthetic_example=False,synthetic_data=body.synthetic_data,remote_consent=body.remote_consent)
    try: workflow=repository.revise(identifier,payload,user['user_id'],body.reason,body.expected_version)
    except Exception:
        for ref in added: (folder/ref).unlink(missing_ok=True)
        raise
    return {'workflow':workflow,'original_preserved':True}


class Approval(BaseModel):
    expected_version:int=Field(ge=1)
    run_id:str=Field(min_length=1,max_length=80)
    reason:str=Field(min_length=5,max_length=3000)


@app.post('/claims/{identifier}/approve')
def approve(identifier:str,body:Approval,user=Depends(authorize)):
    auth.claim_access(repository,identifier,user)
    value=repository.approve(identifier,body.run_id,user['user_id'],body.reason,body.expected_version)
    return {k:value[k] for k in ('review_id','revision','run_id','approved_at')}


@app.get('/claims/{identifier}/letter')
def letter(identifier:str,review_id:str|None=None,user=Depends(principal)):
    workflow=auth.claim_access(repository,identifier,user)
    review_id=review_id or workflow['approved_review_id']
    approval=next((r for r in repository.reviews(identifier) if r['review_id']==review_id),None)
    if review_id and not approval: raise HTTPException(404,'Validation absente')
    if user['role']=='client' and not approval: raise WorkflowConflict('Lettre disponible après validation du gestionnaire.')
    value=next(r for r in repository.run_history(identifier) if r['run_id']==approval['run_id']) if approval else visible_result(identifier,user)
    try: data=letter_pdf(value,approval)
    except ValueError: raise HTTPException(422,'citation_invalid: lettre refusée')
    filename='lettre-validee-vericlaim.pdf' if approval else 'projet-vericlaim.pdf'
    return Response(data,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="{filename}"'})


class Correction(BaseModel):
    note:str=Field(min_length=5,max_length=3000)
    proposed_decision:str=Field(pattern='^(covered|not_covered|undetermined)$')


@app.post('/claims/{identifier}/corrections')
def correction(identifier:str,body:Correction,user=Depends(authorize)):
    initial=visible_result(identifier,user)
    payload=body.model_dump()|{'original_run_id':initial['run_id'],'recorded_at':utcnow(),'actor':user['user_id']}
    return {'correction_id':repository.correct(identifier,payload),'original_preserved':True}


@app.get('/monitoring',dependencies=[Depends(authorize)])
def monitoring():
    from datetime import datetime
    jobs=repository.jobs()
    states={state:sum(j['state']==state for j in jobs) for state in ('queued','running','completed','failed')}
    durations=sorted((datetime.fromisoformat(j['finished_at'])-datetime.fromisoformat(j['started_at'])).total_seconds()*1000 for j in jobs if j['started_at'] and j['finished_at'])
    tokens=0;calls=0;agent_errors={}
    for value in repository.runs_by_ids([j['run_id'] for j in jobs if j['state']=='completed']):
        for evidence in value['snapshot']['evidences']:
            usage=evidence['attributes'].get('usage')
            if usage:
                tokens+=int(usage.get('totalTokenCount',0));calls+=1
        for error in value.get('errors',[]):
            code=error.split(':',1)[0]
            agent_errors[code]=agent_errors.get(code,0)+1
    return {'window':'100 derniers travaux','counts':states,'attempts':sum(j['attempts'] for j in jobs),'mean_ms':sum(durations)/len(durations) if durations else None,'p95_ms':durations[min(len(durations)-1,int(.95*len(durations)))] if durations else None,'jobs':jobs,'tokens_observed':tokens,'successful_remote_calls':calls,'agent_errors':agent_errors,'cost_eur':None,'cost_status':'non mesuré','models':{'yolo':yolo_availability().get('model_id'),'audio':os.getenv('AUDIO_MODE','disabled'),'retrieval':'E5 + BM25' if os.getenv('E5_MODEL_PATH') else 'BM25'}}


@app.get('/metrics',dependencies=[Depends(authorize)])
def metrics():
    path=Path(os.getenv('RESULTS_PATH',str(ROOT/'results')))/'metrics.json'
    return json.loads(path.read_text()) if path.is_file() else {'status':'not_measured'}
