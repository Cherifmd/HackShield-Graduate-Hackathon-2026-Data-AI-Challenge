"""Append-only decisions/reviews. SQLite for direct local use, PostgreSQL in Compose."""
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager

from .settings import ROOT, STORAGE
from .workflow_repository import WorkflowRepository


class Repository(WorkflowRepository):
    def __init__(self,path=None):
        self.url=os.getenv('DATABASE_URL','') if path is None else ''
        STORAGE.mkdir(parents=True,exist_ok=True)
        self.path=path or STORAGE/'vericlaim.sqlite3'

    @contextmanager
    def connection(self):
        if self.url:
            import psycopg
            connection=psycopg.connect(self.url)
        else:
            connection=sqlite3.connect(str(self.path),timeout=30)
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self):
        with self.connection() as conn:
            if self.url:
                conn.execute((ROOT/'backend/migrations/001_initial.sql').read_text())
            else:
                conn.executescript('''CREATE TABLE IF NOT EXISTS claims (claim_id TEXT PRIMARY KEY,payload TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS runs (run_id TEXT PRIMARY KEY,claim_id TEXT NOT NULL,payload TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
                CREATE TABLE IF NOT EXISTS corrections (correction_id TEXT PRIMARY KEY,claim_id TEXT NOT NULL,payload TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP);''')
        self.initialize_workflow()

    def execute(self,conn,sql,params=()):
        return conn.execute(sql.replace('?', '%s') if self.url else sql,params)

    def put_claim(self,identifier,payload):
        with self.connection() as conn:
            cursor=self.execute(conn,'INSERT INTO claims(claim_id,payload) VALUES (?,?) ON CONFLICT DO NOTHING',(identifier,json.dumps(payload)))
            inserted=cursor.rowcount==1
        if inserted: self.ensure_workflow(identifier,payload,payload.get('owner_id'))
        return inserted

    def get_claim(self,identifier):
        try:
            return self.revision_payload(identifier)
        except KeyError:
            pass
        with self.connection() as conn:
            row=self.execute(conn,'SELECT payload FROM claims WHERE claim_id=?',(identifier,)).fetchone()
        if row is None: raise KeyError(identifier)
        return json.loads(row[0]) if isinstance(row[0],str) else row[0]

    def list_claims(self):
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT claim_id,created_at FROM claims ORDER BY claim_id').fetchall()
        return [{'claim_id':r[0],'created_at':str(r[1])} for r in rows]

    def append_run(self,identifier,payload):
        with self.connection() as conn:
            self.execute(conn,'INSERT INTO runs(run_id,claim_id,payload) VALUES (?,?,?)',(payload['run_id'],identifier,json.dumps(payload)))

    def latest(self,identifier):
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT payload FROM runs WHERE claim_id=? ORDER BY created_at DESC,run_id DESC',(identifier,)).fetchall()
        if not rows: raise KeyError(identifier)
        values=[json.loads(r[0]) if isinstance(r[0],str) else r[0] for r in rows]
        return max(values,key=lambda p:p.get('analyzed_at',''))

    def history(self,identifier):
        with self.connection() as conn:
            rows=self.execute(conn,'SELECT payload FROM corrections WHERE claim_id=? ORDER BY created_at',(identifier,)).fetchall()
        return [json.loads(r[0]) if isinstance(r[0],str) else r[0] for r in rows]

    def correct(self,identifier,payload):
        self.get_claim(identifier)
        correction_id=str(uuid.uuid4())
        with self.connection() as conn:
            self.execute(conn,'INSERT INTO corrections(correction_id,claim_id,payload) VALUES (?,?,?)',(correction_id,identifier,json.dumps(payload)))
        return correction_id

    def healthy(self):
        with self.connection() as conn:
            conn.execute('SELECT 1').fetchone()
        return True
