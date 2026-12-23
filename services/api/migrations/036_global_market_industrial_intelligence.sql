-- Tenant-scoped global market and industrial intelligence reports.
CREATE TABLE IF NOT EXISTS oriom7_market_intelligence_reports (
 report_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 domain TEXT NOT NULL CHECK(domain IN ('market','industry','supplier','trade','country','competitor','industrial_capacity','investment')),
 subject TEXT NOT NULL,
 geography TEXT,
 sector TEXT,
 report_text TEXT NOT NULL,
 assumptions JSONB NOT NULL DEFAULT '[]'::jsonb,
 limitations JSONB NOT NULL DEFAULT '[]'::jsonb,
 provider TEXT,
 model_id TEXT,
 estimated_cost_usd NUMERIC(18,8),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_market_intelligence_org_idx ON oriom7_market_intelligence_reports(org_id,created_at DESC);
CREATE INDEX IF NOT EXISTS oriom7_market_intelligence_subject_idx ON oriom7_market_intelligence_reports(org_id,lower(subject));
CREATE TABLE IF NOT EXISTS oriom7_market_intelligence_evidence (
 evidence_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 report_id UUID NOT NULL REFERENCES oriom7_market_intelligence_reports(report_id) ON DELETE CASCADE,
 source_kind TEXT NOT NULL CHECK(source_kind IN ('oriom7_index','external_search')),
 provider TEXT NOT NULL,
 source_id TEXT NOT NULL,
 title TEXT NOT NULL,
 canonical_url TEXT,
 excerpt TEXT NOT NULL,
 published_at TIMESTAMPTZ,
 retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_market_intelligence_evidence_idx ON oriom7_market_intelligence_evidence(report_id,retrieved_at);
