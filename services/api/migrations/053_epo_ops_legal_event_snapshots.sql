-- Extend patent snapshots for EPO OPS and jurisdiction-aware evidence events.
ALTER TABLE oriom7_patent_portfolio_snapshots
 ADD COLUMN IF NOT EXISTS legal_event_records JSONB NOT NULL DEFAULT '[]'::jsonb,
 ADD COLUMN IF NOT EXISTS family_members JSONB NOT NULL DEFAULT '[]'::jsonb;
CREATE INDEX IF NOT EXISTS idx_patent_portfolio_snapshots_provider
 ON oriom7_patent_portfolio_snapshots(org_id,provider,retrieved_at DESC);
