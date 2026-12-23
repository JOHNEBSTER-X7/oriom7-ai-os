-- ORIOM7 Global Scale Engine: versioned, tenant-scoped strategic scenarios.
CREATE TABLE IF NOT EXISTS oriom7_global_scale_scenarios (
 scenario_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 name TEXT NOT NULL CHECK (length(name) BETWEEN 2 AND 160),
 metric TEXT NOT NULL CHECK (metric IN ('arr','revenue','bookings','gmv','market_capitalisation','enterprise_value','aum','balance_sheet_assets','economic_value')),
 currency CHAR(3) NOT NULL DEFAULT 'USD',
 baseline_amount NUMERIC(30,2) NOT NULL CHECK (baseline_amount >= 0),
 target_amount NUMERIC(30,2) NOT NULL CHECK (target_amount > 0),
 horizon_years INTEGER NOT NULL CHECK (horizon_years BETWEEN 1 AND 100),
 baseline_date DATE NOT NULL,
 target_date DATE NOT NULL,
 assumptions JSONB NOT NULL DEFAULT '{}'::jsonb,
 status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','review','approved','archived')),
 created_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK (target_date > baseline_date),
 CHECK (target_amount >= baseline_amount)
);
CREATE INDEX IF NOT EXISTS oriom7_global_scale_org_updated_idx
 ON oriom7_global_scale_scenarios(org_id, updated_at DESC);
