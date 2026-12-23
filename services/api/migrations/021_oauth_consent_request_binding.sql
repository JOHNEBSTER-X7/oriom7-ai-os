-- One-time, subject-bound consent request handles prevent forged/replayed consent submissions.
CREATE TABLE IF NOT EXISTS oriom7_oauth_consent_requests (
 request_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 request_hash CHAR(64) NOT NULL UNIQUE,
 client_id TEXT NOT NULL REFERENCES oriom7_oauth_clients(client_id) ON DELETE CASCADE,
 subject_id TEXT NOT NULL,
 redirect_uri TEXT NOT NULL,
 scopes JSONB NOT NULL,
 state TEXT NOT NULL,
 code_challenge TEXT NOT NULL,
 code_challenge_method TEXT NOT NULL CHECK(code_challenge_method='S256'),
 expires_at TIMESTAMPTZ NOT NULL,
 consumed_at TIMESTAMPTZ,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_oauth_consent_requests_expiry_idx
 ON oriom7_oauth_consent_requests(expires_at) WHERE consumed_at IS NULL;
