-- GCAOS V1: country desk registry, organisation prospects and reviewed outreach drafts.
-- No outbound dispatch or financial transaction tables are enabled in this migration.

CREATE TABLE IF NOT EXISTS commerce_country_desks (
    country_code CHAR(2) PRIMARY KEY,
    country_name TEXT NOT NULL,
    region TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('planned','research_only','partner_validation','operational','suspended')),
    focus_sectors JSONB NOT NULL DEFAULT '[]'::jsonb,
    languages JSONB NOT NULL DEFAULT '[]'::jsonb,
    logistics_modes JSONB NOT NULL DEFAULT '[]'::jsonb,
    last_reviewed_at TIMESTAMPTZ,
    CHECK (jsonb_typeof(focus_sectors) = 'array'),
    CHECK (jsonb_typeof(languages) = 'array'),
    CHECK (jsonb_typeof(logistics_modes) = 'array')
);

INSERT INTO commerce_country_desks
(country_code,country_name,region,status,focus_sectors,languages,logistics_modes)
VALUES
('GB','United Kingdom','Europe','research_only',
 '["GPU servers","semiconductors","enterprise hardware","data-centre infrastructure","freight and warehousing"]',
 '["English"]','["ocean","air","rail","road","warehouse"]'),
('CN','China','East Asia','research_only',
 '["OEM electronics","servers","semiconductors","components","batteries","industrial equipment"]',
 '["Simplified Chinese","English"]','["ocean","air","rail","road","warehouse"]'),
('US','United States','North America','research_only',
 '["GPU systems","AI infrastructure","semiconductors","enterprise hardware","industrial suppliers"]',
 '["English","Spanish where relevant"]','["ocean","air","rail","road","warehouse"]'),
('SG','Singapore','Southeast Asia','research_only',
 '["regional distribution","semiconductors","freight","data-centre equipment","trading"]',
 '["English","Mandarin","Malay","Tamil as relevant"]','["ocean","air","road","warehouse"]'),
('AE','United Arab Emirates','Middle East','research_only',
 '["re-export","distribution","data-centre equipment","freight","warehousing"]',
 '["Arabic","English"]','["ocean","air","road","warehouse"]')
ON CONFLICT (country_code) DO NOTHING;

CREATE TABLE IF NOT EXISTS commerce_prospects (
    prospect_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_subject TEXT NOT NULL,
    legal_name TEXT NOT NULL CHECK (length(legal_name) BETWEEN 2 AND 240),
    country_code CHAR(2) NOT NULL REFERENCES commerce_country_desks(country_code),
    website TEXT,
    organisation_role TEXT NOT NULL CHECK (organisation_role IN (
        'manufacturer','oem_odm','authorised_distributor','reseller','supplier',
        'miner','processor','refiner','freight_forwarder','carrier','customs_broker',
        'warehouse_operator','systems_integrator','buyer','other'
    )),
    sectors JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_url TEXT NOT NULL,
    source_basis TEXT NOT NULL CHECK (length(source_basis) BETWEEN 10 AND 1200),
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK (
        verification_status IN ('unverified','in_review','verified','rejected')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (jsonb_typeof(sectors) = 'array')
);
CREATE INDEX IF NOT EXISTS commerce_prospects_owner_created_idx
    ON commerce_prospects(owner_subject, created_at DESC);
CREATE INDEX IF NOT EXISTS commerce_prospects_country_idx
    ON commerce_prospects(country_code, organisation_role);

CREATE TABLE IF NOT EXISTS commerce_outreach_drafts (
    draft_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_subject TEXT NOT NULL,
    prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
    channel TEXT NOT NULL CHECK (channel IN ('email','linkedin','phone_script','other')),
    purpose TEXT NOT NULL CHECK (length(purpose) BETWEEN 5 AND 500),
    subject TEXT NOT NULL DEFAULT '' CHECK (length(subject) <= 250),
    body TEXT NOT NULL CHECK (length(body) BETWEEN 10 AND 12000),
    state TEXT NOT NULL DEFAULT 'pending_review' CHECK (
        state IN ('pending_review','approved_for_manual_dispatch','rejected')
    ),
    reviewer_subject TEXT,
    reviewer_rationale TEXT,
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS commerce_outreach_owner_created_idx
    ON commerce_outreach_drafts(owner_subject, created_at DESC);
