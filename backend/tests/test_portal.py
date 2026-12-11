import io
import json

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app import auth, main, workflow_service
from app.repository import Repository
from app.workflow_service import AnalysisWorker


def setup_portal(tmp_path,monkeypatch):
    repo=Repository(tmp_path/'portal.sqlite3')
    monkeypatch.setattr(main,'repository',repo)
    for module in (main,auth,workflow_service): monkeypatch.setattr(module,'STORAGE',tmp_path)
    monkeypatch.setenv('WORKER_ENABLED','false')
    monkeypatch.setenv('MANAGER_BOOTSTRAP_PASSWORD','test-manager-password')
    monkeypatch.delenv('APP_ACCESS_TOKEN',raising=False)
    return repo


def login_manager(client):
    assert client.post('/auth/login',json={'username':'gestionnaire','password':'test-manager-password'}).status_code==200


def register(client,name='alice'):
    response=client.post('/auth/register',json={'username':name,'password':'test-client-password'})
    assert response.status_code==200,response.text
    return response.json()


def claim_body(client,identifier='CLIENT-001'):
    policy=client.get('/policies').json()[0]['policy']
    return {'claim_id':identifier,'policy_id':policy['policy_id'],'incident':{'type':'collision','date':'2026-11-17','description':'Choc en stationnement','estimated_amount_eur':1850},'attachments':[]}


def test_client_complement_revision_approval_pdf_and_ownership(tmp_path,monkeypatch):
    repo=setup_portal(tmp_path,monkeypatch)
    with TestClient(main.app) as client:
        assert client.get('/claims').status_code==401
        register(client)
        alice_cookie=client.cookies.get(auth.COOKIE)
        body=claim_body(client)
        assert client.post('/claims',data={'claim':json.dumps(body)}).status_code==200
        assert len(client.get('/claims').json())==1
        assert client.post('/claims/CLIENT-001/approve',json={}).status_code==403
        assert client.get('/monitoring').status_code==403
        assert client.get('/claims/CLIENT-001/letter').status_code==409
        assert client.post('/claims/CLIENT-001/jobs').status_code==200
        assert AnalysisWorker(repo).run_once()
        first=repo.latest('CLIENT-001')
        assert first['decision']['route']=='human_review'
        assert client.get('/claims/CLIENT-001/result').status_code==409
        login_manager(client)
        wf=client.get('/claims/CLIENT-001').json()['workflow']
        approval={'expected_version':wf['version'],'run_id':first['run_id'],'reason':'Contrôle des preuves et du contrat'}
        assert client.post('/claims/CLIENT-001/approve',json=approval).status_code==409
        # A failed rerun archives the previous proposal instead of presenting it as current.
        assert client.post('/claims/CLIENT-001/jobs').status_code==200
        with monkeypatch.context() as failure:
            def unavailable(*args,**kwargs):raise RuntimeError('simulated worker failure')
            failure.setattr(workflow_service,'analyze',unavailable)
            assert AnalysisWorker(repo).run_once()
        assert client.get('/claims/CLIENT-001/result').status_code==409
        assert repo.latest('CLIENT-001')['run_id']==first['run_id']
        assert client.post('/claims/CLIENT-001/complements',json={'message':'Merci de joindre le devis détaillé TTC.','fields':['estimate']}).status_code==200
        client.cookies.set(auth.COOKIE,alice_cookie)
        # Clear duplicate domain cookie: authenticate as the original client explicitly.
        client.cookies.clear()
        assert client.post('/auth/login',json={'username':'alice','password':'test-client-password'}).status_code==200
        wf=client.get('/claims/CLIENT-001').json()['workflow']
        change={'expected_version':wf['version'],'reason':'Ajout du devis demandé','incident':{}}
        response=client.post('/claims/CLIENT-001/revisions',data={'change':json.dumps(change)},files={'files':('devis.txt',b'Montant total TTC : 1 850 EUR\nDate du devis : 2026-11-17','text/plain')})
        assert response.status_code==200,response.text
        assert repo.revision_payload('CLIENT-001',1)['claim']['attachments']==[]
        assert not repo.get_claim('CLIENT-001')['remote_consent']
        assert client.post('/claims/CLIENT-001/jobs').status_code==200
        assert AnalysisWorker(repo).run_once()
        second=repo.latest('CLIENT-001')
        assert second['revision']==2
        assert second['decision']['eligible_amount_eur']==1550,second
        assert repo.run_history('CLIENT-001')[0]['run_id']==first['run_id']
        assert any(e['event_type']=='agent.completed' for e in client.get('/claims/CLIENT-001/events').json())
        login_manager(client)
        assert client.post('/claims/CLIENT-001/approve',json=approval).status_code==409
        wf=client.get('/claims/CLIENT-001').json()['workflow']
        response=client.post('/claims/CLIENT-001/approve',json={'expected_version':wf['version'],'run_id':second['run_id'],'reason':'Devis, déclaration et police vérifiés'})
        assert response.status_code==200,response.text
        review_id=response.json()['review_id']
        assert client.get('/monitoring').json()['counts']['completed']==2
        assert client.get('/monitoring').json()['counts']['failed']==1
        client.cookies.clear()
        client.post('/auth/login',json={'username':'alice','password':'test-client-password'})
        approved=client.get('/claims/CLIENT-001/result').json()
        assert approved['decision']['eligible_amount_eur']==1550
        assert not any(k.startswith('fraud') for k in approved['decision'])
        pdf=client.get('/claims/CLIENT-001/letter')
        assert pdf.status_code==200 and pdf.content.startswith(b'%PDF-')
        text=''.join(page.extract_text() for page in PdfReader(io.BytesIO(pdf.content)).pages)
        assert '1 550,00 EUR' in text and 'Révision 2' in text and review_id in text
        assert 'doit être validé' not in text
        assert client.post('/claims/CLIENT-001/jobs').status_code==409
        assert '1 850 EUR' in client.get('/claims/CLIENT-001/sources/piece-0').text
        client.post('/auth/logout')
        register(client,'bob')
        assert client.get('/claims').json()==[]
        for suffix in ('','/letter','/sources/piece-0','/events','/result'):
            assert client.get('/claims/CLIENT-001'+suffix).status_code==404
        assert client.post('/claims/CLIENT-001/jobs').status_code==404


