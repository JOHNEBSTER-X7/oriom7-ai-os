-- ORIOM7 dated pricing snapshots and provider invoice reconciliation ledger.
CREATE TABLE IF NOT EXISTS oriom7_ai_model_rate_cards (
  rate_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
  provider_key TEXT NOT NULL,
  model_id TEXT NOT NULL,
  currency CHAR(3) NOT NULL DEFAULT 'USD',
  input_cost_per_million NUMERIC(24,8) NOT NULL CHECK(input_cost_per_million >= 0),
  output_cost_per_million NUMERIC(24,8) NOT NULL CHECK(output_cost_per_million >= 0),
  cached_input_cost_per_million NUMERIC(24,8) CHECK(cached_input_cost_per_million IS NULL OR cached_input_cost_per_million >= 0),
  effective_from TIMESTAMPTZ NOT NULL,
  effective_to TIMESTAMPTZ,
  source_url TEXT,
  source_label TEXT NOT NULL,
  verified_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CHECK(effective_to IS NULL OR effective_to > effective_from)
);
CREATE INDEX IF NOT EXISTS idx_oriom7_ai_rate_cards_lookup ON oriom7_ai_model_rate_cards(org_id,provider_key,model_id,effective_from DESC);
CREATE TABLE IF NOT EXISTS oriom7_ai_provider_invoices (
  invoice_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
  provider_key TEXT NOT NULL,
  external_invoice_id TEXT NOT NULL,
  currency CHAR(3) NOT NULL,
  invoice_total_minor BIGINT NOT NULL CHECK(invoice_total_minor >= 0),
  invoice_period_start DATE,
  invoice_period_end DATE,
  invoice_date DATE,
  status TEXT NOT NULL DEFAULT 'imported' CHECK(status IN ('imported','reconciled','disputed','void')),
  imported_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(org_id,provider_key,external_invoice_id)
);
CREATE TABLE IF NOT EXISTS oriom7_ai_provider_invoice_lines (
  line_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  invoice_id UUID NOT NULL REFERENCES oriom7_ai_provider_invoices(invoice_id) ON DELETE CASCADE,
  description TEXT NOT NULL,
  model_id TEXT,
  usage_quantity NUMERIC(24,8),
  unit TEXT,
  amount_minor BIGINT NOT NULL CHECK(amount_minor >= 0),
  linked_usage_cost_microusd BIGINT NOT NULL DEFAULT 0 CHECK(linked_usage_cost_microusd >= 0),
  reconciliation_status TEXT NOT NULL DEFAULT 'unmatched' CHECK(reconciliation_status IN ('unmatched','matched','variance','excluded')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_oriom7_ai_invoice_lines_invoice ON oriom7_ai_provider_invoice_lines(invoice_id);
