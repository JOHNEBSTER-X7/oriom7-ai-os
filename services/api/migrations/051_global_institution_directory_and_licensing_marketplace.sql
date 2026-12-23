-- Global public institution directory cache. Data is sourced from ROR and refreshed on demand.
CREATE TABLE IF NOT EXISTS oriom7_global_research_institutions (
 ror_id TEXT PRIMARY KEY,
 institution_name TEXT NOT NULL,
 aliases TEXT[] NOT NULL DEFAULT '{}',
 institution_types TEXT[] NOT NULL DEFAULT '{}',
 country_code CHAR(2),
 city TEXT,
 website_url TEXT,
 registry_url TEXT NOT NULL,
 source_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
 source_retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_global_research_institutions_country ON oriom7_global_research_institutions(country_code,lower(institution_name));
CREATE INDEX IF NOT EXISTS idx_global_research_institutions_name ON oriom7_global_research_institutions USING GIN(to_tsvector('simple',institution_name));

ALTER TABLE oriom7_technology_transfer_listings
 ADD COLUMN IF NOT EXISTS publication_status TEXT NOT NULL DEFAULT 'draft'
   CHECK(publication_status IN ('draft','published','withdrawn')),
 ADD COLUMN IF NOT EXISTS field_of_use TEXT,
 ADD COLUMN IF NOT EXISTS target_territories TEXT[] NOT NULL DEFAULT '{}',
 ADD COLUMN IF NOT EXISTS indicative_terms TEXT,
 ADD COLUMN IF NOT EXISTS institution_contact_url TEXT,
 ADD COLUMN IF NOT EXISTS verified_by_institution_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS idx_tto_listings_marketplace
 ON oriom7_technology_transfer_listings(org_id,publication_status,availability_status,updated_at DESC);
