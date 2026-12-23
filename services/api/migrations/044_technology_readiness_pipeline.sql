-- Technology readiness and commercialisation project pipeline with immutable assessment history.
CREATE TABLE IF NOT EXISTS oriom7_technology_readiness_projects (
    project_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    title TEXT NOT NULL CHECK(char_length(title) BETWEEN 3 AND 240),
    description TEXT NOT NULL CHECK(char_length(description) BETWEEN 10 AND 12000),
    technology_keywords TEXT[] NOT NULL DEFAULT '{}',
    sector TEXT,
    originating_institution TEXT,
    lead_company TEXT,
    jurisdiction TEXT,
    target_market TEXT,
    technology_readiness_level SMALLINT NOT NULL CHECK(technology_readiness_level BETWEEN 1 AND 9),
    market_readiness_level SMALLINT NOT NULL DEFAULT 1 CHECK(market_readiness_level BETWEEN 1 AND 9),
    development_stage TEXT NOT NULL DEFAULT 'research' CHECK(development_stage IN ('research','validation','prototype','pilot','demonstration','commercial_launch','scaling')),
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','source_recorded','independently_reviewed','institution_confirmed')),
    workflow_status TEXT NOT NULL DEFAULT 'candidate' CHECK(workflow_status IN ('candidate','assessment','development','partner_search','commercialisation','paused','completed','withdrawn')),
    evidence_notes TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_technology_readiness_org_status ON oriom7_technology_readiness_projects(org_id,workflow_status,updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_technology_readiness_keywords ON oriom7_technology_readiness_projects USING GIN(technology_keywords);
CREATE TABLE IF NOT EXISTS oriom7_technology_readiness_assessments (
    assessment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES oriom7_technology_readiness_projects(project_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    technology_readiness_level SMALLINT NOT NULL CHECK(technology_readiness_level BETWEEN 1 AND 9),
    market_readiness_level SMALLINT NOT NULL CHECK(market_readiness_level BETWEEN 1 AND 9),
    development_stage TEXT NOT NULL CHECK(development_stage IN ('research','validation','prototype','pilot','demonstration','commercial_launch','scaling')),
    evidence_status TEXT NOT NULL CHECK(evidence_status IN ('unverified','source_recorded','independently_reviewed','institution_confirmed')),
    rationale TEXT NOT NULL CHECK(char_length(rationale) BETWEEN 10 AND 5000),
    evidence_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_readiness_assessments_project ON oriom7_technology_readiness_assessments(org_id,project_id,created_at DESC);
