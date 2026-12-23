-- ORIOM7 Global Economic Intelligence: portfolio, market-entry and capacity planning.
CREATE TABLE IF NOT EXISTS oriom7_global_business_units (
 unit_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 parent_unit_id UUID NULL REFERENCES oriom7_global_business_units(unit_id) ON DELETE SET NULL,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 2 AND 160),
 sector TEXT NOT NULL CHECK(length(sector) BETWEEN 2 AND 120),
 business_model TEXT NOT NULL CHECK(business_model IN ('saas','usage_based','marketplace','payments','licensing','services','manufacturing','infrastructure','other')),
 currency CHAR(3) NOT NULL DEFAULT 'USD',
 baseline_revenue NUMERIC(30,2) NOT NULL DEFAULT 0 CHECK(baseline_revenue >= 0),
 target_revenue NUMERIC(30,2) NOT NULL DEFAULT 0 CHECK(target_revenue >= 0),
 gross_margin_percent NUMERIC(5,2) NULL CHECK(gross_margin_percent BETWEEN 0 AND 100),
 status TEXT NOT NULL DEFAULT 'planned' CHECK(status IN ('planned','active','paused','exited')),
 created_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(org_id,name)
);
CREATE INDEX IF NOT EXISTS oriom7_global_units_org_idx ON oriom7_global_business_units(org_id,status);

CREATE TABLE IF NOT EXISTS oriom7_global_market_entries (
 market_entry_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 unit_id UUID NOT NULL REFERENCES oriom7_global_business_units(unit_id) ON DELETE CASCADE,
 country_code CHAR(2) NOT NULL,
 industry TEXT NOT NULL CHECK(length(industry) BETWEEN 2 AND 120),
 tam NUMERIC(30,2) NOT NULL CHECK(tam >= 0),
 sam NUMERIC(30,2) NOT NULL CHECK(sam >= 0),
 som NUMERIC(30,2) NOT NULL CHECK(som >= 0),
 currency CHAR(3) NOT NULL DEFAULT 'USD',
 target_penetration_percent NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK(target_penetration_percent BETWEEN 0 AND 100),
 target_entry_date DATE NULL,
 status TEXT NOT NULL DEFAULT 'research' CHECK(status IN ('research','planned','entering','active','paused','rejected')),
 assumptions JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK(sam <= tam),
 CHECK(som <= sam)
);
CREATE INDEX IF NOT EXISTS oriom7_global_markets_org_idx ON oriom7_global_market_entries(org_id,status);

CREATE TABLE IF NOT EXISTS oriom7_global_capacity_plans (
 capacity_plan_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 unit_id UUID NOT NULL REFERENCES oriom7_global_business_units(unit_id) ON DELETE CASCADE,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 2 AND 160),
 target_date DATE NOT NULL,
 workforce_fte INTEGER NOT NULL DEFAULT 0 CHECK(workforce_fte >= 0),
 annual_transaction_capacity BIGINT NOT NULL DEFAULT 0 CHECK(annual_transaction_capacity >= 0),
 monthly_compute_units NUMERIC(24,2) NOT NULL DEFAULT 0 CHECK(monthly_compute_units >= 0),
 annual_energy_kwh NUMERIC(24,2) NOT NULL DEFAULT 0 CHECK(annual_energy_kwh >= 0),
 capex_required NUMERIC(30,2) NOT NULL DEFAULT 0 CHECK(capex_required >= 0),
 currency CHAR(3) NOT NULL DEFAULT 'USD',
 status TEXT NOT NULL DEFAULT 'proposed' CHECK(status IN ('proposed','funded','in_progress','operational','cancelled')),
 created_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_global_capacity_org_idx ON oriom7_global_capacity_plans(org_id,target_date);
