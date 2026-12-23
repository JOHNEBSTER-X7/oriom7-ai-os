-- Corporate technology demand, strategic investor profiles and explainable candidate matching.
CREATE TABLE IF NOT EXISTS oriom7_corporate_demand_profiles (
    demand_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    demand_type TEXT NOT NULL CHECK (demand_type IN
        ('corporate_r_and_d','technology_acquisition','industrial_buyer','corporate_venture_capital','strategic_investor')),
    organisation_name TEXT NOT NULL CHECK (char_length(organisation_name) BETWEEN 2 AND 240),
    description TEXT NOT NULL CHECK (char_length(description) BETWEEN 10 AND 12000),
    sector TEXT,
    technology_keywords TEXT[] NOT NULL DEFAULT '{}',
    geography TEXT,
    collaboration_models TEXT[] NOT NULL DEFAULT '{}',
    budget_band TEXT,
    investment_stage TEXT,
    source_url TEXT,
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK (evidence_status IN
        ('unverified','source_recorded','organisation_confirmed')),
    status TEXT NOT NULL DEFAULT 'candidate' CHECK (status IN
        ('candidate','under_review','active','paused','closed')),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_corporate_demand_org_status
    ON oriom7_corporate_demand_profiles(org_id,status,demand_type);
CREATE INDEX IF NOT EXISTS idx_corporate_demand_keywords
    ON oriom7_corporate_demand_profiles USING GIN(technology_keywords);
