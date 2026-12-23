-- Immutable content snapshots for source prompt revisions.
CREATE TABLE IF NOT EXISTS prompt_source_versions (
 version_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 source_key TEXT NOT NULL,
 external_prompt_id TEXT NOT NULL,
 version_number INTEGER NOT NULL CHECK (version_number > 0),
 content_hash CHAR(64) NOT NULL,
 title TEXT NOT NULL,
 content TEXT NOT NULL,
 source_revision TEXT,
 recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(source_key,external_prompt_id,version_number),
 UNIQUE(source_key,external_prompt_id,content_hash)
);
CREATE INDEX IF NOT EXISTS prompt_source_versions_lookup_idx
 ON prompt_source_versions(source_key,external_prompt_id,version_number DESC);
