-- ORIOM7 organisation workspaces, scoped API keys and usage ledger.
CREATE TABLE IF NOT EXISTS oriom7_organisations (
 org_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 name TEXT NOT NULL,
 slug TEXT NOT NULL UNIQUE,
 created_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS oriom7_org_members (
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 subject_id TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('owner','admin','member','billing')),
 status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','suspended')),
 joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 PRIMARY KEY(org_id,subject_id)
);
CREATE INDEX IF NOT EXISTS oriom7_org_members_subject_idx ON oriom7_org_members(subject_id,status);
CREATE TABLE IF NOT EXISTS oriom7_api_keys (
 key_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 name TEXT NOT NULL,
 key_prefix TEXT NOT NULL,
 key_hash CHAR(64) NOT NULL UNIQUE,
 scopes JSONB NOT NULL DEFAULT '[]'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 last_used_at TIMESTAMPTZ,
 revoked_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS oriom7_api_keys_org_idx ON oriom7_api_keys(org_id,created_at DESC);
CREATE TABLE IF NOT EXISTS oriom7_usage_events (
 event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 subject_id TEXT,
 api_key_id UUID REFERENCES oriom7_api_keys(key_id) ON DELETE SET NULL,
 route TEXT NOT NULL,
 input_tokens BIGINT NOT NULL DEFAULT 0 CHECK(input_tokens>=0),
 output_tokens BIGINT NOT NULL DEFAULT 0 CHECK(output_tokens>=0),
 cost_microusd BIGINT NOT NULL DEFAULT 0 CHECK(cost_microusd>=0),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_usage_org_time_idx ON oriom7_usage_events(org_id,created_at DESC);
