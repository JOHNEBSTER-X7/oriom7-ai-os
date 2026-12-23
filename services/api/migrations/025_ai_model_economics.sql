-- ORIOM7 AI Model Economics: tenant-scoped provider configuration and usage ledger.
CREATE TABLE IF NOT EXISTS oriom7_ai_model_providers (
  provider_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
  provider_key TEXT NOT NULL,
  provider_type TEXT NOT NULL CHECK (provider_type IN ('model_owner','inference_host','cloud_marketplace','self_hosted','gateway','specialist')),
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  billing_currency CHAR(3) NOT NULL DEFAULT 'USD',
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(org_id, provider_key)
);
CREATE TABLE IF NOT EXISTS oriom7_ai_model_usage (
  usage_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
  provider_key TEXT NOT NULL,
  model_owner TEXT,
  model_id TEXT NOT NULL,
  task_type TEXT NOT NULL DEFAULT 'text',
  request_count BIGINT NOT NULL DEFAULT 1 CHECK (request_count >= 0),
  successful_requests BIGINT NOT NULL DEFAULT 0 CHECK (successful_requests >= 0 AND successful_requests <= request_count),
  input_tokens BIGINT NOT NULL DEFAULT 0 CHECK (input_tokens >= 0),
  output_tokens BIGINT NOT NULL DEFAULT 0 CHECK (output_tokens >= 0),
  cached_input_tokens BIGINT NOT NULL DEFAULT 0 CHECK (cached_input_tokens >= 0),
  image_units NUMERIC(24,6) NOT NULL DEFAULT 0 CHECK (image_units >= 0),
  audio_seconds NUMERIC(24,6) NOT NULL DEFAULT 0 CHECK (audio_seconds >= 0),
  video_seconds NUMERIC(24,6) NOT NULL DEFAULT 0 CHECK (video_seconds >= 0),
  latency_ms BIGINT CHECK (latency_ms IS NULL OR latency_ms >= 0),
  cost_microusd BIGINT NOT NULL DEFAULT 0 CHECK (cost_microusd >= 0),
  cost_source TEXT NOT NULL DEFAULT 'estimated' CHECK (cost_source IN ('estimated','provider_reported','invoice_import','manual','unpriced')),
  occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_oriom7_ai_model_usage_org_date ON oriom7_ai_model_usage(org_id, occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_oriom7_ai_model_usage_org_provider_model ON oriom7_ai_model_usage(org_id, provider_key, model_id);
CREATE INDEX IF NOT EXISTS idx_oriom7_ai_model_providers_org ON oriom7_ai_model_providers(org_id, enabled);
