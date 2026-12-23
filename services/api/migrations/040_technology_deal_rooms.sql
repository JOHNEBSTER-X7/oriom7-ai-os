-- Tenant-scoped confidential technology deal rooms and evidence/term workflow.
CREATE TABLE IF NOT EXISTS oriom7_technology_deal_rooms (
    deal_room_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    opportunity_id UUID REFERENCES oriom7_technology_opportunities(opportunity_id) ON DELETE SET NULL,
    demand_id UUID REFERENCES oriom7_corporate_demand_profiles(demand_id) ON DELETE SET NULL,
    title TEXT NOT NULL CHECK(char_length(title) BETWEEN 3 AND 240),
    deal_type TEXT NOT NULL CHECK(deal_type IN ('licence','research_collaboration','acquisition','investment','joint_venture')),
    status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','nda_pending','diligence','term_negotiation','approval','completed','terminated')),
    confidentiality_level TEXT NOT NULL DEFAULT 'restricted' CHECK(confidentiality_level IN ('restricted','highly_restricted')),
    counterparty_name TEXT,
    currency CHAR(3),
    headline_value NUMERIC(20,2) CHECK(headline_value IS NULL OR headline_value>=0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK(opportunity_id IS NOT NULL OR demand_id IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS idx_technology_deal_rooms_org_status
    ON oriom7_technology_deal_rooms(org_id,status,updated_at DESC);
CREATE TABLE IF NOT EXISTS oriom7_technology_deal_evidence (
    evidence_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deal_room_id UUID NOT NULL REFERENCES oriom7_technology_deal_rooms(deal_room_id) ON DELETE CASCADE,
    added_by TEXT NOT NULL,
    evidence_type TEXT NOT NULL CHECK(evidence_type IN
      ('nda','patent_record','chain_of_title','assignment','licence','research_agreement','financial','technical','regulatory','other')),
    title TEXT NOT NULL CHECK(char_length(title) BETWEEN 2 AND 240),
    source_url TEXT,
    storage_reference TEXT,
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK(verification_status IN
      ('unverified','reviewed','independently_verified','rejected')),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_technology_deal_evidence_room
    ON oriom7_technology_deal_evidence(deal_room_id,created_at DESC);
CREATE TABLE IF NOT EXISTS oriom7_technology_deal_terms (
    term_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    deal_room_id UUID NOT NULL REFERENCES oriom7_technology_deal_rooms(deal_room_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    version INTEGER NOT NULL CHECK(version>0),
    term_type TEXT NOT NULL CHECK(term_type IN ('licence_fee','royalty','milestone','territory','exclusivity','field_of_use','duration','equity','other')),
    currency CHAR(3),
    amount NUMERIC(20,4) CHECK(amount IS NULL OR amount>=0),
    term_text TEXT NOT NULL CHECK(char_length(term_text) BETWEEN 2 AND 4000),
    status TEXT NOT NULL DEFAULT 'proposed' CHECK(status IN ('proposed','under_review','accepted_in_principle','rejected','superseded')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(deal_room_id,version,term_type)
);
CREATE INDEX IF NOT EXISTS idx_technology_deal_terms_room
    ON oriom7_technology_deal_terms(deal_room_id,version DESC);
