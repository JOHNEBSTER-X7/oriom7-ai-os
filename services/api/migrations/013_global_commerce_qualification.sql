-- GCAOS V1.2: source-linked evidence and explainable qualification snapshots.
CREATE TABLE IF NOT EXISTS commerce_prospect_evidence (
 evidence_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
 evidence_type TEXT NOT NULL CHECK (evidence_type IN ('company_registry','regulatory_record','manufacturer_capability','factory_or_facility','product_catalogue','oem_odm_service','authorisation','resale_activity','fleet_or_asset_operation','freight_arrangement','buyer_procurement','data_centre_capacity','gpu_or_ai_deployment','capital_project','procurement_tender','hiring_signal','certification','other')),
 source_grade TEXT NOT NULL CHECK (source_grade IN ('regulator_or_registry','first_party','reputable_third_party','unassessed')),
 polarity TEXT NOT NULL CHECK (polarity IN ('supports','contradicts','neutral')),
 source_url TEXT NOT NULL, observed_at TIMESTAMPTZ NOT NULL,
 finding TEXT NOT NULL CHECK (length(finding) BETWEEN 15 AND 3000), reviewer_note TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(owner_subject,prospect_id,source_url,evidence_type,observed_at)
);
CREATE INDEX IF NOT EXISTS commerce_evidence_prospect_idx ON commerce_prospect_evidence(owner_subject,prospect_id,observed_at DESC);
CREATE TABLE IF NOT EXISTS commerce_qualification_assessments (
 assessment_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), owner_subject TEXT NOT NULL,
 prospect_id UUID NOT NULL REFERENCES commerce_prospects(prospect_id) ON DELETE CASCADE,
 assessment JSONB NOT NULL CHECK (jsonb_typeof(assessment)='object'),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS commerce_assessment_prospect_idx ON commerce_qualification_assessments(owner_subject,prospect_id,created_at DESC);
