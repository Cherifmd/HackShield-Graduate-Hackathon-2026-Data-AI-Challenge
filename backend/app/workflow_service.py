import copy
import hashlib
import json
import threading
import uuid
from pathlib import Path

from .pipeline import analyze
from .settings import DATA, MODE, STORAGE
from .workflow_repository import utcnow


def seed_policies(repository,owner_id=None):
    policies=json.loads((DATA/'synthetic-dataset/policies.json').read_text(encoding='utf-8'))
    contract=(DATA/'synthetic-dataset/contracts/auto-policy-synthetic.md').read_bytes()
    for index,source in enumerate(policies,1):
        policy=copy.deepcopy(source)
        if owner_id:policy['policy_id']=f'POL-{owner_id[:8]}-{index:02d}'
        policy.update(contract_id='hackathon-auto',contract_version=hashlib.sha256(contract).hexdigest(),source='synthetic_catalog')
        repository.put_policy(policy,owner_id)


def perform_job(repository,job):
    payload=job['payload']
    identifier=job['claim_id']
    repository.event(identifier,'analysis.started',{'job_id':job['job_id'],'revision':job['revision']},job['run_id'])
    def event(event_type,details):
        repository.event(identifier,event_type,details,job['run_id'])
    try:
        result=analyze(payload['claim'],payload['policy'],Path(payload['folder']),allowed_root=STORAGE/'raw',mode=payload.get('mode',MODE),
                       approved_synthetic_example=bool(payload.get('synthetic_example') or (payload.get('synthetic_data') and payload.get('remote_consent'))),
                       on_event=event,run_id=job['run_id'])
        result.update(analyzed_at=utcnow(),revision=job['revision'],job_id=job['job_id'])
        repository.finish_job(job,result)
        return result
    except Exception as error:
        # External documents/provider errors are not printed into operational logs.
        repository.fail_job(job,'citation_invalid' if type(error).__name__=='CitationInvalid' else 'analysis_failed')
        return None


class AnalysisWorker:
    def __init__(self,repository):
        self.repository=repository
        self.stop_event=threading.Event()
        self.thread=None

    def run_once(self):
        job=self.repository.take_job()
        if job is None:return False
        perform_job(self.repository,job)
        return True

    def run(self):
        while not self.stop_event.is_set():
            try:
                if self.run_once():continue
            except Exception:
                # DB interruption: durable queued/running work is recovered on restart.
                pass
            self.stop_event.wait(.5)

    def start(self):
        self.repository.recover_jobs()
        self.thread=threading.Thread(target=self.run,name='vericlaim-analysis',daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:self.thread.join(timeout=2)
