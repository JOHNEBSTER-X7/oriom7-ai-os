-- Tenant-scoped technology commercialisation opportunity registry.
CREATE TABLE IF NOT EXISTS oriom7_technology_opportunities (
    opportunity_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    opportunity_type TEXT NOT NULL CHECK (opportunity_type IN
        ('licensing','research_partnership','corporate_r_and_d_need','spinout','investment','acquisition')),
    title TEXT NOT NULL CHECK (char_length(title) BETWEEN 3 AND 240),
    description TEXT NOT NULL CHECK (char_length(description) BETWEEN 10 AND 12000),
    sector TEXT,
    technology_keywords TEXT[] NOT NULL DEFAULT '{}',
    geography TEXT,
    counterparty_name TEXT,
    counterparty_role TEXT,
    source_url TEXT,
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK (evidence_status IN
        ('unverified','source_recorded','institution_confirmed','rights_holder_confirmed')),
    workflow_status TEXT NOT NULL DEFAULT 'candidate' CHECK (workflow_status IN
        ('candidate','under_review','qualified','in_discussion','closed','withdrawn')),
    evidence_notes TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_technology_opportunities_org_created
    ON oriom7_technology_opportunities(org_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_technology_opportunities_org_type_status
    ON oriom7_technology_opportunities(org_id, opportunity_type, workflow_status);
CREATE INDEX IF NOT EXISTS idx_technology_opportunities_keywords
    ON oriom7_technology_opportunities USING GIN(technology_keywords);
