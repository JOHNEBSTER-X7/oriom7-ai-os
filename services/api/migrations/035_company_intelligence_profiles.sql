-- Tenant-scoped company intelligence profiles and evidence snapshots.
CREATE TABLE IF NOT EXISTS oriom7_company_profiles (
 profile_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 company_name TEXT NOT NULL,
 primary_domain TEXT,
 jurisdiction TEXT,
 profile_type TEXT NOT NULL DEFAULT 'company' CHECK(profile_type IN ('company','supplier','competitor','customer','investor','partner')),
 status TEXT NOT NULL DEFAULT 'completed' CHECK(status IN ('completed','failed')),
 overview TEXT NOT NULL,
 findings JSONB NOT NULL DEFAULT '[]'::jsonb,
 risk_register JSONB NOT NULL DEFAULT '[]'::jsonb,
 unknowns JSONB NOT NULL DEFAULT '[]'::jsonb,
 provider TEXT,
 model_id TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_company_profiles_org_idx ON oriom7_company_profiles(org_id,created_at DESC);
CREATE INDEX IF NOT EXISTS oriom7_company_profiles_name_idx ON oriom7_company_profiles(org_id,lower(company_name));
CREATE TABLE IF NOT EXISTS oriom7_company_profile_evidence (
 evidence_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 profile_id UUID NOT NULL REFERENCES oriom7_company_profiles(profile_id) ON DELETE CASCADE,
 source_kind TEXT NOT NULL CHECK(source_kind IN ('oriom7_index','external_search','enterprise_connector')),
 provider TEXT NOT NULL,
 source_id TEXT,
 title TEXT NOT NULL,
 canonical_url TEXT,
 excerpt TEXT NOT NULL,
 retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 content_hash TEXT,
 permission_snapshot JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS oriom7_company_profile_evidence_idx ON oriom7_company_profile_evidence(profile_id,retrieved_at);
