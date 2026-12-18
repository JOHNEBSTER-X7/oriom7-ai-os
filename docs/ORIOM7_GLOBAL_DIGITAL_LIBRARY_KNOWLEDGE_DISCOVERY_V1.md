# ORIOM7 Global Digital Library & Knowledge Discovery V1

## Purpose

Extend the existing metadata-first universal catalogue and academic discovery adapters into a federated discovery layer for books, digitised collections, scholarly publications, open educational resources and cultural heritage. This milestone reuses the existing catalogue, provider registry, provenance model, hybrid retrieval, knowledge graph and research workspace. It does not create a parallel catalogue or duplicate existing academic connectors.

## Existing capabilities to reuse

- Universal catalogue API and PostgreSQL resource model (migration 019).
- Existing academic metadata discovery routes for arXiv, Crossref, OpenAlex, Semantic Scholar and PubMed.
- Shared provider rate-limit coordination introduced by migration 020.
- Canonical resource envelope, provider provenance and rights/access states.
- Existing human-reviewed metadata import route. Discovery results are not automatically persisted.

The registry entries added for this milestone are proposed provider records only. They are disabled and do not imply a live connector.

## Search collections

1. **ORIOM7 Books** — books, editions, authors, ISBNs, book covers and lawful reading links.
2. **ORIOM7 Research** — journal articles, preprints, theses, dissertations, datasets and citations.
3. **ORIOM7 Science** — scientific publications and open research outputs.
4. **ORIOM7 Heritage** — manuscripts, archives, newspapers, maps, photographs, art, museum objects and 3D cultural objects.
5. **ORIOM7 Learning** — open textbooks, courseware, educational resources and teaching materials.
6. **ORIOM7 Engineering** — standards and engineering publications discoverable through authorised metadata or licensed APIs.

## Provider onboarding register

### First implementation candidates

| Provider | Discovery value | Proposed access | Initial decision |
|---|---|---|---|
| CORE | Broad open-access research metadata and full-text links/content subject to CORE terms | Authenticated API | Priority A; obtain API key and confirm commercial licence/terms for ORIOM7's use case |
| OpenAlex | Scholarly works, authors, institutions, venues, concepts and OA availability | Public/API-key REST API | Priority A; metadata first; full-text only where item-level rights and API allowance permit |
| Europeana | European library, archive, museum, newspaper, image, audiovisual and 3D collections | API key; Search, Record, IIIF, SPARQL and OAI-PMH | Priority A; preserve item-level rights statements |
| Digital Public Library of America (DPLA) | Aggregated US library, archive and museum records | API and bulk metadata downloads | Priority A; verify current API key and record-level rights |
| Internet Archive | Books, texts, web archive, audio, video, software and digitised collections | Official metadata/search APIs and approved access methods | Priority B; metadata discovery first; item-level access and rights checks before any content retrieval |
| Wikisource | Public-domain and openly licensed source texts across languages | Wikimedia APIs / approved dumps | Priority B; preserve edition and language provenance |
| Project Gutenberg | Public-domain ebooks and catalogue metadata | Catalogue feeds and approved machine-readable access | Priority B; territory-specific public-domain and trademark checks |
| Open Library | Book and edition metadata, authors, identifiers and covers | REST API; bulk data through official dumps | Priority B; human-scale lookup only unless Archive.org grants/approves a suitable bulk or partner arrangement |
| OAPEN / DOAB | Open-access scholarly books and publisher records | Metadata/API or harvesting method subject to current documentation | Priority B; verify reuse rights at book and chapter level |

### Later / agreement-dependent candidates

- HathiTrust — catalogue and full-view access depend on item status, user eligibility and institutional arrangements.
- Google Books — bibliographic discovery and permitted preview snippets; do not imply unrestricted full-text access.
- Library of Congress — catalogue, digital collections and authority data through official APIs and bulk datasets.
- BnF / Gallica — French national library catalogue and digitised heritage resources.
- Trove — Australian newspapers, books, images, archives and cultural collections; API access and usage conditions must be confirmed.
- National Diet Library Japan — Japanese books, journals, digitised collections and bibliographic metadata.
- British Library — catalogue and digital collections; API/bulk access and reuse terms require confirmation.
- JSTOR, IEEE Xplore, ACM Digital Library, Springer Nature, Elsevier and other commercial publishers — metadata or full text only under the relevant licence, API agreement or subscription rights.

## Provider adapter contract

Each adapter should implement a common provider interface:

