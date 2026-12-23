-- Recurring, tenant-owned agent workflow templates.
CREATE TABLE IF NOT EXISTS oriom7_agent_schedules (
 schedule_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 2 AND 120),
 objective TEXT NOT NULL CHECK(length(objective) BETWEEN 8 AND 6000),
 steps JSONB NOT NULL CHECK(jsonb_typeof(steps)='array' AND jsonb_array_length(steps) BETWEEN 1 AND 20),
 routing_profile TEXT NOT NULL DEFAULT 'balanced' CHECK(routing_profile IN ('economy','balanced','quality','low_latency')),
 budget_cap_microusd BIGINT CHECK(budget_cap_microusd IS NULL OR budget_cap_microusd>0),
 privacy_tier TEXT NOT NULL DEFAULT 'standard' CHECK(privacy_tier IN ('standard','restricted')),
 interval_minutes INTEGER NOT NULL CHECK(interval_minutes BETWEEN 60 AND 43200),
 enabled BOOLEAN NOT NULL DEFAULT TRUE,
 next_run_at TIMESTAMPTZ NOT NULL,
 last_run_id UUID REFERENCES oriom7_agent_runs(run_id) ON DELETE SET NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_oriom7_agent_schedules_due ON oriom7_agent_schedules(enabled,next_run_at);
