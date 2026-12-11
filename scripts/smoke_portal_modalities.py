"""Actual local API workflow with a synthetic WAV; credentials never enter output."""
import json
import time
import uuid
from pathlib import Path

import httpx

ROOT=Path(__file__).resolve().parents[1]
access=json.loads((ROOT/'.runtime/docker-manager-access.json').read_text(encoding='utf-8'))
audio=ROOT/'.runtime/audio-smoke/clear.wav'
identifier='CLM-AUDIO-'+uuid.uuid4().hex[:10]


def checked(response):
    if response.status_code>=400:raise RuntimeError('API smoke failed: HTTP '+str(response.status_code))
    return response.json()


with httpx.Client(base_url='http://localhost:8000',timeout=30,trust_env=False) as client,httpx.Client(base_url='http://localhost:8000',timeout=30,trust_env=False) as manager:
    checked(manager.post('/auth/login',json={'username':access['username'],'password':access['password']}))
    checked(client.post('/auth/register',json={'username':'audio-'+uuid.uuid4().hex[:12],'password':uuid.uuid4().hex}))
    policy=checked(client.get('/policies'))[0]['policy']
    claim={'claim_id':identifier,'policy_id':policy['policy_id'],'incident':{'date':'2026-11-17','type':'collision','description':'Collision en stationnement.','estimated_amount_eur':1850},'attachments':[]}
    with audio.open('rb') as source:
        checked(client.post('/claims',data={'claim':json.dumps(claim),'synthetic_data':'true'},files=[('files',('synthetic.wav',source,'audio/wav')),('files',('devis.txt',b'Montant total TTC : 1 850 EUR\nDate du devis : 2026-11-17','text/plain'))]))
    start=time.perf_counter();job=checked(client.post(f'/claims/{identifier}/jobs'))
    for _ in range(180):
        detail=checked(client.get(f'/claims/{identifier}'))
        if detail['workflow']['state'] not in ('queued','analyzing'):break
        time.sleep(.5)
    value=checked(manager.get(f'/claims/{identifier}/result'))
    speech=[e for e in value['snapshot']['evidences'] if e['source_type']=='audio']
    assert speech and all(e['attributes']['model']=='faster-whisper-base' for e in speech)
    assert value['decision']['eligible_amount_eur']==1550,value['decision']
    checked(manager.post(f'/claims/{identifier}/approve',json={'run_id':value['run_id'],'expected_version':detail['workflow']['version'],'reason':'Contrôle fictif du devis, de la police et de la transcription.'}))
    pdf=client.get(f'/claims/{identifier}/letter')
    assert pdf.status_code==200 and pdf.content.startswith(b'%PDF-')
    assert client.get(f'/claims/{identifier}/sources/piece-0').content.startswith(b'RIFF')
    report={'status':'actual_docker_api_workflow_verified','claim_id':identifier,'job_id':job['job_id'],'run_id':value['run_id'],'audio_model':'faster-whisper-base','audio_evidence_count':len(speech),'timestamped_sources':[e['source_ref'] for e in speech],'decision':value['decision'],'duration_seconds':round(time.perf_counter()-start,3),'client_pdf_valid':True,'limitation':'One synthetic French audio + text estimate; not a real speaker accuracy benchmark.'}
    (ROOT/'results/audio-workflow-smoke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'audio_evidences':len(speech),'eligible_amount_eur':1550,'pdf':True,'seconds':report['duration_seconds']}))
