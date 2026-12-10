import copy
import json
import os
import subprocess
import sys

import pytest

from app.arbiter import CitationInvalid, arbitrate, validate_citations
from app.pipeline import analyze, load_example, run_agent


def snapshot():
    return analyze(*load_example('CLM-SYN-001'))['snapshot']


def test_fake_irrelevant_citation_and_amount():
    s=snapshot(); d=arbitrate(s)
    for changed in [dict(d,citations=d['citations']+['ev-fake']),dict(d,clauses=['C-02']),dict(d,eligible_amount_eur=9999),dict(d,citations=d['citations']+['ev-contract-c-02'])]:
        with pytest.raises(CitationInvalid): validate_citations(changed,s)
    s['evidences'].append(s['evidences'][0])
    with pytest.raises(ValueError): arbitrate(s)


def test_blind_in_separate_process(tmp_path):
    s=snapshot(); expected=arbitrate(s)
    # Imports finish BEFORE audit hook; then all file and network access is forbidden.
    script="""import sys,json
from app.arbiter import arbitrate
snapshot=json.loads(sys.stdin.read())
def deny(event,args):
    if event in ('open','os.listdir','os.scandir','socket.connect','sqlite3.connect'):
        raise PermissionError('raw access forbidden')
sys.addaudithook(deny)
print(json.dumps(arbitrate(snapshot)))
"""
    env=os.environ.copy()
    env['PYTHONPATH']=str(__import__('pathlib').Path(__file__).resolve().parents[1])
    result=subprocess.run([sys.executable,'-c',script],input=json.dumps(s),text=True,capture_output=True,cwd=tmp_path,env=env,timeout=20)
    assert result.returncode==0,result.stderr
    assert json.loads(result.stdout)==expected


def test_retry_once_and_provider_failure():
    import httpx
    calls=[]
    def transient():
        calls.append(1)
        raise httpx.ConnectError('no provider')
    trace=run_agent('vision',transient)
    assert len(calls)==2
    assert trace['attempts']==2
    assert 'provider_unavailable' in trace['errors'][0]


def test_changed_date_duplicate_and_unreadable(tmp_path):
    claim,policy,base=load_example('CLM-SYN-001')
    claim['claim_id']='RENAMED-UNRELATED'
    claim['incident']['date']='2026-11-25'
    assert analyze(claim,policy,base)['decision']['route']=='fraud_review'
    claim['incident']['date']='2026-11-17'; claim['attachments']*=2
    result=analyze(claim,policy,base)
    assert result['decision']['eligible_amount_eur']==1550
    assert any('duplicate' in e for e in result['errors'])
    claim['attachments']=['broken.txt']; (tmp_path/'broken.txt').write_bytes(b'\x00\xff')
    result=analyze(claim,policy,tmp_path,allowed_root=tmp_path)
    assert result['decision']['route']=='human_review'
    assert any('invalid_input' in e for e in result['errors'])
