-- Tenant-isolated enterprise knowledge documents and semantic vectors.
CREATE TABLE IF NOT EXISTS oriom7_enterprise_knowledge_documents (
 document_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 connection_id UUID NOT NULL REFERENCES oriom7_external_connections(connection_id) ON DELETE CASCADE,
 provider TEXT NOT NULL, resource_id TEXT NOT NULL, title TEXT NOT NULL,
 canonical_url TEXT, content_text TEXT NOT NULL, content_hash TEXT NOT NULL,
 permission_snapshot JSONB NOT NULL DEFAULT '{}'::jsonb,
 indexed_by TEXT NOT NULL, indexed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 search_vector TSVECTOR GENERATED ALWAYS AS (
  setweight(to_tsvector('simple',coalesce(title,'')),'A') ||
  setweight(to_tsvector('simple',coalesce(content_text,'')),'B')) STORED,
 UNIQUE(org_id,connection_id,resource_id)
);
CREATE INDEX IF NOT EXISTS oriom7_enterprise_knowledge_org_idx ON oriom7_enterprise_knowledge_documents(org_id,indexed_at DESC);
CREATE INDEX IF NOT EXISTS oriom7_enterprise_knowledge_search_idx ON oriom7_enterprise_knowledge_documents USING GIN(search_vector);
CREATE TABLE IF NOT EXISTS oriom7_enterprise_knowledge_embeddings (
 document_id UUID PRIMARY KEY REFERENCES oriom7_enterprise_knowledge_documents(document_id) ON DELETE CASCADE,
 embedding_model TEXT NOT NULL, embedding vector(1536) NOT NULL, content_hash TEXT NOT NULL,
 embedded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS oriom7_enterprise_knowledge_embedding_hnsw_idx ON oriom7_enterprise_knowledge_embeddings USING hnsw(embedding vector_cosine_ops);
CREATE TABLE IF NOT EXISTS oriom7_enterprise_knowledge_entities (
 entity_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 entity_type TEXT NOT NULL CHECK(entity_type ~ '^[a-z][a-z0-9_]{1,39}$'), canonical_name TEXT NOT NULL, normalised_name TEXT NOT NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), UNIQUE(org_id,entity_type,normalised_name)
);
CREATE TABLE IF NOT EXISTS oriom7_enterprise_knowledge_relations (
 relation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(), org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 subject_id UUID NOT NULL REFERENCES oriom7_enterprise_knowledge_entities(entity_id) ON DELETE CASCADE,
 predicate TEXT NOT NULL CHECK(predicate ~ '^[a-z][a-z0-9_]{1,79}$'),
 object_id UUID NOT NULL REFERENCES oriom7_enterprise_knowledge_entities(entity_id) ON DELETE CASCADE,
 document_id UUID NOT NULL REFERENCES oriom7_enterprise_knowledge_documents(document_id) ON DELETE CASCADE,
 evidence_excerpt TEXT NOT NULL CHECK(length(evidence_excerpt) BETWEEN 20 AND 2000),
 confidence DOUBLE PRECISION NOT NULL CHECK(confidence BETWEEN 0 AND 1),
 status TEXT NOT NULL DEFAULT 'pending_review' CHECK(status IN ('pending_review','accepted','rejected','superseded')),
 submitted_by TEXT NOT NULL, reviewed_by TEXT, reviewed_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK(subject_id<>object_id)
);
CREATE INDEX IF NOT EXISTS oriom7_enterprise_knowledge_rel_org_idx ON oriom7_enterprise_knowledge_relations(org_id,status,created_at DESC);