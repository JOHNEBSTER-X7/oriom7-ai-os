-- OAuth-connected external SaaS accounts. Tokens are envelope-encrypted by the API.
CREATE TABLE IF NOT EXISTS oriom7_external_connections (
 connection_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 provider TEXT NOT NULL CHECK(provider IN ('google_workspace','microsoft_365','slack','notion','github')),
 provider_account_id TEXT,
 account_label TEXT,
 access_token_ciphertext TEXT NOT NULL,
 refresh_token_ciphertext TEXT,
 token_expires_at TIMESTAMPTZ,
 granted_scopes JSONB NOT NULL DEFAULT '[]'::jsonb,
 status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','revoked','reauthorization_required')),
 connected_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(org_id,provider,provider_account_id)
);
CREATE TABLE IF NOT EXISTS oriom7_external_oauth_states (
 state_hash TEXT PRIMARY KEY,
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 provider TEXT NOT NULL CHECK(provider IN ('google_workspace','microsoft_365','slack','notion','github')),
 subject_id TEXT NOT NULL,
 code_verifier_ciphertext TEXT NOT NULL,
 expires_at TIMESTAMPTZ NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_oriom7_external_connections_org ON oriom7_external_connections(org_id,status);
