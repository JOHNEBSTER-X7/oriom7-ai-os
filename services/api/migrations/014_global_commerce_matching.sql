-- GCAOS V1.3: demand requirements, explainable matches, RFQ drafts and quote register.
CREATE TABLE IF NOT EXISTS commerce_demand_requirements (
 requirement_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 venture TEXT NOT NULL CHECK(length(venture) BETWEEN 2 AND 120),
 name TEXT NOT NULL CHECK(length(name) BETWEEN 3 AND 240),
 direction TEXT NOT NULL CHECK(direction IN ('find_supplier','find_buyer')),
 sector TEXT NOT NULL CHECK(length(sector) BETWEEN 2 AND 120),
 product_or_service TEXT NOT NULL CHECK(length(product_or_service) BETWEEN 3 AND 500),
 target_roles JSONB NOT NULL DEFAULT '[]'::jsonb,
 preferred_countries JSONB NOT NULL DEFAULT '[]'::jsonb,
 specifications JSONB NOT NULL DEFAULT '{}'::jsonb,
 quantity TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused','closed')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK(jsonb_typeof(target_roles)='array'),CHECK(jsonb_typeof(preferred_countries)='array'),CHECK(jsonb_typeof(specifications)='object')
);
CREATE INDEX IF NOT EXISTS commerce_requirement_owner_idx ON commerce_demand_requirements(owner_subject,created_at DESC);

CREATE TABLE IF NOT EXISTS commerce_requirement_matches (
 match_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 requirement_id UUID NOT NULL REFERENCES commerce_demand_requirements(requirement_id) ON DELETE CASCADE,
 prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
 fit_score NUMERIC(5,1) NOT NULL CHECK(fit_score BETWEEN 0 AND 100),
 eligible BOOLEAN NOT NULL, assessment JSONB NOT NULL CHECK(jsonb_typeof(assessment)='object'),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(owner_subject,requirement_id,prospect_id)
);
CREATE INDEX IF NOT EXISTS commerce_match_requirement_idx ON commerce_requirement_matches(owner_subject,requirement_id,fit_score DESC);

CREATE TABLE IF NOT EXISTS commerce_rfq_drafts (
 rfq_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 match_id UUID NOT NULL REFERENCES commerce_requirement_matches(match_id) ON DELETE CASCADE,
 prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
 scope TEXT NOT NULL CHECK(length(scope) BETWEEN 10 AND 4000),
 quantity TEXT NOT NULL DEFAULT '', required_delivery_country TEXT NOT NULL DEFAULT '',
 requested_incoterm TEXT NOT NULL DEFAULT '', requested_delivery_window TEXT NOT NULL DEFAULT '',
 questions JSONB NOT NULL DEFAULT '[]'::jsonb,
 state TEXT NOT NULL DEFAULT 'pending_review' CHECK(state IN ('pending_review','approved_for_manual_dispatch','rejected')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), CHECK(jsonb_typeof(questions)='array')
);
CREATE INDEX IF NOT EXISTS commerce_rfq_owner_idx ON commerce_rfq_drafts(owner_subject,created_at DESC);

CREATE TABLE IF NOT EXISTS commerce_supplier_quotes (
 quote_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 match_id UUID NOT NULL REFERENCES commerce_requirement_matches(match_id) ON DELETE CASCADE,
 prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
 supplier_reference TEXT NOT NULL DEFAULT '', currency CHAR(3) NOT NULL,
 unit_price NUMERIC(18,4) NOT NULL CHECK(unit_price>0), quantity TEXT NOT NULL DEFAULT '',
 minimum_order_quantity TEXT NOT NULL DEFAULT '', lead_time TEXT NOT NULL,
 incoterm TEXT NOT NULL DEFAULT '', delivery_country TEXT NOT NULL DEFAULT '',
 valid_until TIMESTAMPTZ, source_url TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS commerce_quote_match_idx ON commerce_supplier_quotes(owner_subject,match_id,created_at DESC);
