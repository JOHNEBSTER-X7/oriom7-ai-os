-- Transparent, reproducible portfolio risk and commercialisation assessments.
CREATE TABLE IF NOT EXISTS oriom7_patent_portfolio_assessments (
 assessment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 ip_asset_id UUID NOT NULL REFERENCES oriom7_ip_assets(ip_asset_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 assessment_version TEXT NOT NULL DEFAULT 'v1',
 risk_score INTEGER NOT NULL CHECK(risk_score BETWEEN 0 AND 100),
 risk_band TEXT NOT NULL CHECK(risk_band IN ('low','moderate','high','critical','insufficient_evidence')),
 commercial_readiness_score INTEGER NOT NULL CHECK(commercial_readiness_score BETWEEN 0 AND 100),
 commercial_readiness_band TEXT NOT NULL CHECK(commercial_readiness_band IN ('low','developing','promising','high','insufficient_evidence')),
 component_scores JSONB NOT NULL,
 evidence_summary JSONB NOT NULL,
 limitations TEXT[] NOT NULL DEFAULT '{}',
 assessed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_patent_assessments_asset
 ON oriom7_patent_portfolio_assessments(org_id,ip_asset_id,assessed_at DESC);
CREATE INDEX IF NOT EXISTS idx_patent_assessments_org
 ON oriom7_patent_portfolio_assessments(org_id,assessed_at DESC);
