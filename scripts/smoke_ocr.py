"""Real OCR of generated estimate pixels and an image-only PDF through the API."""
import io
import json
import time
import uuid
from pathlib import Path

import httpx
import pypdfium2 as pdfium
from PIL import Image
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'.runtime/ocr-smoke';folder.mkdir(parents=True,exist_ok=True)
buf=io.BytesIO();pdf=canvas.Canvas(buf,pagesize=(595,842))
pdf.setFont('Helvetica-Bold',20);pdf.drawString(60,760,'DEVIS FICTIF - REPARATION')
pdf.setFont('Helvetica',16)
for y,text in [(700,'Reference : EST-DEMO-001'),(650,'Date du devis : 17/11/2026'),(600,'Vehicule : TEST-001'),(550,'Zone : Carrosserie'),(450,'Montant total TTC : 1 850 EUR')]:pdf.drawString(60,y,text)
pdf.save()
with pdfium.PdfDocument(buf.getvalue()) as document:
    bitmap=document[0].render(scale=2)
    image=bitmap.to_pil().copy();bitmap.close()
image.save(folder/'photo-devis.png')
scanned=io.BytesIO();pdf=canvas.Canvas(scanned,pagesize=(595,842));pdf.drawImage(ImageReader(image),0,0,width=595,height=842);pdf.save()
(folder/'devis-scan.pdf').write_bytes(scanned.getvalue())
assert not PdfReader(io.BytesIO(scanned.getvalue())).pages[0].extract_text()
Image.new('RGB',(800,1000),'white').save(folder/'illisible.png')
access=json.loads((ROOT/'.runtime/docker-manager-access.json').read_text(encoding='utf-8'))
records=[]


def checked(response):
    if response.status_code>=400:raise RuntimeError('OCR API check failed: HTTP '+str(response.status_code))
    return response.json()


with httpx.Client(base_url='http://localhost:8000',timeout=30,trust_env=False) as client,httpx.Client(base_url='http://localhost:8000',timeout=30,trust_env=False) as manager:
    checked(manager.post('/auth/login',json={'username':access['username'],'password':access['password']}))
    checked(client.post('/auth/register',json={'username':'ocr-'+uuid.uuid4().hex[:12],'password':uuid.uuid4().hex}))
    policy=checked(client.get('/policies'))[0]['policy']
    for filename in ('photo-devis.png','devis-scan.pdf','illisible.png'):
        identifier='CLM-OCR-'+uuid.uuid4().hex[:10]
        claim={'claim_id':identifier,'policy_id':policy['policy_id'],'incident':{'date':'2026-11-17','type':'collision','description':'Collision en stationnement.','estimated_amount_eur':1850},'attachments':[]}
        with (folder/filename).open('rb') as source:
            checked(client.post('/claims',data={'claim':json.dumps(claim),'synthetic_data':'true'},files={'files':(filename,source)}))
        start=time.perf_counter();checked(client.post(f'/claims/{identifier}/jobs'))
        for _ in range(240):
            detail=checked(client.get(f'/claims/{identifier}'))
            if detail['workflow']['state'] not in ('queued','analyzing'):break
            time.sleep(.5)
        value=checked(manager.get(f'/claims/{identifier}/result'))
        estimates=[e for e in value['snapshot']['evidences'] if e['attributes'].get('kind')=='estimate']
        if filename=='illisible.png':
            assert not estimates and value['decision']['route']=='human_review'
        else:
            assert estimates and estimates[0]['attributes']['amount_eur']=='1850.00',value['errors']
            assert estimates[0]['attributes']['extraction_method']=='PaddleOCR/local'
            assert value['decision']['eligible_amount_eur'] in (None,1550)
        records.append({'fixture':filename,'claim_id':identifier,'seconds':round(time.perf_counter()-start,3),'decision':value['decision'],'estimates':estimates,'errors':value['errors'],'retrieval_mode':value['retrieval_mode']})
    report={'status':'actual_private_paddle_service_verified','fixtures':'One generated estimate rendered as PNG and image-only PDF, plus blank degraded image; not a real document benchmark.','samples':records,'threshold':'OCR page minimum >= 0.90 required; otherwise human review','no_external_ocr_api':True}
    (ROOT/'results/ocr-smoke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'samples':[{'fixture':s['fixture'],'seconds':s['seconds'],'estimates':len(s['estimates']),'route':s['decision']['route']} for s in records]}))
