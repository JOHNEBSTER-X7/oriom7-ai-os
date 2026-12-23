-- Durable agent step queue with leases, retries and dead-letter state.
CREATE TABLE IF NOT EXISTS oriom7_agent_jobs (
  job_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id UUID NOT NULL REFERENCES oriom7_agent_runs(run_id) ON DELETE CASCADE,
  step_id UUID NOT NULL UNIQUE REFERENCES oriom7_agent_steps(step_id) ON DELETE CASCADE,
  status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','running','completed','dead','cancelled')),
  attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts>=0),
  max_attempts INTEGER NOT NULL DEFAULT 3 CHECK(max_attempts BETWEEN 1 AND 5),
  available_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  locked_at TIMESTAMPTZ,
  locked_by TEXT,
  last_error TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_oriom7_agent_jobs_claim ON oriom7_agent_jobs(status,available_at,created_at);
CREATE INDEX IF NOT EXISTS idx_oriom7_agent_jobs_run ON oriom7_agent_jobs(run_id,created_at);
