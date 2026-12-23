-- Unified, tenant-scoped research-to-commercialisation case orchestration.
-- Existing discovery, IP, TTO, demand, opportunity and deal-room records remain source modules.
-- Links existing source records into one auditable lifecycle without asserting legal ownership or availability.
CREATE TABLE IF NOT EXISTS oriom7_commercialisation_cases (
 case_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 case_reference TEXT NOT NULL CHECK(char_length(case_reference) BETWEEN 3 AND 80),
 title TEXT NOT NULL CHECK(char_length(title) BETWEEN 3 AND 240),
 summary TEXT NOT NULL CHECK(char_length(summary) BETWEEN 10 AND 12000),
 case_type TEXT NOT NULL CHECK(case_type IN ('patent_licensing','know_how_licensing','software_licensing','research_collaboration','sponsored_research','spinout','joint_development','technology_acquisition','other')),
 lifecycle_stage TEXT NOT NULL DEFAULT 'discovery' CHECK(lifecycle_stage IN ('discovery','initial_screening','rights_review','institution_review','market_validation','partner_matching','term_development','diligence','approval','contracting','execution','post_agreement','completed','paused','declined','withdrawn')),
 evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','source_recorded','institution_confirmed','rights_holder_confirmed','independently_reviewed')),
 confidentiality_level TEXT NOT NULL DEFAULT 'restricted' CHECK(confidentiality_level IN ('internal','confidential','restricted')),
 jurisdiction_codes TEXT[] NOT NULL DEFAULT '{}',
 technology_keywords TEXT[] NOT NULL DEFAULT '{}',
 sector_tags TEXT[] NOT NULL DEFAULT '{}',
 source_opportunity_id UUID REFERENCES oriom7_technology_opportunities(opportunity_id) ON DELETE SET NULL,
 ip_asset_id UUID REFERENCES oriom7_ip_assets(ip_asset_id) ON DELETE SET NULL,
 tto_id UUID REFERENCES oriom7_technology_transfer_offices(tto_id) ON DELETE SET NULL,
 institution_profile_id UUID REFERENCES oriom7_institution_partnership_profiles(institution_profile_id) ON DELETE SET NULL,
 corporate_demand_id UUID REFERENCES oriom7_corporate_technology_demand_profiles(demand_profile_id) ON DELETE SET NULL,
 deal_room_id UUID REFERENCES oriom7_technology_deal_rooms(deal_room_id) ON DELETE SET NULL,
 technology_project_id UUID REFERENCES oriom7_technology_readiness_projects(project_id) ON DELETE SET NULL,
 target_market TEXT,
 target_application TEXT,
 target_exclusivity TEXT CHECK(target_exclusivity IS NULL OR target_exclusivity IN ('exclusive','non_exclusive','sole','undecided')),
 target_field_of_use TEXT,
 target_territories TEXT[] NOT NULL DEFAULT '{}',
 next_action TEXT,
 next_action_due_at TIMESTAMPTZ,
 owner_subject TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(org_id,case_reference)
);
CREATE INDEX IF NOT EXISTS idx_commercialisation_cases_org_stage ON oriom7_commercialisation_cases(org_id,lifecycle_stage,updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_commercialisation_cases_keywords ON oriom7_commercialisation_cases USING GIN(technology_keywords);
CREATE INDEX IF NOT EXISTS idx_commercialisation_cases_next_action ON oriom7_commercialisation_cases(org_id,next_action_due_at) WHERE next_action_due_at IS NOT NULL;

CREATE TABLE IF NOT EXISTS oriom7_commercialisation_case_participants (
 participant_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 case_id UUID NOT NULL REFERENCES oriom7_commercialisation_cases(case_id) ON DELETE CASCADE,
 participant_type TEXT NOT NULL CHECK(participant_type IN ('inventor','researcher','university','tto','rights_holder','licensee','corporate_buyer','investor','legal_adviser','regulator','other')),
 organisation_name TEXT,
 person_name TEXT,
 contact_reference TEXT,
 role_description TEXT,
 consent_status TEXT NOT NULL DEFAULT 'not_recorded' CHECK(consent_status IN ('not_recorded','invitation_pending','consent_recorded','declined','withdrawn')),
 authority_status TEXT NOT NULL DEFAULT 'unverified' CHECK(authority_status IN ('unverified','source_recorded','institution_confirmed','rights_holder_confirmed')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 CHECK(organisation_name IS NOT NULL OR person_name IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS idx_commercialisation_participants_case ON oriom7_commercialisation_case_participants(org_id,case_id);

CREATE TABLE IF NOT EXISTS oriom7_commercialisation_case_evidence (
 evidence_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 case_id UUID NOT NULL REFERENCES oriom7_commercialisation_cases(case_id) ON DELETE CASCADE,
 evidence_type TEXT NOT NULL CHECK(evidence_type IN ('publication','patent_record','assignment','chain_of_title','inventor_declaration','institution_authority','tto_mandate','prior_art','prototype','test_report','market_study','regulatory_assessment','freedom_to_operate','nda','research_agreement','licence','financial_model','other')),
 title TEXT NOT NULL CHECK(char_length(title) BETWEEN 3 AND 240),
 source_url TEXT,
 storage_reference TEXT,
 content_sha256 CHAR(64),
 evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','source_recorded','institution_confirmed','rights_holder_confirmed','independently_reviewed','rejected')),
 submitted_by TEXT NOT NULL,
 reviewed_by TEXT,
 reviewed_at TIMESTAMPTZ,
 review_notes TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 CHECK(content_sha256 IS NULL OR content_sha256 ~ '^[0-9a-fA-F]{64}$')
);
CREATE INDEX IF NOT EXISTS idx_commercialisation_evidence_case ON oriom7_commercialisation_case_evidence(org_id,case_id,evidence_status);

CREATE TABLE IF NOT EXISTS oriom7_commercialisation_case_events (
 event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 case_id UUID NOT NULL REFERENCES oriom7_commercialisation_cases(case_id) ON DELETE CASCADE,
 event_type TEXT NOT NULL CHECK(event_type IN ('case_created','stage_changed','evidence_added','evidence_reviewed','participant_added','consent_updated','rights_status_updated','terms_proposed','approval_requested','approval_recorded','action_assigned','note_added','case_paused','case_resumed','case_closed')),
 from_stage TEXT,
 to_stage TEXT,
 actor_subject TEXT NOT NULL,
 event_summary TEXT NOT NULL CHECK(char_length(event_summary) BETWEEN 3 AND 4000),
 metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_commercialisation_case_events_timeline ON oriom7_commercialisation_case_events(org_id,case_id,created_at DESC);
-- Application roles should receive INSERT/SELECT, not UPDATE/DELETE, on the event table.
