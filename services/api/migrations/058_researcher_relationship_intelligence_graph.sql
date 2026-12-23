-- Evidence-linked researcher relationships; separate from patent graph's fixed node taxonomy.
CREATE TABLE IF NOT EXISTS oriom7_researcher_relationship_edges (
 edge_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 researcher_review_id UUID NOT NULL REFERENCES oriom7_researcher_identity_reviews(review_id) ON DELETE CASCADE,
 subject_type TEXT NOT NULL DEFAULT 'researcher' CHECK(subject_type='researcher'),
 subject_identifier TEXT NOT NULL CHECK(char_length(subject_identifier) BETWEEN 1 AND 240),
 subject_label TEXT,
 relationship_type TEXT NOT NULL CHECK(relationship_type IN (
  'affiliated_with','employed_by','educated_at','authored','invented','filed_patent_with',
  'transferred_to_tto','founded','works_with','funded_by','commercialised_by'
 )),
 object_type TEXT NOT NULL CHECK(object_type IN (
  'institution','department','laboratory','technology_transfer_office','patent','publication',
  'company','funding_programme','research_project','technology'
 )),
 object_identifier TEXT NOT NULL CHECK(char_length(object_identifier) BETWEEN 1 AND 240),
 object_label TEXT,
 source_provider TEXT NOT NULL DEFAULT 'user_supplied' CHECK(source_provider IN (
  'user_supplied','openalex','orcid','uspto_odp','epo_ops','ror','crossref','institution','other'
 )),
 source_url TEXT,
 evidence_status TEXT NOT NULL DEFAULT 'review_candidate' CHECK(evidence_status IN (
  'review_candidate','tenant_reviewed','institution_confirmed','rights_holder_confirmed','rejected'
 )),
 evidence JSONB NOT NULL DEFAULT '{}'::jsonb,
 created_by TEXT NOT NULL,
 reviewed_by TEXT,
 reviewed_at TIMESTAMPTZ,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(org_id,researcher_review_id,subject_identifier,relationship_type,object_type,object_identifier)
);
CREATE INDEX IF NOT EXISTS idx_researcher_relationship_edges_subject
 ON oriom7_researcher_relationship_edges(org_id,subject_identifier);
CREATE INDEX IF NOT EXISTS idx_researcher_relationship_edges_object
 ON oriom7_researcher_relationship_edges(org_id,object_type,object_identifier);
CREATE INDEX IF NOT EXISTS idx_researcher_relationship_edges_status
 ON oriom7_researcher_relationship_edges(org_id,evidence_status,created_at DESC);
