-- Tenant-scoped researcher identity review candidates and immutable review history.
CREATE TABLE IF NOT EXISTS oriom7_researcher_identity_reviews (
 review_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 openalex_author_id TEXT,
 orcid TEXT,
 display_name TEXT NOT NULL CHECK(char_length(display_name) BETWEEN 2 AND 240),
 candidate_classification TEXT NOT NULL DEFAULT 'unreviewed' CHECK(candidate_classification IN ('unreviewed','provider_identifier_link_match','publication_identifier_overlap_only','manual_candidate')),
 review_status TEXT NOT NULL DEFAULT 'pending' CHECK(review_status IN ('pending','needs_more_evidence','confirmed','rejected')),
 evidence JSONB NOT NULL DEFAULT '{}'::jsonb,
 evidence_urls TEXT[] NOT NULL DEFAULT '{}',
 reviewer_subject TEXT,
 reviewer_notes TEXT,
 reviewed_at TIMESTAMPTZ,
 created_by TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 CHECK(openalex_author_id IS NOT NULL OR orcid IS NOT NULL),
 CHECK(orcid IS NULL OR orcid ~ '^[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]$')
);
CREATE INDEX IF NOT EXISTS idx_researcher_identity_reviews_org_status
 ON oriom7_researcher_identity_reviews(org_id,review_status,updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_researcher_identity_reviews_openalex
 ON oriom7_researcher_identity_reviews(org_id,openalex_author_id) WHERE openalex_author_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_researcher_identity_reviews_orcid
 ON oriom7_researcher_identity_reviews(org_id,orcid) WHERE orcid IS NOT NULL;

CREATE TABLE IF NOT EXISTS oriom7_researcher_identity_review_events (
 event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 review_id UUID NOT NULL REFERENCES oriom7_researcher_identity_reviews(review_id) ON DELETE CASCADE,
 actor_subject TEXT NOT NULL,
 from_status TEXT,
 to_status TEXT NOT NULL CHECK(to_status IN ('pending','needs_more_evidence','confirmed','rejected')),
 notes TEXT,
 evidence_delta JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_researcher_identity_review_events_timeline
 ON oriom7_researcher_identity_review_events(org_id,review_id,created_at DESC);
