-- GCAOS V1.1: persist discovery candidates separately from verified prospects.
CREATE TABLE IF NOT EXISTS commerce_discovery_candidates (
    candidate_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_subject TEXT NOT NULL,
    country_code CHAR(2) NOT NULL REFERENCES commerce_country_desks(country_code),
    sector TEXT NOT NULL CHECK (length(sector) BETWEEN 2 AND 120),
    target_role TEXT NOT NULL CHECK (target_role IN (
        'manufacturer','oem_odm','authorised_distributor','reseller','supplier',
        'freight_forwarder','carrier','customs_broker','warehouse_operator',
        'systems_integrator','buyer','other'
    )),
    search_query TEXT NOT NULL,
    title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 500),
    result_url TEXT NOT NULL,
    snippet TEXT NOT NULL DEFAULT '',
    provider TEXT NOT NULL,
    retrieved_at TIMESTAMPTZ NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'unreviewed'
        CHECK (review_status IN ('unreviewed','accepted_as_prospect','dismissed','duplicate')),
    prospect_id UUID REFERENCES commerce_prospects(prospect_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(owner_subject, result_url)
);
CREATE INDEX IF NOT EXISTS commerce_candidates_owner_created_idx
    ON commerce_discovery_candidates(owner_subject, created_at DESC);
CREATE INDEX IF NOT EXISTS commerce_candidates_review_idx
    ON commerce_discovery_candidates(owner_subject, review_status, country_code);
