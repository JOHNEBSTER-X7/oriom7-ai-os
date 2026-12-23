-- ORIOM7 tenant-scoped agent definitions, workflow runs, steps and approvals.
CREATE TABLE IF NOT EXISTS oriom7_agents (
  agent_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
  name TEXT NOT NULL CHECK(length(name) BETWEEN 2 AND 120),
  role_key TEXT NOT NULL,
  instructions TEXT NOT NULL,
  allowed_tools JSONB NOT NULL DEFAULT '[]'::jsonb,
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  created_by TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(org_id,name)
);
CREATE INDEX IF NOT EXISTS idx_oriom7_agents_org ON oriom7_agents(org_id,enabled);
CREATE TABLE IF NOT EXISTS oriom7_agent_runs (
  run_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
  created_by TEXT NOT NULL,
  objective TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','awaiting_approval','running','completed','failed','cancelled')),
  routing_profile TEXT NOT NULL DEFAULT 'balanced' CHECK(routing_profile IN ('economy','balanced','quality','low_latency')),
  budget_cap_microusd BIGINT CHECK(budget_cap_microusd IS NULL OR budget_cap_microusd>0),
  privacy_tier TEXT NOT NULL DEFAULT 'standard' CHECK(privacy_tier IN ('standard','restricted')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  started_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_oriom7_agent_runs_org ON oriom7_agent_runs(org_id,created_at DESC);
CREATE TABLE IF NOT EXISTS oriom7_agent_steps (
  step_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id UUID NOT NULL REFERENCES oriom7_agent_runs(run_id) ON DELETE CASCADE,
  sequence_no INTEGER NOT NULL CHECK(sequence_no BETWEEN 1 AND 20),
  agent_id UUID REFERENCES oriom7_agents(agent_id) ON DELETE SET NULL,
  agent_role TEXT NOT NULL,
  objective TEXT NOT NULL,
  required_tool TEXT NOT NULL CHECK(required_tool IN ('assistant.generate','knowledge.search','report.summarise')),
  requires_approval BOOLEAN NOT NULL DEFAULT TRUE,
  approved_by TEXT,
  approved_at TIMESTAMPTZ,
  status TEXT NOT NULL DEFAULT 'pending_approval' CHECK(status IN ('pending_approval','ready','running','completed','failed','skipped')),
  result JSONB,
  error_code TEXT,
  started_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ,
  UNIQUE(run_id,sequence_no)
);
CREATE INDEX IF NOT EXISTS idx_oriom7_agent_steps_run ON oriom7_agent_steps(run_id,sequence_no);
CREATE TABLE IF NOT EXISTS oriom7_agent_audit_events (
  event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id UUID NOT NULL REFERENCES oriom7_agent_runs(run_id) ON DELETE CASCADE,
  step_id UUID REFERENCES oriom7_agent_steps(step_id) ON DELETE SET NULL,
  actor_subject TEXT NOT NULL,
  event_type TEXT NOT NULL CHECK(event_type IN ('run_created','step_approved','step_started','step_completed','step_failed','run_cancelled')),
  detail JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_oriom7_agent_audit_run ON oriom7_agent_audit_events(run_id,created_at);
