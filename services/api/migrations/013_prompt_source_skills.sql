-- Agent Skills catalogue metadata. Skill instruction bodies are deliberately not stored.
CREATE TABLE IF NOT EXISTS prompt_source_skills (
 skill_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 repository TEXT NOT NULL,
 path TEXT NOT NULL,
 revision TEXT NOT NULL,
 skill_name TEXT NOT NULL,
 description TEXT NOT NULL,
 blob_sha TEXT,
 source_url TEXT NOT NULL,
 review_status TEXT NOT NULL DEFAULT 'pending'
   CHECK (review_status IN ('pending','approved','rejected','quarantined')),
 discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE(repository,path)
);
CREATE INDEX IF NOT EXISTS prompt_source_skills_review_idx
 ON prompt_source_skills(review_status, updated_at DESC);
CREATE INDEX IF NOT EXISTS prompt_source_skills_name_idx
 ON prompt_source_skills(skill_name);
