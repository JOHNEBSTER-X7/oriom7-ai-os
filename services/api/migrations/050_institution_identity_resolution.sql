-- Institution identity resolution candidates from public registries.
-- A candidate is not a verified legal identity until a human reviewer confirms it.
CREATE TABLE IF NOT EXISTS oriom7_institution_identity_candidates (
 candidate_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 entity_type TEXT NOT NULL CHECK(entity_type IN ('tto','institution_profile')),
 local_entity_id UUID NOT NULL,
 provider TEXT NOT NULL CHECK(provider IN ('ror')),
 external_id TEXT NOT NULL,
 candidate_name TEXT NOT NULL,
 candidate_country_code CHAR(2),
 candidate_status TEXT NOT NULL DEFAULT 'candidate' CHECK(candidate_status IN ('candidate','confirmed','rejected')),
 name_similarity NUMERIC(5,4) NOT NULL CHECK(name_similarity >= 0 AND name_similarity <= 1),
 evidence_url TEXT NOT NULL,
 source_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
 reviewed_by TEXT,
 reviewed_at TIMESTAMPTZ,
 review_notes TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(org_id,entity_type,local_entity_id,provider,external_id)
);
CREATE INDEX IF NOT EXISTS idx_institution_identity_candidates_entity
 ON oriom7_institution_identity_candidates(org_id,entity_type,local_entity_id,candidate_status,name_similarity DESC);

ALTER TABLE oriom7_technology_transfer_offices
 ADD COLUMN IF NOT EXISTS ror_id TEXT,
 ADD COLUMN IF NOT EXISTS identity_status TEXT NOT NULL DEFAULT 'unverified'
   CHECK(identity_status IN ('unverified','candidate','confirmed','rejected'));
ALTER TABLE oriom7_institution_partnership_profiles
 ADD COLUMN IF NOT EXISTS ror_id TEXT,
 ADD COLUMN IF NOT EXISTS identity_status TEXT NOT NULL DEFAULT 'unverified'
   CHECK(identity_status IN ('unverified','candidate','confirmed','rejected'));
CREATE UNIQUE INDEX IF NOT EXISTS idx_institution_identity_one_confirmed
 ON oriom7_institution_identity_candidates(org_id,entity_type,local_entity_id)
 WHERE candidate_status='confirmed';
