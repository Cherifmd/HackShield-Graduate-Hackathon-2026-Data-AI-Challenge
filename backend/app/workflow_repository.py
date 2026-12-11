"""Durable ownership, revisions, events and workflow; original claims/runs stay immutable."""
import json
import uuid
from datetime import datetime, timezone


def utcnow():
    return datetime.now(timezone.utc).isoformat()


def decoded(value):
    return json.loads(value) if isinstance(value, str) else value


class WorkflowConflict(ValueError):
    pass


class WorkflowRepository:
    def initialize_workflow(self):
        from .settings import ROOT
        sql=(ROOT/'backend/migrations/002_workflow.sql').read_text(encoding='utf-8')
        with self.connection() as conn:
            if self.url:
                conn.execute(sql)
            else:
                conn.executescript('CREATE TABLE IF NOT EXISTS schema_versions(version INTEGER PRIMARY KEY);'+sql.replace('JSONB','TEXT').replace('BIGSERIAL PRIMARY KEY','INTEGER PRIMARY KEY AUTOINCREMENT'))
        # Existing demo claims acquire a manager-only workflow without changing source payloads.
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT claim_id,payload FROM claims').fetchall()
        for identifier,payload in rows:
            value=decoded(payload)
            self.ensure_workflow(identifier,value,value.get('owner_id'))

    def create_user(self,username,password_hash,role='client'):
        identifier=str(uuid.uuid4())
        with self.connection() as conn:
            self.execute(conn,'INSERT INTO users(user_id,username,password_hash,role,created_at) VALUES (?,?,?,?,?)',
                         (identifier,username,password_hash,role,utcnow()))
        return {'user_id':identifier,'username':username,'role':role}

    def user_by_name(self,username):
        with self.connection() as conn:
            row=self.execute(conn,'SELECT user_id,username,role,password_hash FROM users WHERE username=?',(username,)).fetchone()
        return dict(zip(('user_id','username','role','password_hash'),row)) if row else None

    def create_session(self,token_hash,user_id,expires_at):
        with self.connection() as conn:
            self.execute(conn,'INSERT INTO sessions(token_hash,user_id,expires_at) VALUES (?,?,?)',(token_hash,user_id,expires_at))

    def session_user(self,token_hash):
        with self.connection() as conn:
            row=self.execute(conn,'SELECT u.user_id,u.username,u.role FROM sessions s JOIN users u ON u.user_id=s.user_id WHERE s.token_hash=? AND s.expires_at>?',(token_hash,utcnow())).fetchone()
        return dict(zip(('user_id','username','role'),row)) if row else None

    def delete_session(self,token_hash):
        with self.connection() as conn:
            self.execute(conn,'DELETE FROM sessions WHERE token_hash=?',(token_hash,))

    def put_policy(self,policy,owner_id=None,version='1'):
        with self.connection() as conn:
            self.execute(conn,'INSERT INTO policy_registry(policy_id,owner_id,payload,version,created_at) VALUES (?,?,?,?,?) ON CONFLICT DO NOTHING',
                         (policy['policy_id'],owner_id,json.dumps(policy),version,utcnow()))

    def policy(self,identifier):
        with self.connection() as conn:
            row=self.execute(conn,'SELECT payload,owner_id,version FROM policy_registry WHERE policy_id=?',(identifier,)).fetchone()
        if not row: raise KeyError(identifier)
        return {'policy':decoded(row[0]),'owner_id':row[1],'version':row[2]}

    def policies(self,owner_id=None,all_policies=False):
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT payload,owner_id,version FROM policy_registry'+('' if all_policies else ' WHERE owner_id=?'),() if all_policies else (owner_id,)).fetchall()
        return [{'policy':decoded(r[0]),'owner_id':r[1],'version':r[2]} for r in rows]

    def ensure_workflow(self,identifier,payload,owner_id=None):
        now=utcnow()
        with self.connection() as conn:
            self.execute(conn,'INSERT INTO claim_workflow(claim_id,owner_id,state,revision,version,updated_at) VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING',
                         (identifier,owner_id,'received',1,1,now))
            self.execute(conn,'INSERT INTO claim_revisions(revision_id,claim_id,revision,payload,actor_id,reason,created_at) VALUES (?,?,?,?,?,?,?) ON CONFLICT(claim_id,revision) DO NOTHING',
                         (str(uuid.uuid4()),identifier,1,json.dumps(payload),owner_id,'Dossier initial',now))

    def workflow(self,identifier):
        fields=('claim_id','owner_id','state','revision','version','active_run_id','approved_review_id','updated_at')
        with self.connection() as conn:
            row=self.execute(conn,'SELECT '+','.join(fields)+' FROM claim_workflow WHERE claim_id=?',(identifier,)).fetchone()
        if not row: raise KeyError(identifier)
        return dict(zip(fields,row))

    def revision_payload(self,identifier,revision=None):
        revision=revision or self.workflow(identifier)['revision']
        with self.connection() as conn:
            row=self.execute(conn,'SELECT payload FROM claim_revisions WHERE claim_id=? AND revision=?',(identifier,revision)).fetchone()
        if not row: raise KeyError(identifier)
        return decoded(row[0])

    def revise(self,identifier,payload,actor_id,reason,expected_version):
        current=self.workflow(identifier)
        if current['version']!=expected_version: raise WorkflowConflict('Le dossier a été modifié ; rechargez sa version.')
        revision=current['revision']+1
        now=utcnow()
        with self.connection() as conn:
            active=self.execute(conn,"SELECT job_id FROM jobs WHERE claim_id=? AND state IN ('queued','running')",(identifier,)).fetchone()
            if active: raise WorkflowConflict('Une analyse est en cours ; attendez sa fin avant de modifier les pièces.')
            cursor=self.execute(conn,'UPDATE claim_workflow SET state=?,revision=?,version=version+1,active_run_id=NULL,approved_review_id=NULL,updated_at=? WHERE claim_id=? AND version=?',
                                ('received',revision,now,identifier,expected_version))
            if cursor.rowcount!=1: raise WorkflowConflict('Version concurrente du dossier.')
            self.execute(conn,'INSERT INTO claim_revisions(revision_id,claim_id,revision,payload,actor_id,reason,created_at) VALUES (?,?,?,?,?,?,?)',
                         (str(uuid.uuid4()),identifier,revision,json.dumps(payload),actor_id,reason,now))
            self.execute(conn,"UPDATE complement_requests SET state='answered',answered_revision=? WHERE claim_id=? AND state='open'",(revision,identifier))
        self.event(identifier,'revision.created',{'revision':revision,'reason':reason},actor_id=actor_id)
        return self.workflow(identifier)

    def event(self,identifier,event_type,payload=None,run_id=None,actor_id=None):
        with self.connection() as conn:
            self.execute(conn,'INSERT INTO workflow_events(event_id,claim_id,run_id,actor_id,event_type,payload,created_at) VALUES (?,?,?,?,?,?,?)',
                         (str(uuid.uuid4()),identifier,run_id,actor_id,event_type,json.dumps(payload or {}),utcnow()))

    def events(self,identifier,after=0,limit=200):
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT sequence,event_type,payload,run_id,actor_id,created_at FROM workflow_events WHERE claim_id=? AND sequence>? ORDER BY sequence LIMIT ?',
                              (identifier,after,min(limit,500))).fetchall()
        return [dict(sequence=r[0],event_type=r[1],payload=decoded(r[2]),run_id=r[3],actor_id=r[4],created_at=r[5]) for r in rows]

    def jobs(self,identifier=None):
        fields=('job_id','claim_id','revision','run_id','state','attempts','created_at','started_at','finished_at','error_code')
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT '+','.join(fields)+' FROM jobs'+(' WHERE claim_id=?' if identifier else '')+' ORDER BY created_at DESC LIMIT 100',
                              (identifier,) if identifier else ()).fetchall()
        return [dict(zip(fields,r)) for r in rows]

    def job(self,job_id):
        with self.connection() as conn:
            row=self.execute(conn,'SELECT claim_id,payload,revision,run_id,state FROM jobs WHERE job_id=?',(job_id,)).fetchone()
        if not row: raise KeyError(job_id)
        return {'job_id':job_id,'claim_id':row[0],'payload':decoded(row[1]),'revision':row[2],'run_id':row[3],'state':row[4]}

    def enqueue(self,identifier,actor_id=None):
        import sqlite3
        from psycopg.errors import UniqueViolation
        try:
            return self._enqueue(identifier,actor_id)
        except (sqlite3.IntegrityError,UniqueViolation):
            # Concurrent submissions share the active job instead of returning 500.
            with self.connection() as conn:
                row=self.execute(conn,"SELECT job_id FROM jobs WHERE claim_id=? AND state IN ('queued','running') ORDER BY created_at DESC LIMIT 1",(identifier,)).fetchone()
            if row:return self.job(row[0])
            raise WorkflowConflict('Soumission concurrente ; rechargez le dossier.')

    def _enqueue(self,identifier,actor_id=None):
        current=self.workflow(identifier)
        if current['state']=='approved': raise WorkflowConflict('Créez une nouvelle révision avant de relancer un dossier validé.')
        with self.connection() as conn:
            active=self.execute(conn,"SELECT job_id FROM jobs WHERE claim_id=? AND revision=? AND state IN ('queued','running')",(identifier,current['revision'])).fetchone()
            if active: return self.job(active[0])
            job_id,run_id=str(uuid.uuid4()),str(uuid.uuid4())
            payload=self.revision_payload(identifier,current['revision'])
            self.execute(conn,'INSERT INTO jobs(job_id,claim_id,revision,run_id,state,payload,attempts,created_at) VALUES (?,?,?,?,?,?,?,?)',
                         (job_id,identifier,current['revision'],run_id,'queued',json.dumps(payload),0,utcnow()))
            cursor=self.execute(conn,'UPDATE claim_workflow SET state=?,active_run_id=NULL,version=version+1,updated_at=? WHERE claim_id=? AND revision=? AND version=?',('queued',utcnow(),identifier,current['revision'],current['version']))
            if cursor.rowcount!=1: raise WorkflowConflict('Version concurrente du dossier.')
        self.event(identifier,'analysis.queued',{'job_id':job_id,'revision':current['revision']},run_id,actor_id)
        return self.job(job_id)

    def take_job(self):
        with self.connection() as conn:
            row=self.execute(conn,"SELECT job_id FROM jobs WHERE state='queued' ORDER BY created_at LIMIT 1").fetchone()
            if not row: return None
            cursor=self.execute(conn,"UPDATE jobs SET state='running',attempts=attempts+1,started_at=? WHERE job_id=? AND state='queued'",(utcnow(),row[0]))
            if cursor.rowcount!=1: return None
        job=self.job(row[0])
        with self.connection() as conn:
            self.execute(conn,'UPDATE claim_workflow SET state=?,updated_at=? WHERE claim_id=?',('analyzing',utcnow(),job['claim_id']))
        return job

    def recover_jobs(self):
        # One API process owns the worker. A restart requeues interrupted work once.
        with self.connection() as conn:
            self.execute(conn,"UPDATE jobs SET state='queued',started_at=NULL WHERE state='running' AND attempts<2")
            self.execute(conn,"UPDATE jobs SET state='failed',error_code='worker_interrupted',finished_at=? WHERE state='running' AND attempts>=2",(utcnow(),))
            self.execute(conn,"UPDATE claim_workflow SET state='queued' WHERE claim_id IN (SELECT claim_id FROM jobs WHERE state='queued')")
            self.execute(conn,"UPDATE claim_workflow SET state='failed' WHERE state='analyzing' AND claim_id IN (SELECT claim_id FROM jobs WHERE error_code='worker_interrupted')")

    def finish_job(self,job,result):
        self.append_run(job['claim_id'],result)
        state={'automatic':'ready_for_approval','human_review':'in_review','fraud_review':'fraud_review'}[result['decision']['route']]
        with self.connection() as conn:
            self.execute(conn,"UPDATE jobs SET state='completed',finished_at=? WHERE job_id=?",(utcnow(),job['job_id']))
            self.execute(conn,'UPDATE claim_workflow SET state=?,active_run_id=?,version=version+1,updated_at=? WHERE claim_id=? AND revision=?',
                         (state,result['run_id'],utcnow(),job['claim_id'],job['revision']))
        self.event(job['claim_id'],'analysis.completed',{'state':state,'duration_ms':result['duration_ms']},result['run_id'])

    def fail_job(self,job,error_code):
        with self.connection() as conn:
            self.execute(conn,"UPDATE jobs SET state='failed',finished_at=?,error_code=? WHERE job_id=?",(utcnow(),error_code,job['job_id']))
            self.execute(conn,"UPDATE claim_workflow SET state='failed',updated_at=? WHERE claim_id=?",(utcnow(),job['claim_id']))
        self.event(job['claim_id'],'analysis.failed',{'error_code':error_code},job['run_id'])

    def request_complement(self,identifier,actor_id,message,fields):
        current=self.workflow(identifier)
        if current['state'] in ('queued','analyzing','approved'): raise WorkflowConflict('Cette version ne peut pas recevoir de demande de complément.')
        request_id=str(uuid.uuid4())
        with self.connection() as conn:
            self.execute(conn,'INSERT INTO complement_requests(request_id,claim_id,revision,requested_by,message,requested_fields,state,created_at) VALUES (?,?,?,?,?,?,?,?)',
                         (request_id,identifier,current['revision'],actor_id,message,json.dumps(fields),'open',utcnow()))
            cursor=self.execute(conn,"UPDATE claim_workflow SET state='needs_information',version=version+1,updated_at=? WHERE claim_id=? AND version=?",(utcnow(),identifier,current['version']))
            if cursor.rowcount!=1: raise WorkflowConflict('Version concurrente du dossier.')
        self.event(identifier,'complement.requested',{'request_id':request_id,'message':message,'fields':fields},actor_id=actor_id)
        return request_id

    def complements(self,identifier):
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT request_id,message,requested_fields,state,created_at,answered_revision FROM complement_requests WHERE claim_id=? ORDER BY created_at',(identifier,)).fetchall()
        return [dict(request_id=r[0],message=r[1],fields=decoded(r[2]),state=r[3],created_at=r[4],answered_revision=r[5]) for r in rows]

    def approve(self,identifier,run_id,actor_id,reason,expected_version):
        from .arbiter import validate_citations
        current=self.workflow(identifier)
        if current['state'] not in ('ready_for_approval','in_review','fraud_review'): raise WorkflowConflict('Une analyse actuelle terminée est requise avant validation.')
        if current['version']!=expected_version or current['active_run_id']!=run_id: raise WorkflowConflict('La proposition est périmée ; rechargez le dossier.')
        result=self.latest(identifier)
        if result['run_id']!=run_id or result.get('revision',1)!=current['revision']: raise WorkflowConflict('Analyse de la version actuelle requise.')
        if result['decision']['decision']=='undetermined': raise WorkflowConflict('La couverture reste indéterminée : demandez un complément ou corrigez les faits puis relancez l’analyse.')
        validate_citations(result['decision'],result['snapshot'])
        review_id=str(uuid.uuid4());now=utcnow()
        approval={'review_id':review_id,'run_id':run_id,'revision':current['revision'],'decision':result['decision'],'snapshot':result['snapshot'],'approved_at':now,'approved_by':actor_id,'reason':reason,'document_status':'approved_demo'}
        with self.connection() as conn:
            cursor=self.execute(conn,"UPDATE claim_workflow SET state='approved',approved_review_id=?,version=version+1,updated_at=? WHERE claim_id=? AND version=?",
                                (review_id,now,identifier,expected_version))
            if cursor.rowcount!=1: raise WorkflowConflict('Approbation concurrente ; rechargez le dossier.')
            self.execute(conn,'INSERT INTO reviews(review_id,claim_id,revision,run_id,actor_id,reason,payload,created_at) VALUES (?,?,?,?,?,?,?,?)',
                         (review_id,identifier,current['revision'],run_id,actor_id,reason,json.dumps(approval),now))
        self.event(identifier,'decision.approved',{'review_id':review_id,'revision':current['revision'],'decision':result['decision']['decision']},run_id,actor_id)
        return approval

    def reviews(self,identifier):
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT payload FROM reviews WHERE claim_id=? ORDER BY created_at',(identifier,)).fetchall()
        return [decoded(r[0]) for r in rows]

    def run_history(self,identifier):
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT payload FROM runs WHERE claim_id=? ORDER BY created_at',(identifier,)).fetchall()
        return [decoded(r[0]) for r in rows]

    def runs_by_ids(self,identifiers):
        if not identifiers:return []
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT payload FROM runs WHERE run_id IN ('+','.join('?' for _ in identifiers)+')',tuple(identifiers)).fetchall()
        return [decoded(row[0]) for row in rows]
