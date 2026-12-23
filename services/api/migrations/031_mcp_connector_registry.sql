-- Tenant-scoped MCP server registry, discovered capabilities and human-approved calls.
CREATE TABLE IF NOT EXISTS oriom7_mcp_servers (
 server_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 2 AND 120),
 endpoint_url TEXT NOT NULL,
 auth_type TEXT NOT NULL DEFAULT 'none' CHECK(auth_type IN ('none','bearer_env')),
 credential_env_name TEXT,
 enabled BOOLEAN NOT NULL DEFAULT TRUE,
 protocol_version TEXT,
 server_info JSONB NOT NULL DEFAULT '{}'::jsonb,
 capabilities JSONB NOT NULL DEFAULT '{}'::jsonb,
 discovered_at TIMESTAMPTZ,
 created_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(org_id,name),
 CHECK((auth_type='none' AND credential_env_name IS NULL) OR (auth_type='bearer_env' AND credential_env_name ~ '^[A-Z][A-Z0-9_]{2,127}$'))
);
CREATE INDEX IF NOT EXISTS idx_oriom7_mcp_servers_org ON oriom7_mcp_servers(org_id,enabled);
CREATE TABLE IF NOT EXISTS oriom7_mcp_tools (
 tool_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 server_id UUID NOT NULL REFERENCES oriom7_mcp_servers(server_id) ON DELETE CASCADE,
 tool_name TEXT NOT NULL CHECK(length(tool_name) BETWEEN 1 AND 200),
 description TEXT NOT NULL DEFAULT '',
 input_schema JSONB NOT NULL DEFAULT '{}'::jsonb,
 discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(server_id,tool_name)
);
CREATE TABLE IF NOT EXISTS oriom7_mcp_actions (
 action_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 server_id UUID NOT NULL REFERENCES oriom7_mcp_servers(server_id) ON DELETE CASCADE,
 requested_by TEXT NOT NULL,
 tool_name TEXT NOT NULL,
 arguments JSONB NOT NULL DEFAULT '{}'::jsonb,
 status TEXT NOT NULL DEFAULT 'pending_approval' CHECK(status IN ('pending_approval','approved','executing','completed','failed','rejected')),
 approved_by TEXT,
 approved_at TIMESTAMPTZ,
 result JSONB,
 error_code TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 completed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_oriom7_mcp_actions_org ON oriom7_mcp_actions(org_id,created_at DESC);
