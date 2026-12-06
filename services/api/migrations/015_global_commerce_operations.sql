-- GCAOS V1.4: supplier onboarding, product catalogue, landed-cost and opportunity pipeline.
CREATE TABLE IF NOT EXISTS commerce_supplier_onboarding (
 onboarding_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
 checklist JSONB NOT NULL DEFAULT '{}'::jsonb,
 reviewer_notes TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'pending_review' CHECK(status IN ('pending_review','approved_for_commercial_review','rejected','request_more_information')),
 decision_rationale TEXT, reviewed_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK(jsonb_typeof(checklist)='object')
);
CREATE INDEX IF NOT EXISTS commerce_onboarding_prospect_idx ON commerce_supplier_onboarding(owner_subject,prospect_id,created_at DESC);

CREATE TABLE IF NOT EXISTS commerce_supplier_products (
 product_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
 sku TEXT NOT NULL, name TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
 specifications JSONB NOT NULL DEFAULT '{}'::jsonb, certifications JSONB NOT NULL DEFAULT '[]'::jsonb,
 moq TEXT NOT NULL DEFAULT '', availability TEXT NOT NULL DEFAULT '', source_url TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK(jsonb_typeof(specifications)='object'),CHECK(jsonb_typeof(certifications)='array')
);
CREATE INDEX IF NOT EXISTS commerce_products_prospect_idx ON commerce_supplier_products(owner_subject,prospect_id,created_at DESC);

CREATE TABLE IF NOT EXISTS commerce_opportunities (
 opportunity_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 3 AND 240),
 direction TEXT NOT NULL CHECK(direction IN ('sales','procurement','partnership','other')),
 venture TEXT NOT NULL CHECK(length(venture) BETWEEN 2 AND 120),
 prospect_id UUID REFERENCES commerce_prospects(prospect_id) ON DELETE SET NULL,
 requirement_id UUID REFERENCES commerce_demand_requirements(requirement_id) ON DELETE SET NULL,
 estimated_value NUMERIC(18,2) CHECK(estimated_value IS NULL OR estimated_value>0),
 currency CHAR(3) NOT NULL DEFAULT 'USD',
 stage TEXT NOT NULL DEFAULT 'identified' CHECK(stage IN ('identified','qualified','contact_prepared','contacted_manually','discovery','proposal_or_rfq','negotiation','won','lost','on_hold')),
 expected_close_date TIMESTAMPTZ, next_action TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS commerce_opportunity_owner_idx ON commerce_opportunities(owner_subject,stage,updated_at DESC);

CREATE TABLE IF NOT EXISTS commerce_opportunity_stage_events (
 event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 opportunity_id UUID NOT NULL REFERENCES commerce_opportunities(opportunity_id) ON DELETE CASCADE,
 from_stage TEXT NOT NULL, to_stage TEXT NOT NULL, rationale TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS commerce_opportunity_events_idx ON commerce_opportunity_stage_events(owner_subject,opportunity_id,created_at DESC);
