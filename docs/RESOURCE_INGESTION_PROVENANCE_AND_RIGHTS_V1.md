# ORIOM7 Resource Ingestion, Provenance and Rights v1

## Objective

Create a provider-independent ingestion framework for technology, academic, software, hardware, industry and standards resources.

## Connector lifecycle

1. Register provider and official documentation URL.
2. Record API type, authentication needs, rate limits and terms review.
3. Define allowed fields and content rights.
4. Implement connector adapter with bounded retries and timeouts.
5. Normalize provider records into canonical resource schemas.
6. Deduplicate by persistent identifiers and canonical URLs.
7. validate required fields and source provenance.
8. Queue records for classification and enrichment.
9. Run quality checks and human review where needed.
10. Record ingestion time, source version and connector version.

## Canonical resource envelope

Required common fields:
- resource_id (ORIOM7 stable identifier)
- resource_type
- title
- summary (where permitted)
- canonical_url
- provider_id
- provider_record_id
- source_published_at (nullable)
- retrieved_at
- updated_at (nullable)
- language (nullable)
- domain_ids[]
- tags[]
- access_status
- licence_or_rights_basis
- attribution
- content_hash (where content is lawfully retained)
- verification_status
- record_version

Provider-specific metadata must be retained in a namespaced extension field, not discarded.

## Rights and access states

Use explicit values: open_access; open_licence; metadata_only; licensed_access; subscription_access; restricted; unknown; withdrawn.

Full-text storage and indexing must be governed by the actual licence, contract and applicable law. Metadata access does not automatically permit full-text republication, bulk redistribution, model training or commercial reuse. Never bypass paywalls, authentication, access controls or rate limits. Respect provider terms, robots policies and takedown/correction requests.

## Provenance and quality

Every material claim should retain a source pointer. Track retrieval date, connector version, content version and confidence. Preserve retraction/correction notices. A source's presence in a registry is not an endorsement. Provide user-visible source links and distinguish primary sources from secondary commentary.

## Security

- Store provider secrets in a managed secret store, never in source code or public JSON.
- Use least-privilege API scopes and rotate credentials.
- Validate remote URLs and block SSRF/private-network targets.
- Apply MIME, size and parser limits to uploaded documents.
- Treat ingested text as untrusted data; defend against prompt injection.
- Sandbox document parsing and code analysis.
- Do not execute discovered repositories or downloaded binaries automatically.
- Log access and administrative changes without logging secrets or unnecessary personal data.

## Connector status

Each connector must be one of: proposed; terms_review; ready_for_implementation; implemented; tested; production_enabled; paused; retired. The current registry entries are catalogue records and must not be represented as active integrations until tested and approved.
