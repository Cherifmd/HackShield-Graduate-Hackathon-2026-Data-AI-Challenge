import json
import os
import secrets
import shutil
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field, ValidationError

from .ingestion import inspect_file, resolve_allowed, sanitize_svg
from .arbiter import CitationInvalid
from .letters import letter_pdf
from .vision_models import availability as yolo_availability
from .models import Claim, Policy
from .pipeline import analyze, load_example
from .repository import Repository
from .settings import DATA, MODE, ROOT, RULES, STORAGE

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
    for identifier in ['CLM-SYN-001','CLM-SYN-002','CLM-SYN-003','CLM-SYN-004','CLM-DEMO-001']:
        import_example(identifier)
    yield


app=FastAPI(title='VeriClaim · CELLUNOVA',version='1.0.0',lifespan=lifespan)


def authorize(request:Request):
    configured=os.getenv('APP_ACCESS_TOKEN','')
    if configured:
        supplied=request.headers.get('authorization','')
        if not secrets.compare_digest(supplied,'Bearer '+configured):
            raise HTTPException(401,'Accès gestionnaire requis')
    # Without token: local demonstration only, ports bound to loopback in Compose.
    elif request.client and request.client.host not in ('127.0.0.1','::1','testclient'):
        # The web proxy reaches API over the internal Compose network using a fixed demo header.
        if request.headers.get('x-vericlaim-local')!='web-demo':
            raise HTTPException(401,'Démonstration locale uniquement')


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


@app.exception_handler(CitationInvalid)
async def invalid_citation(request,exc):
    return JSONResponse(status_code=422,content={'detail':'citation_invalid: sortie rejetée, aucune lettre définitive'})


@app.get('/health')
def health():
    try: repository.healthy()
    except Exception: raise HTTPException(503,'database_unavailable')
    return {'status':'ok','profile':'HACKATHON_AXA','mode':MODE,'features':{'documents':'TXT/PDF local','vision':'qualité locale ; modèle optionnel','gemini_configured':bool(os.getenv('GEMINI_API_KEY')),'yolo_configured':yolo_availability()['configured'],'yolo_model':yolo_availability().get('model_id'),'audio':os.getenv('AUDIO_MODE','disabled'),'retrieval':'BM25'+('/E5 local' if os.getenv('E5_MODEL_PATH') else ''),'access':'token' if os.getenv('APP_ACCESS_TOKEN') else 'local_demo'}}


@app.get('/claims',dependencies=[Depends(authorize)])
def claims(): return repository.list_claims()


@app.post('/examples/{identifier}',dependencies=[Depends(authorize)])
def example(identifier:str):
    import_example(identifier)
    return {'claim_id':identifier}


@app.post('/claims',dependencies=[Depends(authorize)])
async def upload(claim: str=Form(...),policy: str=Form('{}'),files: list[UploadFile]=File(default=[])):
    if len(claim)>100000 or len(policy)>20000 or len(files)>RULES['max_files']:
        raise HTTPException(413,'invalid_input: limites dépassées')
    try:
        raw=json.loads(claim); pol=json.loads(policy)
        if not isinstance(raw,dict) or not isinstance(pol,dict): raise ValueError()
        parsed=Claim.model_validate(raw)
        if pol: Policy.model_validate(pol)
    except (ValueError,TypeError): raise HTTPException(422,'invalid_input: JSON invalide')
    # Submitted paths never grant access to server files.
    if parsed.attachments:
        raise HTTPException(422,'invalid_input: joindre des fichiers ; chemins libres interdits')
    try: repository.get_claim(parsed.claim_id)
    except KeyError: pass
    else: raise HTTPException(409,'Identifiant déjà présent')
    folder=STORAGE/'raw'/str(uuid.uuid4()); folder.mkdir(parents=True)
    refs=[]; total=0
    for f in files:
        suffix=Path(f.filename or '').suffix.lower()
        path=folder/(str(uuid.uuid4())+suffix)
        data=await f.read(RULES['max_file_bytes']+1)
        total+=len(data)
        if len(data)>RULES['max_file_bytes'] or total>RULES['max_total_bytes']:
            raise HTTPException(413,'invalid_input: pièces trop volumineuses')
        path.write_bytes(data)
        try: inspect_file(path)
        except Exception: raise HTTPException(422,'invalid_input: format ou signature de pièce invalide')
        refs.append(path.name)
    raw['attachments']=refs
    if not repository.put_claim(parsed.claim_id,{'claim':raw,'policy':pol or raw.get('policy'),'folder':str(folder),'synthetic_example':False}):
        raise HTTPException(409,'Identifiant déjà présent')
    return {'claim_id':parsed.claim_id,'state':'received','missing_evidence':not refs}


