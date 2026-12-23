-- Corporate innovation challenges and governed strategic partnership pipeline.
CREATE TABLE IF NOT EXISTS oriom7_innovation_challenges (
    challenge_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    organisation_name TEXT NOT NULL CHECK(char_length(organisation_name) BETWEEN 2 AND 240),
    title TEXT NOT NULL CHECK(char_length(title) BETWEEN 3 AND 240),
    description TEXT NOT NULL CHECK(char_length(description) BETWEEN 10 AND 12000),
    sector TEXT,
    technology_keywords TEXT[] NOT NULL DEFAULT '{}',
    target_geographies TEXT[] NOT NULL DEFAULT '{}',
    collaboration_models TEXT[] NOT NULL DEFAULT '{}',
    budget_currency CHAR(3),
    budget_min NUMERIC(20,2) CHECK(budget_min IS NULL OR budget_min>=0),
    budget_max NUMERIC(20,2) CHECK(budget_max IS NULL OR budget_max>=0),
    minimum_trl SMALLINT CHECK(minimum_trl IS NULL OR minimum_trl BETWEEN 1 AND 9),
    maximum_trl SMALLINT CHECK(maximum_trl IS NULL OR maximum_trl BETWEEN 1 AND 9),
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','source_recorded','organisation_confirmed')),
    workflow_status TEXT NOT NULL DEFAULT 'draft' CHECK(workflow_status IN ('draft','open','reviewing','partner_selected','paused','closed','withdrawn')),
    source_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK(budget_min IS NULL OR budget_max IS NULL OR budget_max>=budget_min),
    CHECK(minimum_trl IS NULL OR maximum_trl IS NULL OR maximum_trl>=minimum_trl)
);
CREATE INDEX IF NOT EXISTS idx_innovation_challenges_org_status ON oriom7_innovation_challenges(org_id,workflow_status,updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_innovation_challenges_keywords ON oriom7_innovation_challenges USING GIN(technology_keywords);

CREATE TABLE IF NOT EXISTS oriom7_strategic_partnerships (
    partnership_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    challenge_id UUID NOT NULL REFERENCES oriom7_innovation_challenges(challenge_id) ON DELETE CASCADE,
    project_id UUID REFERENCES oriom7_technology_readiness_projects(project_id) ON DELETE SET NULL,
    partner_name TEXT NOT NULL CHECK(char_length(partner_name) BETWEEN 2 AND 240),
    partner_type TEXT NOT NULL CHECK(partner_type IN ('university','research_institute','company','government','investor','nonprofit','other')),
    collaboration_model TEXT NOT NULL CHECK(collaboration_model IN ('research','joint_development','licensing','pilot','commercialisation','investment','joint_venture','other')),
    fit_score NUMERIC(5,2) NOT NULL CHECK(fit_score BETWEEN 0 AND 100),
    qualification_status TEXT NOT NULL DEFAULT 'unverified' CHECK(qualification_status IN ('unverified','source_recorded','identity_checked','authority_checked')),
    pipeline_status TEXT NOT NULL DEFAULT 'identified' CHECK(pipeline_status IN ('identified','screening','contact_planned','engaged','negotiation','approved','declined','on_hold','completed')),
    rationale TEXT NOT NULL CHECK(char_length(rationale) BETWEEN 10 AND 5000),
    source_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_strategic_partnerships_org_pipeline ON oriom7_strategic_partnerships(org_id,pipeline_status,fit_score DESC);
