-- ORIOM7 OAuth confidential clients, opaque access tokens and security audit log.
CREATE TABLE IF NOT EXISTS oriom7_oauth_clients (
 client_id TEXT PRIMARY KEY,
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 2 AND 120),
 client_secret_hash CHAR(64) NOT NULL,
 redirect_uris JSONB NOT NULL DEFAULT '[]'::jsonb,
 allowed_scopes JSONB NOT NULL DEFAULT '[]'::jsonb,
 grant_types JSONB NOT NULL DEFAULT '["client_credentials"]'::jsonb,
 status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','revoked')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 last_used_at TIMESTAMPTZ,
 CHECK(jsonb_typeof(redirect_uris)='array'),
 CHECK(jsonb_typeof(allowed_scopes)='array'),
 CHECK(jsonb_typeof(grant_types)='array')
);
CREATE INDEX IF NOT EXISTS oriom7_oauth_clients_org_idx ON oriom7_oauth_clients(org_id,created_at DESC);
CREATE TABLE IF NOT EXISTS oriom7_oauth_access_tokens (
 token_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 client_id TEXT NOT NULL REFERENCES oriom7_oauth_clients(client_id) ON DELETE CASCADE,
 token_hash CHAR(64) NOT NULL UNIQUE,
 scopes JSONB NOT NULL DEFAULT '[]'::jsonb,
 expires_at TIMESTAMPTZ NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 revoked_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS oriom7_oauth_tokens_client_idx ON oriom7_oauth_access_tokens(client_id,expires_at DESC);
CREATE INDEX IF NOT EXISTS oriom7_oauth_tokens_expiry_idx ON oriom7_oauth_access_tokens(expires_at) WHERE revoked_at IS NULL;
CREATE TABLE IF NOT EXISTS oriom7_security_audit_events (
 audit_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID REFERENCES oriom7_organisations(org_id) ON DELETE SET NULL,
 actor_subject TEXT,
 event_type TEXT NOT NULL,
 resource_type TEXT NOT NULL,
 resource_id TEXT,
 metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_security_audit_org_time_idx ON oriom7_security_audit_events(org_id,created_at DESC);
