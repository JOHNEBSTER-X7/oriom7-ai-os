-- GCAOS V1.7: enterprise procurement, public tender intelligence and bid pipeline.
CREATE TABLE IF NOT EXISTS commerce_procurement_opportunities (
 procurement_opportunity_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_subject TEXT NOT NULL,
 buyer_prospect_id UUID REFERENCES commerce_prospects(prospect_id) ON DELETE SET NULL,
 buyer_name TEXT NOT NULL CHECK(length(buyer_name) BETWEEN 2 AND 240),
 country_code CHAR(2) NOT NULL REFERENCES commerce_country_desks(country_code),
 title TEXT NOT NULL CHECK(length(title) BETWEEN 5 AND 300),
 description TEXT NOT NULL DEFAULT '',
 category TEXT NOT NULL CHECK(length(category) BETWEEN 2 AND 160),
 procurement_reference TEXT NOT NULL DEFAULT '',
 procurement_method TEXT NOT NULL DEFAULT '',
 estimated_value NUMERIC(18,2) CHECK(estimated_value IS NULL OR estimated_value >= 0),
 currency CHAR(3),
 published_at TIMESTAMPTZ,
 submission_deadline TIMESTAMPTZ,
 source_url TEXT NOT NULL,
 source_published_at TIMESTAMPTZ,
 source_checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 source_notes TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','closed','awarded','cancelled','unknown')),
 review_status TEXT NOT NULL DEFAULT 'pending_review' CHECK(review_status IN ('pending_review','accepted','dismissed')),
 review_rationale TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK((estimated_value IS NULL AND currency IS NULL) OR (estimated_value IS NOT NULL AND currency IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS commerce_procurement_opportunity_owner_idx
 ON commerce_procurement_opportunities(owner_subject,review_status,status,submission_deadline);
CREATE INDEX IF NOT EXISTS commerce_procurement_opportunity_buyer_idx
 ON commerce_procurement_opportunities(owner_subject,buyer_prospect_id);

CREATE TABLE IF NOT EXISTS commerce_recurring_procurement_plans (
 procurement_plan_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_subject TEXT NOT NULL,
 buyer_prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 3 AND 240),
 category TEXT NOT NULL CHECK(length(category) BETWEEN 2 AND 160),
 specification_summary TEXT NOT NULL DEFAULT '',
 cadence TEXT NOT NULL CHECK(cadence IN ('weekly','monthly','quarterly','twice_yearly','annually','ad_hoc','unknown')),
 expected_next_date DATE,
 estimated_value NUMERIC(18,2) CHECK(estimated_value IS NULL OR estimated_value >= 0),
 currency CHAR(3),
 source_url TEXT NOT NULL DEFAULT '',
 source_notes TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused','closed','unconfirmed')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK((estimated_value IS NULL AND currency IS NULL) OR (estimated_value IS NOT NULL AND currency IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS commerce_recurring_procurement_owner_idx
 ON commerce_recurring_procurement_plans(owner_subject,status,expected_next_date);

CREATE TABLE IF NOT EXISTS commerce_procurement_responses (
 response_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_subject TEXT NOT NULL,
 procurement_opportunity_id UUID NOT NULL REFERENCES commerce_procurement_opportunities(procurement_opportunity_id) ON DELETE CASCADE,
 supplier_prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
 response_status TEXT NOT NULL DEFAULT 'research_candidate' CHECK(response_status IN ('research_candidate','invited_manually','bid_preparation','submitted_manually','withdrawn','disqualified')),
 quoted_value NUMERIC(18,2) CHECK(quoted_value IS NULL OR quoted_value >= 0),
 currency CHAR(3),
 delivery_days INTEGER CHECK(delivery_days IS NULL OR delivery_days BETWEEN 1 AND 3650),
 compliance_summary TEXT NOT NULL DEFAULT '',
 capability_summary TEXT NOT NULL DEFAULT '',
 source_url TEXT NOT NULL DEFAULT '',
 notes TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK((quoted_value IS NULL AND currency IS NULL) OR (quoted_value IS NOT NULL AND currency IS NOT NULL)),
 UNIQUE(owner_subject,procurement_opportunity_id,supplier_prospect_id)
);
CREATE INDEX IF NOT EXISTS commerce_procurement_response_idx
 ON commerce_procurement_responses(owner_subject,procurement_opportunity_id,response_status);

CREATE TABLE IF NOT EXISTS commerce_contract_opportunities (
 contract_opportunity_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_subject TEXT NOT NULL,
 procurement_opportunity_id UUID NOT NULL REFERENCES commerce_procurement_opportunities(procurement_opportunity_id) ON DELETE CASCADE,
 response_id UUID REFERENCES commerce_procurement_responses(response_id) ON DELETE SET NULL,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 3 AND 240),
 stage TEXT NOT NULL DEFAULT 'lead' CHECK(stage IN ('lead','qualification','bid_preparation','submitted_manually','shortlisted','awarded','not_awarded','withdrawn','closed')),
 estimated_value NUMERIC(18,2) CHECK(estimated_value IS NULL OR estimated_value >= 0),
 currency CHAR(3),
 expected_decision_date DATE,
 rationale TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK((estimated_value IS NULL AND currency IS NULL) OR (estimated_value IS NOT NULL AND currency IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS commerce_contract_opportunity_owner_idx
 ON commerce_contract_opportunities(owner_subject,stage,expected_decision_date);
