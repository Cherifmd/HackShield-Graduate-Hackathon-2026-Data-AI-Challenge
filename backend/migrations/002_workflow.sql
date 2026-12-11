CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL, role TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(user_id),
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS policy_registry (
    policy_id TEXT PRIMARY KEY, owner_id TEXT REFERENCES users(user_id),
    payload JSONB NOT NULL, version TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS claim_workflow (
    claim_id TEXT PRIMARY KEY REFERENCES claims(claim_id),
    owner_id TEXT REFERENCES users(user_id), state TEXT NOT NULL,
    revision INTEGER NOT NULL, version INTEGER NOT NULL,
    active_run_id TEXT, approved_review_id TEXT, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS claim_revisions (
    revision_id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(claim_id),
    revision INTEGER NOT NULL, payload JSONB NOT NULL, actor_id TEXT,
    reason TEXT NOT NULL, created_at TEXT NOT NULL,
    UNIQUE(claim_id, revision)
);
CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(claim_id),
    revision INTEGER NOT NULL, run_id TEXT NOT NULL, state TEXT NOT NULL,
    payload JSONB NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL, started_at TEXT, finished_at TEXT, error_code TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS jobs_one_active_revision
    ON jobs(claim_id, revision) WHERE state IN ('queued', 'running');
CREATE TABLE IF NOT EXISTS workflow_events (
    sequence BIGSERIAL PRIMARY KEY, event_id TEXT NOT NULL UNIQUE,
    claim_id TEXT NOT NULL REFERENCES claims(claim_id), run_id TEXT,
    actor_id TEXT, event_type TEXT NOT NULL, payload JSONB NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_claim_sequence ON workflow_events(claim_id, sequence);
CREATE TABLE IF NOT EXISTS complement_requests (
    request_id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(claim_id),
    revision INTEGER NOT NULL, requested_by TEXT NOT NULL,
    message TEXT NOT NULL, requested_fields JSONB NOT NULL,
    state TEXT NOT NULL, created_at TEXT NOT NULL, answered_revision INTEGER
);
CREATE TABLE IF NOT EXISTS reviews (
    review_id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(claim_id),
    revision INTEGER NOT NULL, run_id TEXT NOT NULL,
    actor_id TEXT NOT NULL, reason TEXT NOT NULL,
    payload JSONB NOT NULL, created_at TEXT NOT NULL
);
INSERT INTO schema_versions(version) VALUES (2) ON CONFLICT DO NOTHING;
