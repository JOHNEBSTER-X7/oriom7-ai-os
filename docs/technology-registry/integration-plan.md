# ORIOM7 integration plan

## Logical components
1. Taxonomy service — domains, disciplines, aliases and hierarchy.
2. Catalogue service — skills, languages, frameworks, tools and standards.
3. Source adapters — GitHub, arXiv, OpenAlex, Crossref and patent metadata providers.
4. Provenance service — source, licence assessment, retrieval and verification history.
5. Search service — keyword and faceted search first; semantic retrieval after evaluation.
6. Editorial workflow — review, approve, reject, merge duplicates and deprecate.
7. Public API — versioned read endpoints; protected write endpoints.

## Suggested API surface
- GET /api/v1/technology/domains
- GET /api/v1/technology/disciplines
- GET /api/v1/technology/skills
- GET /api/v1/technology/languages
- GET /api/v1/technology/tools
- GET /api/v1/technology/search?q=&domain=&type=
- GET /api/v1/technology/records/{id}

Do not implement routes until the existing ORIOM7 routing and authentication conventions are reviewed.

## Ingestion controls
- Provider-specific rate limits and user-agent identification.
- Retry transient failures with exponential backoff and jitter.
- Cache responses and use conditional requests where supported.
- Persist provider IDs to make ingestion idempotent.
- Quarantine malformed or low-confidence records for review.
- Log ingestion counts, errors, latency and last successful sync.
- Respect API terms, robots directives where applicable, copyright and database rights.

## Acceptance criteria
- Taxonomy IDs are unique and stable.
- All imported records have source provenance.
- Unverified records are visibly labelled.
- Duplicate ingestion does not create duplicate canonical records.
- Deprecated items remain searchable with clear status.
- Search filters return only matching domain/type/status records.
- Tests cover validation, access control, rate limiting and provider failures.
