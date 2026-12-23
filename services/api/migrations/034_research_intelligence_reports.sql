-- Persisted, provenance-aware tenant research reports and evidence snapshots.
CREATE TABLE IF NOT EXISTS oriom7_research_reports (
 report_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL, research_question TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'completed' CHECK(status IN ('completed','failed')),
 routing_profile TEXT NOT NULL CHECK(routing_profile IN ('economy','balanced','quality','low_latency')),
 privacy_tier TEXT NOT NULL CHECK(privacy_tier IN ('standard','restricted')),
 provider TEXT, model_id TEXT, report_text TEXT NOT NULL, findings JSONB NOT NULL DEFAULT '[]'::jsonb,
 limitations JSONB NOT NULL DEFAULT '[]'::jsonb, evidence_count INTEGER NOT NULL DEFAULT 0 CHECK(evidence_count>=0),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_research_reports_org_idx ON oriom7_research_reports(org_id,created_at DESC);
CREATE TABLE IF NOT EXISTS oriom7_research_evidence (
 evidence_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 report_id UUID NOT NULL REFERENCES oriom7_research_reports(report_id) ON DELETE CASCADE,
 source_kind TEXT NOT NULL CHECK(source_kind IN ('oriom7_index','enterprise_connector','external_search')),
 provider TEXT NOT NULL, source_id TEXT, title TEXT NOT NULL, canonical_url TEXT, excerpt TEXT NOT NULL,
 connection_id UUID REFERENCES oriom7_external_connections(connection_id) ON DELETE SET NULL,
 source_published_at TIMESTAMPTZ, retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 content_hash TEXT, permission_snapshot JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS oriom7_research_evidence_report_idx ON oriom7_research_evidence(report_id,retrieved_at);