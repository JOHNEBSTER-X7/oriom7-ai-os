-- Evidence-governed patent, organisation and technology relationship graph.
CREATE TABLE IF NOT EXISTS oriom7_patent_relationship_edges (
    edge_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
    created_by TEXT NOT NULL,
    subject_type TEXT NOT NULL CHECK(subject_type IN ('patent','company','institution','technology')),
    subject_identifier TEXT NOT NULL CHECK(char_length(subject_identifier) BETWEEN 1 AND 240),
    subject_label TEXT,
    relationship_type TEXT NOT NULL CHECK(relationship_type IN ('cites','cited_by','priority_of','continuation_of','assigned_to','owned_by_reported','developed_by','commercialised_by','related_technology','licensed_to')),
    object_type TEXT NOT NULL CHECK(object_type IN ('patent','company','institution','technology')),
    object_identifier TEXT NOT NULL CHECK(char_length(object_identifier) BETWEEN 1 AND 240),
    object_label TEXT,
    jurisdiction TEXT,
    source_provider TEXT NOT NULL DEFAULT 'user_supplied' CHECK(source_provider IN ('user_supplied','uspto_odp','epo_ops','wipo','institution','company_registry','other')),
    source_url TEXT,
    evidence_status TEXT NOT NULL DEFAULT 'unverified' CHECK(evidence_status IN ('unverified','source_recorded','independently_reviewed','rights_holder_confirmed')),
    observed_at TIMESTAMPTZ,
    notes TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(org_id,subject_type,subject_identifier,relationship_type,object_type,object_identifier)
);
CREATE INDEX IF NOT EXISTS idx_patent_edges_subject ON oriom7_patent_relationship_edges(org_id,subject_type,subject_identifier);
CREATE INDEX IF NOT EXISTS idx_patent_edges_object ON oriom7_patent_relationship_edges(org_id,object_type,object_identifier);
CREATE INDEX IF NOT EXISTS idx_patent_edges_evidence ON oriom7_patent_relationship_edges(org_id,evidence_status,created_at DESC);
