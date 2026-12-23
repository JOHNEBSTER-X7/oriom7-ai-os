-- ORIOM7 ARR Growth Engine: tenant-scoped commercial pipeline and immutable ARR movements.
CREATE TABLE IF NOT EXISTS oriom7_growth_segments (
 segment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 2 AND 120),
 description TEXT NOT NULL DEFAULT '',
 icp_score NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK(icp_score BETWEEN 0 AND 100),
 created_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(org_id,name)
);
CREATE INDEX IF NOT EXISTS oriom7_growth_segments_org_idx ON oriom7_growth_segments(org_id,created_at DESC);

CREATE TABLE IF NOT EXISTS oriom7_growth_opportunities (
 opportunity_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 segment_id UUID REFERENCES oriom7_growth_segments(segment_id) ON DELETE SET NULL,
 account_name TEXT NOT NULL CHECK(length(account_name) BETWEEN 2 AND 200),
 title TEXT NOT NULL CHECK(length(title) BETWEEN 2 AND 200),
 stage TEXT NOT NULL DEFAULT 'discovery' CHECK(stage IN ('discovery','qualified','pilot','proposal','negotiation','closed_won','closed_lost')),
 currency CHAR(3) NOT NULL DEFAULT 'USD',
 annual_contract_value_minor BIGINT NOT NULL DEFAULT 0 CHECK(annual_contract_value_minor>=0),
 probability NUMERIC(5,2) NOT NULL DEFAULT 10 CHECK(probability BETWEEN 0 AND 100),
 expected_close_date DATE,
 source_channel TEXT NOT NULL DEFAULT 'unspecified',
 loss_reason TEXT,
 created_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_growth_opps_org_stage_idx ON oriom7_growth_opportunities(org_id,stage,updated_at DESC);

-- ARR movements are append-only commercial facts. Values are stored in minor currency units.
-- event_type is constrained to movements in recurring contracted revenue; one-off fees are excluded.
CREATE TABLE IF NOT EXISTS oriom7_arr_movements (
 movement_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 account_name TEXT NOT NULL CHECK(length(account_name) BETWEEN 2 AND 200),
 event_type TEXT NOT NULL CHECK(event_type IN ('new','expansion','contraction','churn','correction')),
 currency CHAR(3) NOT NULL DEFAULT 'USD',
 amount_minor BIGINT NOT NULL CHECK(amount_minor>0),
 effective_date DATE NOT NULL,
 source_reference TEXT NOT NULL,
 notes TEXT NOT NULL DEFAULT '',
 created_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(org_id,source_reference)
);
CREATE INDEX IF NOT EXISTS oriom7_arr_movements_org_date_idx ON oriom7_arr_movements(org_id,effective_date,movement_id);
