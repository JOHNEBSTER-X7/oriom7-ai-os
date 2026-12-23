-- Public data provider registry and auditable query snapshots.
CREATE TABLE IF NOT EXISTS oriom7_public_data_queries (
 query_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 provider TEXT NOT NULL,
 query_type TEXT NOT NULL,
 query_parameters JSONB NOT NULL,
 response_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 result_count INTEGER NOT NULL DEFAULT 0 CHECK(result_count>=0),
 source_url TEXT NOT NULL,
 retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_public_data_queries_org_idx ON oriom7_public_data_queries(org_id,retrieved_at DESC);