def test_policy_tampering_csrf_logout_and_stale_revision(tmp_path,monkeypatch):
    repo=setup_portal(tmp_path,monkeypatch)
    with TestClient(main.app) as client:
        assert client.post('/auth/register',json={'username':'alice','password':'test-client-password','role':'manager'}).status_code==422
        assert client.post('/auth/register',json={'username':'alice','password':'test-client-password'},headers={'Origin':'https://foreign.example'}).status_code==403
        register(client)
        body=claim_body(client)
        assert client.post('/claims',data={'claim':json.dumps(body),'policy':json.dumps({'deductible_eur':0})}).status_code==403
        body['policy_id']='POL-SYN-001'
        assert client.post('/claims',data={'claim':json.dumps(body)}).status_code==404
        body=claim_body(client)
        assert client.post('/claims',data={'claim':json.dumps(body)}).status_code==200
        change={'expected_version':99,'reason':'Modification tardive','incident':{}}
        assert client.post('/claims/CLIENT-001/revisions',data={'change':json.dumps(change)}).status_code==409
        change.update(expected_version=1,incident={'coverage':['collision_damage']})
        assert client.post('/claims/CLIENT-001/revisions',data={'change':json.dumps(change)}).status_code==422
        cookie=client.cookies.get(auth.COOKIE)
        assert client.post('/auth/logout').status_code==200
        client.cookies.clear()
        client.cookies.set(auth.COOKIE,cookie)
        assert client.get('/auth/me').status_code==401
        assert repo.user_by_name('alice')['password_hash']!='test-client-password'


def test_kit_revision_never_inherits_remote_consent(tmp_path,monkeypatch):
    repo=setup_portal(tmp_path,monkeypatch)
    captured=[]
    original=workflow_service.analyze
    def observe(*args,**kwargs):
        captured.append(kwargs['approved_synthetic_example'])
        return original(*args,**kwargs)
    monkeypatch.setattr(workflow_service,'analyze',observe)
    with TestClient(main.app) as client:
        login_manager(client)
        identifier='CLM-SYN-001'
        assert repo.get_claim(identifier)['synthetic_example']
        wf=repo.workflow(identifier)
        change={'expected_version':wf['version'],'reason':'Ajout de nouvelles pièces non autorisées à distance','incident':{}}
        response=client.post(f'/claims/{identifier}/revisions',data={'change':json.dumps(change)},files={'files':('note.txt',b'Information complementaire fictive.','text/plain')})
        assert response.status_code==200,response.text
        payload=repo.get_claim(identifier)
        assert not payload['synthetic_example'] and not payload['remote_consent']
        assert repo.revision_payload(identifier,1)['synthetic_example']
        repo.enqueue(identifier);assert AnalysisWorker(repo).run_once()
        assert captured==[False]
