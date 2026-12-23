-- Tenant-scoped institutional investment and venture relationship directory.
CREATE TABLE IF NOT EXISTS oriom7_institutional_venture_entities (
    entity_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    institution_name TEXT NOT NULL CHECK (char_length(institution_name) BETWEEN 2 AND 240),
    entity_name TEXT NOT NULL CHECK (char_length(entity_name) BETWEEN 2 AND 240),
    entity_type TEXT NOT NULL CHECK (entity_type IN (
        'university_venture_fund',
        'institutional_investment_programme',
        'corporate_venture_relationship',
        'accelerator',
        'incubator',
        'venture_studio',
        'endowment_investment_vehicle',
        'spinout_portfolio'
    )),
    jurisdiction TEXT,
    country_code TEXT CHECK (country_code IS NULL OR country_code ~ '^[A-Z]{2}$'),
    website_url TEXT,
    investment_stage TEXT[] NOT NULL DEFAULT '{}',
    sector_focus TEXT[] NOT NULL DEFAULT '{}',
    geography_focus TEXT[] NOT NULL DEFAULT '{}',
    mandate_summary TEXT,
    source_url TEXT,
    source_checked_at TIMESTAMPTZ,
    evidence_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (evidence_status IN ('unverified','source_recorded','institution_confirmed')),
    evidence_notes TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_institutional_venture_entities_org_type
    ON oriom7_institutional_venture_entities(org_id, entity_type, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_institutional_venture_entities_org_country
    ON oriom7_institutional_venture_entities(org_id, country_code);
CREATE INDEX IF NOT EXISTS idx_institutional_venture_entities_org_institution
    ON oriom7_institutional_venture_entities(org_id, lower(institution_name));
