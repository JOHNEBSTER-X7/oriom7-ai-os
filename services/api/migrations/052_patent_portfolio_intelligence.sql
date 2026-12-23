-- Evidence snapshots for patent portfolio intelligence.
CREATE TABLE IF NOT EXISTS oriom7_patent_portfolio_snapshots (
 snapshot_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 ip_asset_id UUID NOT NULL REFERENCES oriom7_ip_assets(ip_asset_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 provider TEXT NOT NULL DEFAULT 'uspto_odp',
 application_number TEXT NOT NULL,
 bibliographic_data JSONB NOT NULL DEFAULT '{}'::jsonb,
 assignment_records JSONB NOT NULL DEFAULT '[]'::jsonb,
 continuity_records JSONB NOT NULL DEFAULT '{}'::jsonb,
 technology_classifications JSONB NOT NULL DEFAULT '{}'::jsonb,
 source_urls TEXT[] NOT NULL DEFAULT '{}',
 retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 review_status TEXT NOT NULL DEFAULT 'unreviewed' CHECK(review_status IN ('unreviewed','reviewed','disputed'))
);
CREATE INDEX IF NOT EXISTS idx_patent_portfolio_snapshots_asset
 ON oriom7_patent_portfolio_snapshots(org_id,ip_asset_id,retrieved_at DESC);