@app.get('/claims/{identifier}',dependencies=[Depends(authorize)])
def claim_detail(identifier:str):
    payload=repository.get_claim(identifier)
    return {'claim':payload['claim'],'policy':payload['policy'],'corrections':repository.history(identifier)}


@app.post('/claims/{identifier}/analyze',dependencies=[Depends(authorize)])
def run(identifier:str):
    payload=repository.get_claim(identifier)
    result=analyze(payload['claim'],payload['policy'],Path(payload['folder']),allowed_root=STORAGE/'raw',mode=MODE,approved_synthetic_example=payload.get('synthetic_example',False))
    result['analyzed_at']=datetime.now(timezone.utc).isoformat()
    repository.append_run(identifier,result)
    return result


@app.get('/claims/{identifier}/result',dependencies=[Depends(authorize)])
def result(identifier:str): return repository.latest(identifier)


@app.get('/claims/{identifier}/evidence',dependencies=[Depends(authorize)])
def evidence(identifier:str): return repository.latest(identifier)['snapshot']


@app.get('/claims/{identifier}/sources/{piece_id}',dependencies=[Depends(authorize)])
def source(identifier:str,piece_id:str):
    payload=repository.get_claim(identifier)
    latest=repository.latest(identifier)
    piece=next((p for p in latest['attachments'] if p['id']==piece_id),None)
    if not piece or piece['category']=='invalid': raise HTTPException(404,'Pièce absente')
    path=resolve_allowed(Path(payload['folder']),piece['reference'],STORAGE/'raw')
    info=inspect_file(path)
    media={'.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.txt':'text/plain; charset=utf-8','.pdf':'application/pdf'}.get(path.suffix.lower(),'application/octet-stream')
    data=sanitize_svg(path.read_bytes()) if path.suffix.lower()=='.svg' else path.read_bytes()
    return Response(data,media_type=media,headers={'Content-Security-Policy':"sandbox; default-src 'none'; style-src 'unsafe-inline'",'Content-Disposition':f'inline; filename="piece{path.suffix.lower()}"'})


@app.get('/claims/{identifier}/evidence/{evidence_id}/source',dependencies=[Depends(authorize)])
def evidence_source(identifier:str,evidence_id:str):
    latest=repository.latest(identifier)
    ev=next((e for e in latest['snapshot']['evidences'] if e['evidence_id']==evidence_id),None)
    if not ev: raise HTTPException(404,'Preuve absente')
    # Exact registered evidence reference only; no user-supplied filesystem path.
    ref=ev['source_ref'].split('#')[0]
    piece=next((p for p in latest['attachments'] if p['name']==ref),None)
    if piece: return source(identifier,piece['id'])
    if ref=='claim.json': return JSONResponse(repository.get_claim(identifier)['claim'])
    if ref=='policies.json': return JSONResponse(repository.get_claim(identifier)['policy'])
    if ref=='auto-policy-synthetic.md':
        return Response((DATA/'synthetic-dataset/contracts/auto-policy-synthetic.md').read_text(encoding='utf-8'),media_type='text/plain; charset=utf-8')
    return JSONResponse({'source_ref':ev['source_ref'],'claim':ev['claim'],'attributes':ev['attributes']})


@app.get('/claims/{identifier}/letter',dependencies=[Depends(authorize)])
def letter(identifier:str):
    try: data=letter_pdf(repository.latest(identifier))
    except ValueError: raise HTTPException(422,'citation_invalid: projet de lettre refusé')
    return Response(data,media_type='application/pdf',headers={'Content-Disposition':'attachment; filename="projet-vericlaim.pdf"'})


class Correction(BaseModel):
    note: str=Field(min_length=5,max_length=3000)
    proposed_decision: str=Field(pattern='^(covered|not_covered|undetermined)$')


@app.post('/claims/{identifier}/corrections',dependencies=[Depends(authorize)])
def correction(identifier:str,body:Correction):
    initial=repository.latest(identifier)
    payload=body.model_dump()|{'original_run_id':initial['run_id'],'recorded_at':datetime.now(timezone.utc).isoformat(),'actor':'local_manager'}
    return {'correction_id':repository.correct(identifier,payload),'original_preserved':True}


@app.get('/metrics',dependencies=[Depends(authorize)])
def metrics():
    path=Path(os.getenv('RESULTS_PATH',str(ROOT/'results')))/'metrics.json'
    return json.loads(path.read_text()) if path.is_file() else {'status':'not_measured'}
