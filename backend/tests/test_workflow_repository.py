import pytest

from app.auth import password_hash,password_matches,new_session
from app.repository import Repository
from app.workflow_repository import WorkflowConflict


def test_accounts_and_expiring_sessions(tmp_path):
    repo=Repository(tmp_path/'store.sqlite3');repo.initialize()
    encoded=password_hash('fictional-test-password')
    assert password_matches('fictional-test-password',encoded)
    assert not password_matches('incorrect-password',encoded)
    user=repo.create_user('client.test',encoded)
    token=new_session(repo,user)
    import hashlib
    digest=hashlib.sha256(token.encode()).hexdigest()
    assert repo.session_user(digest)['role']=='client'
    repo.delete_session(digest)
    assert repo.session_user(digest) is None


def test_revision_history_and_duplicate_job(tmp_path):
    repo=Repository(tmp_path/'store.sqlite3');repo.initialize()
    payload={'claim':{'claim_id':'NEW','attachments':[]},'policy':None,'folder':str(tmp_path)}
    assert repo.put_claim('NEW',payload)
    current=repo.workflow('NEW')
    revised=payload|{'claim':{'claim_id':'NEW','attachments':['new.txt']}}
    repo.revise('NEW',revised,None,'Ajout de preuve',current['version'])
    assert repo.get_claim('NEW')['claim']['attachments']==['new.txt']
    assert repo.revision_payload('NEW',1)['claim']['attachments']==[]
    job=repo.enqueue('NEW')
    assert repo.enqueue('NEW')['job_id']==job['job_id']
    with pytest.raises(WorkflowConflict):repo.revise('NEW',payload,None,'Modification concurrente',repo.workflow('NEW')['version'])
    taken=repo.take_job()
    assert taken['job_id']==job['job_id']
    repo.recover_jobs()
    assert repo.job(job['job_id'])['state']=='queued'
    assert repo.events('NEW')[0]['event_type']=='revision.created'


def test_policy_ownership_is_persisted(tmp_path):
    repo=Repository(tmp_path/'store.sqlite3');repo.initialize()
    first=repo.create_user('client.one',password_hash('fictional-password-one'))
    second=repo.create_user('client.two',password_hash('fictional-password-two'))
    repo.put_policy({'policy_id':'P-ONE','coverage':['collision_damage']},first['user_id'])
    assert len(repo.policies(first['user_id']))==1
    assert repo.policies(second['user_id'])==[]


def test_concurrent_submissions_share_one_job_and_failed_restart(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    repo=Repository(tmp_path/'concurrent.sqlite3');repo.initialize()
    repo.put_claim('CONCURRENT',{'claim':{'claim_id':'CONCURRENT','attachments':[]},'policy':None,'folder':str(tmp_path)})
    with ThreadPoolExecutor(max_workers=4) as pool:
        values=list(pool.map(lambda _:repo.enqueue('CONCURRENT'),range(4)))
    assert len({v['job_id'] for v in values})==1
    assert len(repo.jobs('CONCURRENT'))==1
    repo.take_job();repo.recover_jobs();repo.take_job();repo.recover_jobs()
    assert repo.jobs('CONCURRENT')[0]['state']=='failed'
    assert repo.workflow('CONCURRENT')['state']=='failed'
