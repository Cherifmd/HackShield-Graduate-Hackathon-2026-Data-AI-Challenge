"""One actual synthetic client -> multimodal analysis -> reviewed PDF workflow."""
import json
import shutil
import time
import uuid
from pathlib import Path

import httpx

from app.pipeline import load_example
from app.ingestion import resolve_allowed
from app.settings import DATA

ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'.runtime/demo-client';folder.mkdir(parents=True,exist_ok=True)
audio=ROOT/'.runtime/audio-smoke/clear.wav';estimate=ROOT/'.runtime/ocr-smoke/photo-devis.png'
if not audio.is_file() or not estimate.is_file():raise SystemExit('Run the documented audio and OCR smoke fixture preparation first.')
shutil.copy2(audio,folder/'declaration.wav');shutil.copy2(estimate,folder/'devis-photo.png')
claim,_,base=load_example('CLM-SYN-001')
for index,ref in enumerate(claim['attachments']):
    reference=ref['path'] if isinstance(ref,dict) else ref
    path=resolve_allowed(base,reference,DATA)
    if path.suffix=='.svg':shutil.copy2(path,folder/f'vehicule-{index+1}.svg')
readme='Dossier fictif de test VeriClaim. Date : 17/11/2026. Evenement : collision. Description : Collision en stationnement. Montant declare : 1850 EUR.\nChoisir une police de son propre espace client (garantie collision et franchise 300 EUR). Joindre les pieces de ce dossier (WAV, PNG et SVG). Confirmer les donnees fictives ; Gemini necessite aussi le consentement distinct. Lancer analyse, ouvrir le meme dossier dans un espace gestionnaire, examiner les preuves et valider la lettre.\nLes images du vehicule sont les SVG synthetiques du kit ; aucun benchmark photo reel.\n'
(folder/'LIRE-MOI.txt').write_text(readme,encoding='utf-8')
access=json.loads((ROOT/'.runtime/docker-manager-access.json').read_text(encoding='utf-8'))


def checked(response):
    if response.status_code>=400:raise RuntimeError('Complete journey failed: HTTP '+str(response.status_code))
    return response.json()


with httpx.Client(base_url='http://localhost:8000',timeout=30,trust_env=False) as client,httpx.Client(base_url='http://localhost:8000',timeout=30,trust_env=False) as manager:
    checked(manager.post('/auth/login',json={'username':access['username'],'password':access['password']}))
    checked(client.post('/auth/register',json={'username':'demo-'+uuid.uuid4().hex[:12],'password':uuid.uuid4().hex}))
    policy=checked(client.get('/policies'))[0]['policy'];identifier='CLM-COMPLETE-'+uuid.uuid4().hex[:10]
    form={'claim_id':identifier,'policy_id':policy['policy_id'],'incident':{'date':'2026-11-17','type':'collision','description':'Collision en stationnement.','estimated_amount_eur':1850},'attachments':[]}
    pieces=[path for path in sorted(folder.iterdir()) if path.suffix in ('.wav','.png','.svg')]
    checked(client.post('/claims',data={'claim':json.dumps(form),'synthetic_data':'true','remote_consent':'true'},files=[('files',(path.name,path.read_bytes())) for path in pieces]))
    start=time.perf_counter();job=checked(client.post(f'/claims/{identifier}/jobs'))
    for _ in range(300):
        detail=checked(client.get(f'/claims/{identifier}'))
        if detail['workflow']['state'] not in ('queued','analyzing'):break
        time.sleep(.5)
    result=checked(manager.get(f'/claims/{identifier}/result'))
    kinds=[e['attributes'].get('kind') for e in result['snapshot']['evidences']]
    assert {'transcript','estimate','yolo_detection','policy','clause','checks'}<=set(kinds),kinds
    assert result['retrieval_mode']=='bm25+multilingual-e5-small/rrf'
    assert result['decision']['eligible_amount_eur']==1550,result['decision']
    assert any(e['attributes'].get('extraction_method')=='PaddleOCR/local' for e in result['snapshot']['evidences'])
    approval=checked(manager.post(f'/claims/{identifier}/approve',json={'run_id':result['run_id'],'expected_version':detail['workflow']['version'],'reason':'Démonstration multimodale fictive : pièces, hypothèses audio, devis et contrat examinés.'}))
    pdf=client.get(f'/claims/{identifier}/letter');assert pdf.status_code==200 and pdf.content.startswith(b'%PDF-')
    (folder/'lettre-validee.pdf').write_bytes(pdf.content)
    events=checked(manager.get(f'/claims/{identifier}/events'))
    report={'status':'actual_multimodal_workflow_verified','claim_id':identifier,'run_id':result['run_id'],'job_id':job['job_id'],'revision':detail['workflow']['revision'],'review_id':approval['review_id'],'seconds':round(time.perf_counter()-start,3),'piece_count':len(pieces),'evidence_kinds':{kind:kinds.count(kind) for kind in sorted(set(kinds))},'gemini_successful_observations':kinds.count('vision_observation'),'retrieval':result['retrieval_mode'],'decision':result['decision'],'models':[trace['model'] for trace in result['traces']],'errors':result['errors'],'events':[e['event_type'] for e in events],'pdf_checked':True,'limitation':'One synthetic integration journey. Vehicle SVGs do not evaluate real photo accuracy. No production readiness claim.'}
    (ROOT/'results/complete-journey.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'pieces':len(pieces),'gemini_observations':report['gemini_successful_observations'],'amount_eur':1550,'pdf':True,'seconds':report['seconds']}))
