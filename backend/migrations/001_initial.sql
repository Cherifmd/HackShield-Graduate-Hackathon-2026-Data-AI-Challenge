CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS schema_versions (version INTEGER PRIMARY KEY, applied_at TIMESTAMPTZ DEFAULT now());
CREATE TABLE IF NOT EXISTS claims (claim_id TEXT PRIMARY KEY, payload JSONB NOT NULL, created_at TIMESTAMPTZ DEFAULT now());
CREATE TABLE IF NOT EXISTS runs (run_id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(claim_id), payload JSONB NOT NULL, created_at TIMESTAMPTZ DEFAULT now());
CREATE INDEX IF NOT EXISTS runs_claim_id ON runs(claim_id, created_at DESC);
CREATE TABLE IF NOT EXISTS corrections (correction_id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(claim_id), payload JSONB NOT NULL, created_at TIMESTAMPTZ DEFAULT now());
INSERT INTO schema_versions(version) VALUES (1) ON CONFLICT DO NOTHING;
