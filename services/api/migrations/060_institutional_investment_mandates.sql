-- Evidence-labelled mandate snapshots for institutional venture entities.
CREATE TABLE IF NOT EXISTS oriom7_institutional_investment_mandates (
    mandate_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    entity_id UUID NOT NULL REFERENCES oriom7_institutional_venture_entities(entity_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    mandate_name TEXT NOT NULL CHECK (char_length(mandate_name) BETWEEN 2 AND 240),
    investment_instruments TEXT[] NOT NULL DEFAULT '{}',
    investment_stages TEXT[] NOT NULL DEFAULT '{}',
    sector_restrictions TEXT[] NOT NULL DEFAULT '{}',
    geography_restrictions TEXT[] NOT NULL DEFAULT '{}',
    ticket_min NUMERIC(20,2) CHECK (ticket_min IS NULL OR ticket_min >= 0),
    ticket_max NUMERIC(20,2) CHECK (ticket_max IS NULL OR ticket_max >= 0),
    ticket_currency TEXT CHECK (ticket_currency IS NULL OR ticket_currency ~ '^[A-Z]{3}$'),
    eligibility_summary TEXT,
    application_url TEXT,
    application_status TEXT NOT NULL DEFAULT 'not_stated'
        CHECK (application_status IN ('open','rolling','closed','invitation_only','not_stated')),
    application_deadline DATE,
    funding_window_summary TEXT,
    decision_process_summary TEXT,
    publicly_disclosed_portfolio JSONB NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(publicly_disclosed_portfolio) = 'array'),
    source_url TEXT,
    source_checked_at TIMESTAMPTZ,
    evidence_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (evidence_status IN ('unverified','source_recorded','independently_reviewed','institution_confirmed')),
    evidence_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (ticket_min IS NULL OR ticket_max IS NULL OR ticket_max >= ticket_min)
);
CREATE INDEX IF NOT EXISTS idx_institutional_mandates_org_entity
    ON oriom7_institutional_investment_mandates(org_id,entity_id,created_at DESC);
CREATE INDEX IF NOT EXISTS idx_institutional_mandates_org_status_deadline
    ON oriom7_institutional_investment_mandates(org_id,application_status,application_deadline);
