-- ORIOM7 Milestone 9: global country/language repositories and accessible knowledge layer.
-- Catalogs are coverage targets; a configured country/language is not proof of populated data.
CREATE TABLE IF NOT EXISTS oriom7_country_repository_catalog (
 country_code CHAR(2) PRIMARY KEY CHECK(country_code ~ '^[A-Z]{2}$'),
 country_name TEXT NOT NULL CHECK(length(country_name) BETWEEN 2 AND 160),
 region TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'planned' CHECK(status IN ('planned','sources_identified','ingestion_ready','populating','reviewed','operational','paused')),
 primary_languages JSONB NOT NULL DEFAULT '[]'::jsonb CHECK(jsonb_typeof(primary_languages)='array'),
 source_count INTEGER NOT NULL DEFAULT 0 CHECK(source_count>=0),
 reviewed_source_count INTEGER NOT NULL DEFAULT 0 CHECK(reviewed_source_count>=0 AND reviewed_source_count<=source_count),
 coverage_notes TEXT NOT NULL DEFAULT '',
 last_reviewed_at TIMESTAMPTZ,
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS oriom7_language_catalog (
 language_tag TEXT PRIMARY KEY CHECK(length(language_tag) BETWEEN 2 AND 35),
 language_name TEXT NOT NULL CHECK(length(language_name) BETWEEN 2 AND 120),
 native_name TEXT NOT NULL DEFAULT '',
 script TEXT NOT NULL DEFAULT '',
 text_direction TEXT NOT NULL DEFAULT 'ltr' CHECK(text_direction IN ('ltr','rtl')),
 status TEXT NOT NULL DEFAULT 'planned' CHECK(status IN ('planned','evaluation','text_supported','speech_input_supported','speech_output_supported','operational','paused')),
 speech_input_available BOOLEAN NOT NULL DEFAULT FALSE,
 speech_output_available BOOLEAN NOT NULL DEFAULT FALSE,
 evaluation_notes TEXT NOT NULL DEFAULT '',
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS oriom7_knowledge_repository_catalog (
 repository_key TEXT PRIMARY KEY CHECK(repository_key ~ '^[a-z][a-z0-9_]{1,63}$'),
 display_name TEXT NOT NULL CHECK(length(display_name) BETWEEN 2 AND 160),
 domain TEXT NOT NULL CHECK(length(domain) BETWEEN 2 AND 80),
 description TEXT NOT NULL DEFAULT '',
 country_code CHAR(2) REFERENCES oriom7_country_repository_catalog(country_code),
 language_tag TEXT REFERENCES oriom7_language_catalog(language_tag),
 status TEXT NOT NULL DEFAULT 'planned' CHECK(status IN ('planned','sources_identified','ingestion_ready','populating','reviewed','operational','paused')),
 rights_policy TEXT NOT NULL DEFAULT 'source_rights_required',
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS oriom7_repository_source_candidates (
 source_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 owner_subject TEXT NOT NULL,
 repository_key TEXT NOT NULL REFERENCES oriom7_knowledge_repository_catalog(repository_key),
 country_code CHAR(2) REFERENCES oriom7_country_repository_catalog(country_code),
 language_tag TEXT REFERENCES oriom7_language_catalog(language_tag),
 source_name TEXT NOT NULL CHECK(length(source_name) BETWEEN 2 AND 200),
 source_url TEXT NOT NULL,
 publisher TEXT NOT NULL DEFAULT '',
 source_type TEXT NOT NULL DEFAULT 'other' CHECK(source_type IN ('government_registry','official_portal','public_institution','licensed_dataset','publisher','community','partner','other')),
 rights_basis TEXT NOT NULL CHECK(length(rights_basis) BETWEEN 10 AND 1200),
 checked_at TIMESTAMPTZ,
 review_status TEXT NOT NULL DEFAULT 'pending_review' CHECK(review_status IN ('pending_review','accepted','rejected','needs_rights_review')),
 reviewer_note TEXT NOT NULL DEFAULT '',
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_repository_source_owner_idx
 ON oriom7_repository_source_candidates(owner_subject,repository_key,review_status,created_at DESC);