- `provider_id`, `display_name`, `collection_ids[]`
- `search(query, filters, cursor, limit)`
- `get_record(provider_record_id)` where supported
- `health_check()` and provider status reporting
- `normalise(raw_record)` to the existing canonical resource envelope
- `map_rights(raw_record)` to explicit ORIOM7 access and rights states
- `rate_limit_policy` using the existing shared PostgreSQL throttle
- `attribution`, `canonical_url`, `provider_record_id`, `retrieved_at`, `licence_or_rights_basis`

Adapters must use fixed, operator-configured provider endpoints. Do not accept arbitrary caller-supplied URLs. Apply bounded timeouts, response-size limits, schema validation, conservative retries and explicit 429/Retry-After handling. API credentials stay in the backend secret manager.

## Unified metadata model and identity resolution

Map provider records into the existing resource model. Preserve provider-specific fields in namespaced extensions. Add identifiers when supplied: ISBN-10/13, DOI, PMID, PMCID, arXiv ID, OCLC, LCCN, Handle, ORCID, ROR and provider-native IDs.

Deduplication order:
1. Exact persistent identifier in the same identifier namespace.
2. Canonical URL after safe normalisation.
3. Provider record ID within provider.
4. Conservative title/author/year similarity as a review suggestion only.

Never automatically merge distinct editions, translations, versions, preprints and published articles solely because titles match. Preserve work-versus-edition relationships and source-specific record links.

## Rights, access and content policy

- Default to metadata-only discovery.
- Record rights/access status per item, not merely per provider.
- Keep open_access, open_licence, metadata_only, licensed_access, subscription_access, restricted, unknown and withdrawn states distinct.
- Full-text fetch, storage, indexing, summarisation, model training and redistribution are separate permissions; do not infer one from another.
- For Open Library, use individual API lookups for human-facing discovery and official data dumps or an explicit partnership for bulk use. Do not use its API as a high-volume commercial backend.
- For CORE, register the application and obtain the appropriate API key/licence; commercial use is described as possible subject to CORE's terms and licence assessment.
- For Europeana, retain the record-level rights statement for linked digital objects even where API metadata itself is reusable.
- For all providers, honour attribution, takedowns, rate limits, robots and current terms. No paywall, login, DRM or access-control bypass.

## Proposed API surface

These routes are design targets, not implemented endpoints:

- `GET /v1/library/search?q=&collection=&provider=&language=&year_from=&year_to=&access_status=&limit=&cursor=`
- `GET /v1/library/records/{resource_id}`
- `GET /v1/library/providers`
- `GET /v1/library/collections`
- `GET /v1/library/resolve/isbn/{isbn}`
- `GET /v1/library/resolve/doi/{doi}`
- `GET /v1/library/providers/{provider_id}/health` (operator/admin only)

The unified search response should include ranked records, source attribution, canonical links, identifiers, publication details, access/rights state, provider freshness, pagination cursor and explicit partial-provider failures. One provider failure must not fail the whole federated search.

## Search and ranking

Use the existing hybrid lexical/vector retrieval after authorised metadata is imported. For live federated discovery, execute bounded parallel provider searches and merge candidates with reciprocal-rank fusion. Apply deduplication and freshness adjustments without hiding source provenance. Keep provider-specific ranking signals separate from ORIOM7 ranking. Do not treat citation count, popularity or search rank as proof of quality.

## Delivery plan and acceptance gates

### Stage 1 — Foundation (this document and registry)
- Add the library provider candidates and collection model.
- Approve canonical adapter contract, rights rules and API shape.
- Keep all new providers disabled pending provider-specific approval.

### Stage 2 — First connectors
- CORE, OpenAlex, Europeana and DPLA.
- Build mocked contract tests, normalisation tests, rate-limit tests, error isolation and rights mapping.
- Use metadata-first results and explicit outbound links; persist only through the existing reviewed import workflow.

### Stage 3 — Books and open learning
- Internet Archive, Wikisource, Project Gutenberg, Open Library, OAPEN/DOAB.
- Add ISBN resolution and work/edition modelling.
- No bulk harvesting from human-facing APIs.

### Stage 4 — Global heritage and licensed engineering
- Add national libraries, HathiTrust and specialist publishers only after documented API/partnership/contract approvals.

### Release gates
- Staging PostgreSQL migration validation and regression tests.
- Provider-specific fixture tests and live smoke tests with approved credentials.
- Rate-limit and 429 behaviour verified across multiple API workers.
- SSRF, prompt-injection, malformed metadata and oversized response tests.
- Rights-state and attribution visible in the UI and API.
- No secrets in browser bundles, logs, source control or public registries.
- Independent security and licensing review before production enablement.

## Current status

This document and the provider registry additions are an architecture/metadata milestone only. No new library connector, route, database migration, crawler, downloader or frontend feature is claimed as implemented. Existing academic adapters remain as previously documented. This change must remain a draft until the implementation stages and release gates are completed.
