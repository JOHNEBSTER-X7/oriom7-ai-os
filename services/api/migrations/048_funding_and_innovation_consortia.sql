-- Grant programme registry, applicant eligibility profiles and innovation consortium workspaces.
CREATE TABLE IF NOT EXISTS oriom7_funding_programmes (
    programme_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    funder_name TEXT NOT NULL CHECK(char_length(funder_name) BETWEEN 2 AND 240),
    programme_name TEXT NOT NULL CHECK(char_length(programme_name) BETWEEN 3 AND 240),
    programme_type TEXT NOT NULL CHECK(programme_type IN ('grant','prize','challenge_fund','research_contract','equity_free_support','development_finance','other')),
    description TEXT NOT NULL CHECK(char_length(description) BETWEEN 10 AND 12000),
    source_url TEXT,
    countries TEXT[] NOT NULL DEFAULT '{}',
    eligible_applicant_types TEXT[] NOT NULL DEFAULT '{}',
    eligible_sectors TEXT[] NOT NULL DEFAULT '{}',
    technology_keywords TEXT[] NOT NULL DEFAULT '{}',
    funding_currency CHAR(3),
    funding_min NUMERIC(20,2) CHECK(funding_min IS NULL OR funding_min>=0),
    funding_max NUMERIC(20,2) CHECK(funding_max IS NULL OR funding_max>=0),
    deadline DATE,
    programme_status TEXT NOT NULL DEFAULT 'unverified' CHECK(programme_status IN ('unverified','open_reported','confirmed_open','closed','forecasted','withdrawn')),
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','source_recorded','funder_confirmed','independently_reviewed')),
    terms_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK(funding_min IS NULL OR funding_max IS NULL OR funding_max>=funding_min)
);
CREATE INDEX IF NOT EXISTS idx_funding_programmes_org_status ON oriom7_funding_programmes(org_id,programme_status,deadline);
CREATE INDEX IF NOT EXISTS idx_funding_programmes_keywords ON oriom7_funding_programmes USING GIN(technology_keywords);

CREATE TABLE IF NOT EXISTS oriom7_funding_applicant_profiles (
    applicant_profile_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    applicant_name TEXT NOT NULL CHECK(char_length(applicant_name) BETWEEN 2 AND 240),
    applicant_type TEXT NOT NULL CHECK(applicant_type IN ('individual','startup','sme','large_company','university','research_institute','nonprofit','public_body','consortium','other')),
    country_code CHAR(2),
    incorporation_status TEXT NOT NULL DEFAULT 'unknown' CHECK(incorporation_status IN ('unknown','unincorporated','incorporated')),
    company_age_years SMALLINT CHECK(company_age_years IS NULL OR company_age_years BETWEEN 0 AND 200),
    sectors TEXT[] NOT NULL DEFAULT '{}',
    technology_keywords TEXT[] NOT NULL DEFAULT '{}',
    project_summary TEXT NOT NULL CHECK(char_length(project_summary) BETWEEN 10 AND 8000),
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','source_recorded','applicant_confirmed','independently_reviewed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_funding_applicants_org ON oriom7_funding_applicant_profiles(org_id,applicant_type,country_code);

CREATE TABLE IF NOT EXISTS oriom7_innovation_consortia (
    consortium_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    programme_id UUID REFERENCES oriom7_funding_programmes(programme_id) ON DELETE SET NULL,
    challenge_id UUID REFERENCES oriom7_innovation_challenges(challenge_id) ON DELETE SET NULL,
    consortium_name TEXT NOT NULL CHECK(char_length(consortium_name) BETWEEN 3 AND 240),
    objective TEXT NOT NULL CHECK(char_length(objective) BETWEEN 10 AND 8000),
    lead_organisation TEXT NOT NULL CHECK(char_length(lead_organisation) BETWEEN 2 AND 240),
    consortium_status TEXT NOT NULL DEFAULT 'forming' CHECK(consortium_status IN ('forming','partner_identification','drafting','submitted','awarded','declined','closed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_innovation_consortia_org_status ON oriom7_innovation_consortia(org_id,consortium_status,updated_at DESC);

CREATE TABLE IF NOT EXISTS oriom7_innovation_consortium_members (
    member_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    consortium_id UUID NOT NULL REFERENCES oriom7_innovation_consortia(consortium_id) ON DELETE CASCADE,
    institution_profile_id UUID REFERENCES oriom7_institution_partnership_profiles(institution_profile_id) ON DELETE SET NULL,
    organisation_name TEXT NOT NULL CHECK(char_length(organisation_name) BETWEEN 2 AND 240),
    member_role TEXT NOT NULL CHECK(member_role IN ('coordinator','research_partner','industry_partner','technology_provider','end_user','investor','other')),
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','invited','interest_reported','confirmed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_consortium_members_org ON oriom7_innovation_consortium_members(org_id,consortium_id);
