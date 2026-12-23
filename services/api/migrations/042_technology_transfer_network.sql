-- Tenant-managed technology transfer office directory and evidence-qualified licensing listings.
CREATE TABLE IF NOT EXISTS oriom7_technology_transfer_offices (
    tto_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    institution_name TEXT NOT NULL CHECK(char_length(institution_name) BETWEEN 2 AND 240),
    institution_type TEXT NOT NULL DEFAULT 'university' CHECK(institution_type IN ('university','research_institute','hospital','government_lab','other')),
    jurisdiction TEXT,
    country_code CHAR(2),
    website_url TEXT,
    tto_url TEXT,
    contact_url TEXT,
    technology_focus TEXT[] NOT NULL DEFAULT '{}',
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','source_recorded','institution_confirmed')),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_tto_org_name ON oriom7_technology_transfer_offices(org_id,lower(institution_name));
CREATE TABLE IF NOT EXISTS oriom7_technology_transfer_listings (
    listing_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    tto_id UUID NOT NULL REFERENCES oriom7_technology_transfer_offices(tto_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    title TEXT NOT NULL CHECK(char_length(title) BETWEEN 3 AND 240),
    summary TEXT NOT NULL CHECK(char_length(summary) BETWEEN 10 AND 10000),
    technology_keywords TEXT[] NOT NULL DEFAULT '{}',
    sector TEXT,
    jurisdiction TEXT,
    patent_identifiers TEXT[] NOT NULL DEFAULT '{}',
    licensing_model TEXT NOT NULL DEFAULT 'unspecified' CHECK(licensing_model IN ('exclusive','non_exclusive','field_limited','research_only','assignment','unspecified')),
    availability_status TEXT NOT NULL DEFAULT 'unverified' CHECK(availability_status IN ('unverified','reported_available','institution_confirmed_available','under_discussion','unavailable','withdrawn')),
    source_url TEXT,
    evidence_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_tto_listings_org_status ON oriom7_technology_transfer_listings(org_id,availability_status,updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_tto_listings_keywords ON oriom7_technology_transfer_listings USING GIN(technology_keywords);
