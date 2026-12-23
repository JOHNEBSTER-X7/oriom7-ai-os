-- Persist model-routing decisions alongside AI usage for explainability and cost governance.
ALTER TABLE oriom7_ai_model_usage
  ADD COLUMN IF NOT EXISTS routing_profile TEXT NOT NULL DEFAULT 'balanced'
    CHECK (routing_profile IN ('economy','balanced','quality','low_latency')),
  ADD COLUMN IF NOT EXISTS fallback_used BOOLEAN NOT NULL DEFAULT FALSE,
  ADD COLUMN IF NOT EXISTS budget_cap_microusd BIGINT
    CHECK (budget_cap_microusd IS NULL OR budget_cap_microusd > 0),
  ADD COLUMN IF NOT EXISTS privacy_tier TEXT NOT NULL DEFAULT 'standard'
    CHECK (privacy_tier IN ('standard','restricted'));
