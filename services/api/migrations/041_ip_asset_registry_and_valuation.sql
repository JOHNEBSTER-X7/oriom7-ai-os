-- Tenant-scoped IP asset register and transparent valuation scenarios.
CREATE TABLE IF NOT EXISTS oriom7_ip_assets (
    ip_asset_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    asset_type TEXT NOT NULL CHECK(asset_type IN ('patent_application','granted_patent','trademark','design','copyright','trade_secret','software','know_how','other')),
    title TEXT NOT NULL CHECK(char_length(title) BETWEEN 3 AND 240),
    jurisdiction TEXT,
    application_number TEXT,
    publication_number TEXT,
    registration_number TEXT,
    filing_date DATE,
    publication_date DATE,
    grant_date DATE,
    expiry_date DATE,
    recorded_owner TEXT,
    inventor_names TEXT[] NOT NULL DEFAULT '{}',
    technology_keywords TEXT[] NOT NULL DEFAULT '{}',
    source_url TEXT,
    legal_status TEXT NOT NULL DEFAULT 'unverified' CHECK(legal_status IN ('unverified','pending','granted','expired','lapsed','withdrawn','disputed','not_applicable')),
    ownership_status TEXT NOT NULL DEFAULT 'unverified' CHECK(ownership_status IN ('unverified','reported','documents_reviewed','independently_verified','disputed')),
    notes TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_ip_assets_org_created ON oriom7_ip_assets(org_id,created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ip_assets_org_expiry ON oriom7_ip_assets(org_id,expiry_date);
CREATE INDEX IF NOT EXISTS idx_ip_assets_org_numbers ON oriom7_ip_assets(org_id,application_number,publication_number);
CREATE TABLE IF NOT EXISTS oriom7_ip_valuation_scenarios (
    valuation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    ip_asset_id UUID NOT NULL REFERENCES oriom7_ip_assets(ip_asset_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    scenario_name TEXT NOT NULL CHECK(char_length(scenario_name) BETWEEN 2 AND 120),
    currency CHAR(3) NOT NULL,
    forecast_revenue NUMERIC(20,2) NOT NULL CHECK(forecast_revenue>=0),
    royalty_rate NUMERIC(8,6) NOT NULL CHECK(royalty_rate>=0 AND royalty_rate<=1),
    forecast_years INTEGER NOT NULL CHECK(forecast_years BETWEEN 1 AND 30),
    discount_rate NUMERIC(8,6) NOT NULL CHECK(discount_rate>=0 AND discount_rate<=1),
    annual_growth_rate NUMERIC(8,6) NOT NULL CHECK(annual_growth_rate>=-1 AND annual_growth_rate<=5),
    calculated_value NUMERIC(24,2) NOT NULL CHECK(calculated_value>=0),
    assumptions JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_ip_valuation_asset ON oriom7_ip_valuation_scenarios(org_id,ip_asset_id,created_at DESC);
