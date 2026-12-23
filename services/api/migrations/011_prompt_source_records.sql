-- ORIOM7 Prompt Intelligence source-imported prompt catalogue.
CREATE TABLE IF NOT EXISTS prompt_source_records (
 record_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 source_key TEXT NOT NULL,
 external_prompt_id TEXT NOT NULL,
 title TEXT NOT NULL CHECK (length(btrim(title)) BETWEEN 1 AND 200),
 description TEXT NOT NULL DEFAULT '',
 content TEXT NOT NULL CHECK (length(btrim(content)) > 0),
 content_hash CHAR(64) NOT NULL,
 author TEXT,
 category TEXT,
 tags JSONB NOT NULL DEFAULT '[]'::jsonb,
 prompt_type TEXT NOT NULL DEFAULT 'TEXT',
 source_url TEXT NOT NULL,
 source_api_url TEXT NOT NULL,
 licence_id TEXT NOT NULL,
 licence_evidence_url TEXT NOT NULL,
 provenance JSONB NOT NULL DEFAULT '{}'::jsonb,
 review_status TEXT NOT NULL DEFAULT 'pending' CHECK (review_status IN ('pending','approved','rejected','quarantined')),
 imported_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE (source_key, external_prompt_id)
);
CREATE INDEX IF NOT EXISTS prompt_source_records_category_idx ON prompt_source_records(category);
CREATE INDEX IF NOT EXISTS prompt_source_records_review_idx ON prompt_source_records(review_status, imported_at DESC);
CREATE INDEX IF NOT EXISTS prompt_source_records_tags_gin_idx ON prompt_source_records USING GIN(tags);

CREATE TABLE IF NOT EXISTS prompt_source_resources (
 resource_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 repository TEXT NOT NULL,
 path TEXT NOT NULL,
 git_blob_sha TEXT,
 declared_license TEXT NOT NULL,
 ingestion_mode TEXT NOT NULL CHECK (ingestion_mode IN ('content_candidate','metadata_only','resource_metadata_only')),
 source_url TEXT NOT NULL,
 metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(repository,path)
);
CREATE INDEX IF NOT EXISTS prompt_source_resources_repository_idx ON prompt_source_resources(repository);
