-- Explainable technology acquisition screening and diligence scorecards.
CREATE TABLE IF NOT EXISTS oriom7_technology_acquisition_screens (
    screen_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    opportunity_id UUID REFERENCES oriom7_technology_opportunities(opportunity_id) ON DELETE SET NULL,
    demand_id UUID REFERENCES oriom7_corporate_demand_profiles(demand_id) ON DELETE SET NULL,
    deal_room_id UUID REFERENCES oriom7_technology_deal_rooms(deal_room_id) ON DELETE SET NULL,
    target_name TEXT NOT NULL CHECK(char_length(target_name) BETWEEN 2 AND 240),
    target_type TEXT NOT NULL CHECK(target_type IN ('company','spinout','patent_portfolio','technology_asset','research_institution','other')),
    strategic_fit SMALLINT NOT NULL CHECK(strategic_fit BETWEEN 0 AND 5),
    technology_maturity SMALLINT NOT NULL CHECK(technology_maturity BETWEEN 0 AND 5),
    ip_position SMALLINT NOT NULL CHECK(ip_position BETWEEN 0 AND 5),
    market_potential SMALLINT NOT NULL CHECK(market_potential BETWEEN 0 AND 5),
    commercial_evidence SMALLINT NOT NULL CHECK(commercial_evidence BETWEEN 0 AND 5),
    team_and_execution SMALLINT NOT NULL CHECK(team_and_execution BETWEEN 0 AND 5),
    regulatory_and_compliance SMALLINT NOT NULL CHECK(regulatory_and_compliance BETWEEN 0 AND 5),
    integration_feasibility SMALLINT NOT NULL CHECK(integration_feasibility BETWEEN 0 AND 5),
    weighted_score NUMERIC(5,2) NOT NULL CHECK(weighted_score BETWEEN 0 AND 100),
    currency CHAR(3),
    indicative_value NUMERIC(20,2) CHECK(indicative_value IS NULL OR indicative_value>=0),
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','source_recorded','independently_reviewed','rights_holder_confirmed')),
    screening_status TEXT NOT NULL DEFAULT 'draft' CHECK(screening_status IN ('draft','under_review','diligence','shortlisted','rejected','paused','closed')),
    rationale TEXT NOT NULL CHECK(char_length(rationale) BETWEEN 10 AND 8000),
    key_risks TEXT[] NOT NULL DEFAULT '{}',
    source_url TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK(opportunity_id IS NOT NULL OR demand_id IS NOT NULL OR deal_room_id IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS idx_acquisition_screens_org_status ON oriom7_technology_acquisition_screens(org_id,screening_status,weighted_score DESC);
CREATE INDEX IF NOT EXISTS idx_acquisition_screens_target ON oriom7_technology_acquisition_screens(org_id,lower(target_name));
