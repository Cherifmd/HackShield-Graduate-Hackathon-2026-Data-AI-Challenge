import concurrent.futures
import copy
import json
import logging
import time
import uuid
from pathlib import Path

import httpx
import jsonschema

from .agents import audio_agent, document_agent, form_agent, vision_agent
from .arbiter import CitationInvalid, arbitrate
from .consistency import compare
from .contracts import retrieve
from .ingestion import inspect_file, resolve_allowed
from .models import Claim, Policy, Snapshot
from .orchestration import bounded_agent
from .settings import DATA, MODE, ROOT, RULES


def load_example(identifier):
    # Identifiers select input records only; no decision branch or answer lookup.
    if identifier=='CLM-DEMO-001':
        base=DATA/'sample-claim'
        claim=json.loads((base/'claim.json').read_text())
        return claim,claim['policy'],base
    base=DATA/'synthetic-dataset'
    claims=json.loads((base/'claims.json').read_text())
    claim=next((c for c in claims if c['claim_id']==identifier),None)
    if claim is None: raise KeyError('example not found')
    policies=json.loads((base/'policies.json').read_text())
    policy=next((p for p in policies if p['policy_id']==claim['policy_id']),None)
    return copy.deepcopy(claim),copy.deepcopy(policy),base


def run_agent(name, function, *args):
    start=time.perf_counter()
    attempts=0
    while True:
        attempts+=1
        try:
            result=function(*args)
            return result | {'name':name,'duration_ms':round((time.perf_counter()-start)*1000,3),'attempts':attempts}
        except (httpx.TransportError,TimeoutError):
            if attempts<2: continue
            message='provider_unavailable: échec transitoire après une reprise'
            break
        except Exception as exc:
            # Parser details/provider response bodies may contain untrusted or secret data.
            message='extraction_failed: '+type(exc).__name__
            break
    return {'name':name,'evidences':[],'errors':[message],'duration_ms':round((time.perf_counter()-start)*1000,3),'attempts':attempts,'model':'unavailable','version':'1.0.0'}


def analyze(claim_data,policy_data,base,allowed_root=None,mode=None,approved_synthetic_example=False,on_event=None,run_id=None):
    start=time.perf_counter()
    run_id=run_id or str(uuid.uuid4())
    def emit(event_type,**payload):
        if on_event: on_event(event_type,payload)
    emit('validation.started')
    mode=mode or MODE
    claim=Claim.model_validate(claim_data)
    policy=Policy.model_validate(policy_data) if policy_data else None
    if policy and claim.policy_id and claim.policy_id!=policy.policy_id:
        raise ValueError('invalid_input: police non liée au dossier')
    base=Path(base)
    allowed=Path(allowed_root or DATA).resolve()
    emit('validation.completed')
    emit('agent.started',agent='form')
    traces=[run_agent('form',form_agent,claim,policy)]
    emit('agent.completed',agent='form',duration_ms=traces[0]['duration_ms'],errors=traces[0]['errors'])
    evidences=list(traces[0]['evidences'])
    errors=[]; attachments=[]; seen=set(); jobs=[]; total=0
    for index,ref in enumerate(claim.attachments):
        reference=ref.get('path','') if isinstance(ref,dict) else ref
        try:
            path=resolve_allowed(base,reference,allowed)
            info=inspect_file(path)
            total+=info['size']
            if total>RULES['max_total_bytes']:
                raise ValueError('invalid_input: total pièces trop volumineux')
            duplicate=info['sha256'] in seen
            seen.add(info['sha256'])
            attachment={'id':f'piece-{index}','name':path.name,'reference':reference,'category':info['category'],'sha256':info['sha256'],'size':info['size'],'duplicate':duplicate,'errors':[]}
            attachments.append(attachment)
            if duplicate:
                errors.append('duplicate: pièce identique ignorée, sans signal de fraude')
                continue
            identifier=str(index)
            if info['category']=='document':
                jobs.append(('documents',document_agent,(path,info,identifier)))
            elif info['category']=='audio':
                jobs.append(('audio',audio_agent,(path,info,identifier)))
            else:
                # Remote calls require kit provenance or explicit synthetic-data consent.
                authorized=path.is_relative_to(DATA.resolve()) or approved_synthetic_example
                jobs.append(('vision',vision_agent,(path,info,identifier,mode,authorized)))
        except Exception:
            errors.append('invalid_input: pièce absente, invalide ou hors du répertoire autorisé')
            attachments.append({'id':f'piece-{index}','name':Path(reference).name,'reference':reference,'category':'invalid','errors':['invalid_input']})
    with concurrent.futures.ThreadPoolExecutor(max_workers=RULES['concurrency']) as pool:
        def execute_piece(name,fn,args,index):
            emit('agent.started',agent=name,piece=index)
            trace=bounded_agent(name,fn,args,RULES['agent_timeout_seconds']*2)
            trace['piece']=index
            return trace
        futures=[pool.submit(execute_piece,name,fn,args,index) for index,(name,fn,args) in enumerate(jobs)]
        for future in concurrent.futures.as_completed(futures):
            try:
                trace=future.result(timeout=RULES['agent_timeout_seconds']*2+1)
            except concurrent.futures.TimeoutError:
                trace={'name':'agent','evidences':[],'errors':['extraction_failed: délai dépassé'],'model':'timeout','version':'1.0.0','duration_ms':0,'attempts':1}
            traces.append(trace); evidences.extend(trace['evidences']); errors.extend(trace['errors'])
            emit('agent.completed',agent=trace['name'],piece=trace.get('piece'),duration_ms=trace['duration_ms'],errors=trace['errors'],model=trace['model'],attempts=trace['attempts'])
    # Thread completion order must not affect snapshot ordering or deterministic arbitration.
    evidences.sort(key=lambda e:e.evidence_id)
    emit('contract.started')
    clauses,retrieval_mode=retrieve(claim.incident.description,contract_id=policy.contract_id if policy else None,expected_version=policy.contract_version if policy else None)
    evidences.extend(clauses)
    emit('contract.completed',retrieval_mode=retrieval_mode,clauses=len(clauses))
    emit('consistency.started')
    fraud,consistency,check=compare(evidences,errors)
    evidences.append(check)
    emit('consistency.completed',status=consistency.status,issue_count=len(consistency.issues))
    snapshot=Snapshot(claim_id=claim.claim_id,evidences=evidences,fraud=fraud,consistency=consistency,run_id=run_id).model_dump(mode='json')
    schema=json.loads((ROOT/'contracts/evidence-store.schema.json').read_text())
    jsonschema.Draft202012Validator(schema).validate(snapshot)
    try:
        emit('arbitration.started')
        decision=arbitrate(snapshot)
    except CitationInvalid as error:
        logging.getLogger('vericlaim.audit').warning(json.dumps({'state':'citation_invalid','claim_id':claim.claim_id,'run_id':snapshot['run_id'],'rejected_output':error.rejected_output},ensure_ascii=False))
        raise
    emit('arbitration.completed',decision=decision['decision'],route=decision['route'])
    serial_traces=[t|{'evidences':[e.model_dump(mode='json') for e in t['evidences']]} for t in traces]
    return {'snapshot':snapshot,'decision':decision,'errors':errors,'attachments':attachments,'traces':serial_traces,'mode':mode,'retrieval_mode':retrieval_mode,'duration_ms':round((time.perf_counter()-start)*1000,3),'run_id':snapshot['run_id']}
