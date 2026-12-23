-- Institutional partnership profiles and challenge-to-institution fit discovery.
CREATE TABLE IF NOT EXISTS oriom7_institution_partnership_profiles (
    institution_profile_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    institution_name TEXT NOT NULL CHECK(char_length(institution_name) BETWEEN 2 AND 240),
    institution_type TEXT NOT NULL CHECK(institution_type IN ('university','research_institute','hospital','government_lab','industry_consortium','other')),
    jurisdiction TEXT,
    country_code CHAR(2),
    website_url TEXT,
    partnership_contact_url TEXT,
    technology_capabilities TEXT[] NOT NULL DEFAULT '{}',
    sectors TEXT[] NOT NULL DEFAULT '{}',
    collaboration_models TEXT[] NOT NULL DEFAULT '{}',
    facilities_and_assets TEXT[] NOT NULL DEFAULT '{}',
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','source_recorded','institution_confirmed','independently_reviewed')),
    profile_status TEXT NOT NULL DEFAULT 'candidate' CHECK(profile_status IN ('candidate','screened','qualified','inactive','withdrawn')),
    evidence_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_institution_profiles_org_status ON oriom7_institution_partnership_profiles(org_id,profile_status,updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_institution_profiles_capabilities ON oriom7_institution_partnership_profiles USING GIN(technology_capabilities);

ALTER TABLE oriom7_strategic_partnerships
    ADD COLUMN IF NOT EXISTS institution_profile_id UUID
    REFERENCES oriom7_institution_partnership_profiles(institution_profile_id) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS idx_strategic_partnerships_institution
    ON oriom7_strategic_partnerships(org_id,institution_profile_id);
