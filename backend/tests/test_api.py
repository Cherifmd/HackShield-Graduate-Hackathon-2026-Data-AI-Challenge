import io
import json

import pytest
from fastapi.testclient import TestClient

from app import main
from app import auth, workflow_service
from app.repository import Repository


@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'repository',Repository(tmp_path/'test.sqlite3'))
    monkeypatch.setattr(main,'STORAGE',tmp_path)
    monkeypatch.setattr(auth,'STORAGE',tmp_path)
    monkeypatch.setattr(workflow_service,'STORAGE',tmp_path)
    monkeypatch.setenv('WORKER_ENABLED','false')
    monkeypatch.setenv('MANAGER_BOOTSTRAP_PASSWORD','test-manager-password')
    monkeypatch.delenv('APP_ACCESS_TOKEN',raising=False)
    with TestClient(main.app) as client:
        assert client.post('/auth/login',json={'username':'gestionnaire','password':'test-manager-password'}).status_code==200
        yield client


def test_full_roundtrip_and_preserved_correction(client):
    assert client.get('/health').json()['profile']=='HACKATHON_AXA'
    assert len(client.get('/claims').json())==5
    r=client.post('/claims/CLM-SYN-001/analyze')
    assert r.status_code==200,r.text
    initial=r.json()
    assert initial['decision']['eligible_amount_eur']==1550
    assert client.get('/claims/CLM-SYN-001/evidence').status_code==200
    form=client.get('/claims/CLM-SYN-001/evidence/ev-form-declaration/source').json()
    assert form['incident']['date']=='2026-11-17'
    contract=client.get('/claims/CLM-SYN-001/evidence/ev-contract-c-01/source')
    assert 'Clause C-01' in contract.text and 'Clause C-05' in contract.text
    assert client.get('/claims/CLM-SYN-001/sources/piece-1').status_code==200
    pdf=client.get('/claims/CLM-SYN-001/letter')
    assert pdf.content.startswith(b'%PDF-')
    from pypdf import PdfReader
    text=''.join(p.extract_text() for p in PdfReader(io.BytesIO(pdf.content)).pages)
    assert '1 550,00 EUR' in text
    assert client.post('/claims/CLM-SYN-001/corrections',json={'note':'Vérification humaine complémentaire','proposed_decision':'undetermined'}).status_code==200
    assert client.get('/claims/CLM-SYN-001/result').json()['decision']==initial['decision']
    detail=client.get('/claims/CLM-SYN-001').json()
    assert len(detail['corrections'])==1
    assert detail['corrections'][0]['original_run_id']==initial['run_id']


def test_incomplete_upload_and_path_rejected(client):
    claim={'claim_id':'NEW','incident':{'type':'collision','description':'Choc en stationnement','date':'2026-11-17'},'attachments':[]}
    policy={'policy_id':'NEW-POL','coverage':['collision_damage'],'deductible_eur':300,'effective_from':'2026-01-01','effective_to':'2026-12-31'}
    response=client.post('/claims',data={'claim':json.dumps(claim),'policy':json.dumps(policy)})
    assert response.status_code==200,response.text
    assert response.json()['missing_evidence']
    assert client.post('/claims/NEW/analyze').json()['decision']['route']=='human_review'
    assert client.post('/claims',data={'claim':json.dumps(claim),'policy':json.dumps(policy)}).status_code==409
    claim.update(claim_id='BAD',attachments=['../../.env'])
    assert client.post('/claims',data={'claim':json.dumps(claim)}).status_code==422
    assert client.get('/claims/CLM-SYN-001/sources/unknown').status_code==404


def test_auth_and_invalid_file(client,monkeypatch):
    monkeypatch.setenv('APP_ACCESS_TOKEN','test-token-only')
    client.cookies.clear()
    assert client.get('/claims').status_code==401
    assert client.get('/claims',headers={'Authorization':'Bearer test-token-only'}).status_code==200
    monkeypatch.delenv('APP_ACCESS_TOKEN')
    assert client.post('/auth/login',json={'username':'gestionnaire','password':'test-manager-password'}).status_code==200
    claim={'claim_id':'BADFILE','incident':{},'attachments':[]}
    assert client.post('/claims',data={'claim':json.dumps(claim)},files={'files':('fake.pdf',b'bad','application/pdf')}).status_code==422


def test_idempotent_seed(client):
    assert client.post('/examples/CLM-SYN-001').status_code==200
    assert client.post('/examples/CLM-SYN-001').status_code==200
    assert len(client.get('/claims').json())==5
