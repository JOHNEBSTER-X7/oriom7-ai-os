-- ORIOM7 Global AI Intelligence Registry.
-- Apply after 016_lab_financial_management.sql.
-- Public catalogue metadata only; source terms and licences must be reviewed before reuse.

CREATE TABLE IF NOT EXISTS global_ai_registry_entities (
  entity_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9][a-z0-9-]{1,119}$'),
  entity_type TEXT NOT NULL CHECK (entity_type IN
    ('model','agent','framework','provider','research_organisation','platform','infrastructure','dataset','benchmark')),
  name TEXT NOT NULL CHECK (char_length(name) BETWEEN 2 AND 200),
  developer TEXT,
  region TEXT NOT NULL CHECK (region IN ('China','United States','Europe','South Korea','Japan','International','Other')),
  country TEXT,
  description TEXT NOT NULL CHECK (char_length(description) BETWEEN 10 AND 3000),
  official_url TEXT,
  github_url TEXT,
  api_docs_url TEXT,
  research_url TEXT,
  partnership_url TEXT,
  categories TEXT[] NOT NULL DEFAULT '{}',
  modalities TEXT[] NOT NULL DEFAULT '{}',
  weights_access TEXT NOT NULL DEFAULT 'unknown' CHECK (weights_access IN ('open_weights','open_source','api_only','closed','mixed','unknown')),
  licence_name TEXT,
  licence_url TEXT,
  commercial_use_status TEXT NOT NULL DEFAULT 'unknown' CHECK (commercial_use_status IN
    ('verified_allowed','restricted','prohibited','unknown','review_required')),
  availability TEXT NOT NULL DEFAULT 'unknown' CHECK (availability IN ('available','preview','research','discontinued','unknown')),
  evidence_status TEXT NOT NULL DEFAULT 'single_source' CHECK (evidence_status IN
    ('unverified','single_source','corroborated','primary_source_verified','disputed')),
  source_records JSONB NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(source_records) = 'array'),
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(metadata) = 'object'),
  record_status TEXT NOT NULL DEFAULT 'published' CHECK (record_status IN ('candidate','published','archived')),
  last_verified_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (official_url IS NULL OR official_url ~ '^https://'),
  CHECK (github_url IS NULL OR github_url ~ '^https://github.com/'),
  CHECK (api_docs_url IS NULL OR api_docs_url ~ '^https://'),
  CHECK (research_url IS NULL OR research_url ~ '^https://'),
  CHECK (partnership_url IS NULL OR partnership_url ~ '^https://')
);

CREATE INDEX IF NOT EXISTS global_ai_registry_type_region_idx
  ON global_ai_registry_entities(entity_type, region, name);
CREATE INDEX IF NOT EXISTS global_ai_registry_categories_gin
  ON global_ai_registry_entities USING GIN(categories);
CREATE INDEX IF NOT EXISTS global_ai_registry_modalities_gin
  ON global_ai_registry_entities USING GIN(modalities);
CREATE INDEX IF NOT EXISTS global_ai_registry_source_records_gin
  ON global_ai_registry_entities USING GIN(source_records);
CREATE INDEX IF NOT EXISTS global_ai_registry_published_idx
  ON global_ai_registry_entities(updated_at DESC) WHERE record_status='published';

CREATE OR REPLACE FUNCTION set_global_ai_registry_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS global_ai_registry_updated_at ON global_ai_registry_entities;
CREATE TRIGGER global_ai_registry_updated_at
  BEFORE UPDATE ON global_ai_registry_entities
  FOR EACH ROW EXECUTE FUNCTION set_global_ai_registry_updated_at();

COMMENT ON TABLE global_ai_registry_entities IS
  'ORIOM7 public AI models, agents, frameworks, providers and infrastructure directory. Metadata only; validate source rights and licences before commercial use.';
