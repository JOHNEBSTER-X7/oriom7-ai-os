-- Metadata-only discovery records for public Hugging Face datasets.
CREATE TABLE IF NOT EXISTS prompt_source_datasets (
 dataset_id TEXT PRIMARY KEY,
 revision TEXT,
 author TEXT,
 description TEXT NOT NULL DEFAULT '',
 license_id TEXT,
 license_evidence_url TEXT,
 tags JSONB NOT NULL DEFAULT '[]'::jsonb,
 card_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 source_url TEXT NOT NULL,
 provenance JSONB NOT NULL DEFAULT '{}'::jsonb,
 review_status TEXT NOT NULL DEFAULT 'pending'
   CHECK (review_status IN ('pending','approved','rejected','quarantined')),
 discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS prompt_source_datasets_license_idx ON prompt_source_datasets(license_id);
CREATE INDEX IF NOT EXISTS prompt_source_datasets_review_idx ON prompt_source_datasets(review_status, updated_at DESC);
CREATE INDEX IF NOT EXISTS prompt_source_datasets_tags_gin_idx ON prompt_source_datasets USING GIN(tags);
