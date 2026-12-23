-- OAuth authorisation-code + PKCE and rotating refresh-token support.
ALTER TABLE oriom7_oauth_clients
 ADD COLUMN IF NOT EXISTS consent_required BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE oriom7_oauth_access_tokens
 ADD COLUMN IF NOT EXISTS refresh_token_hash CHAR(64),
 ADD COLUMN IF NOT EXISTS refresh_expires_at TIMESTAMPTZ,
 ADD COLUMN IF NOT EXISTS subject_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS oriom7_oauth_refresh_hash_idx
 ON oriom7_oauth_access_tokens(refresh_token_hash) WHERE refresh_token_hash IS NOT NULL;
CREATE TABLE IF NOT EXISTS oriom7_oauth_authorization_codes (
 code_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 code_hash CHAR(64) NOT NULL UNIQUE,
 client_id TEXT NOT NULL REFERENCES oriom7_oauth_clients(client_id) ON DELETE CASCADE,
 subject_id TEXT NOT NULL,
 redirect_uri TEXT NOT NULL,
 scopes JSONB NOT NULL,
 code_challenge TEXT NOT NULL,
 code_challenge_method TEXT NOT NULL CHECK(code_challenge_method='S256'),
 expires_at TIMESTAMPTZ NOT NULL,
 consumed_at TIMESTAMPTZ,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_oauth_codes_expiry_idx
 ON oriom7_oauth_authorization_codes(expires_at) WHERE consumed_at IS NULL;
CREATE TABLE IF NOT EXISTS oriom7_oauth_user_consents (
 client_id TEXT NOT NULL REFERENCES oriom7_oauth_clients(client_id) ON DELETE CASCADE,
 subject_id TEXT NOT NULL,
 scopes JSONB NOT NULL,
 granted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 revoked_at TIMESTAMPTZ,
 PRIMARY KEY(client_id,subject_id)
);
CREATE INDEX IF NOT EXISTS oriom7_oauth_consents_subject_idx
 ON oriom7_oauth_user_consents(subject_id,client_id) WHERE revoked_at IS NULL;
