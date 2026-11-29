# ORIOM7 Public Resource Intelligence Scanner — Technical Specification

**Status:** Implementation-ready architecture specification  
**Owning repository:** oriom7-ai-os  
**First source:** NVIDIA public Agent Knowledge Foundation feed  
**Initial feed URL:** https://developer.nvidia.com/search-data/ll_rag.json

## 1. Objective

Build a rights-aware, auditable discovery and catalogue service for publicly accessible technical resources. The first connector consumes NVIDIA's publicly exposed JSON feed. The architecture then supports additional official product catalogues, API documentation, repository metadata and downloadable documentation.

This is a resource intelligence system, not a private-data extractor. It must not bypass login walls, paywalls, rate limits, robots restrictions or access controls. It must not copy or redistribute resource content without an appropriate rights basis.

## 2. Required capabilities

- Ingest configured official source URLs and documented JSON/API feeds.
- Parse JSON, HTML metadata, OpenAPI documents, GitHub repository metadata and sitemaps.
- Extract product, API, SDK, library, model, dataset, benchmark, hardware, version and compatibility entities.
- Preserve canonical URL, source, retrieval timestamp, dates, version and licence/terms evidence.
- Deduplicate resources by canonical URL and stable provider identifiers.
- Record checksums for downloaded artefacts only where downloading and retention are permitted.
- Track source changes with ETag/Last-Modified where offered and content fingerprints.
- Expose search and export in JSONL/CSV.
- Make crawl activity rate-limited, observable and stoppable.
- Send ambiguous licence items to a review queue; never silently approve reuse.

## 3. Proposed service boundaries

- resource registry: domain models and persistence operations.
- source connectors: official feed and repository connectors.
- fetch policy: robots/terms checks, host allowlist, rate and size budgets.
- parsers: JSON, HTML, OpenAPI and repository metadata parsing.
- normalisation: canonical URLs, tags and deduplication.
- resource classifier: product family and ORIOM7 capability taxonomy.
- change detector: ETag, last-modified and content fingerprint comparison.
- resource API: authenticated search/export endpoints.
- scanner worker: bounded scheduled jobs and retry handling.
- migrations: relational schema and indexes.
- tests: parser fixtures, policy tests, dedupe and ingestion integration tests.

Do not place crawler networking inside request handlers. Use the existing durable worker/queue pattern where appropriate, with bounded concurrency and explicit job state.

## 4. Resource record

Minimum fields:
- id (internal UUID);
- provider and source domain;
- canonical URL;
- title, description, resource type;
- product families and capability tags;
- published, updated, discovered and last-checked timestamps;
- provider resource ID, repository owner/name/ref and commit SHA;
- API authentication requirements (metadata only; never store credentials);
- hardware and platform compatibility;
- SPDX licence, licence URL, terms URL, rights status and review notes;
- access method, HTTP status, ETag and Last-Modified;
- content hash for permitted snapshots;
- supersedes ID and deprecation date;
- ORIOM7 relevance and integration status;
- created and updated timestamps.

Suggested rights states: unknown, metadata_only, review_required, permitted_download, permitted_internal_use, redistribution_permitted, restricted, rejected. Default must be unknown or metadata_only, never permissive.

## 5. Ingestion policy

1. Only allow configured official domains and explicitly approved source URLs.
2. Check relevant robots policy and contractual terms before crawling.
3. Prefer official feeds, documented APIs, sitemaps and GitHub metadata APIs.
4. Apply conservative per-host rate limits, concurrency caps, timeouts and response-size limits.
5. Respect 429 and Retry-After; use exponential backoff with jitter and stop on repeated policy errors.
6. Send a descriptive user agent with contact/project information.
7. Avoid collecting personal data; minimise retained page content.
8. Store metadata and permitted snapshots separately.
9. Record provenance and a complete audit event for every fetch.
10. Provide a kill switch and domain-level pause control.

## 6. Initial NVIDIA connector

The first connector should fetch the published JSON feed by ordinary GET; validate content type, size and JSON structure; retain source URL and timestamp; recursively inspect objects/arrays for resource-like records without assuming one rigid undocumented schema; extract titles, descriptions, URLs, product labels and tags only when present; canonicalise and deduplicate URLs; preserve a minimal raw metadata record for debugging when terms permit; mark rights status conservatively; and produce an initial inventory and parser coverage report.

Do not assume the feed includes every NVIDIA product or every API. It is a discovery seed, not the complete NVIDIA database.

## 7. Further connectors

Implement as separate opt-in connectors after policy review:
- NVIDIA official API docs/catalogue;
- NVIDIA developer platform/product directories;
- NVIDIA public GitHub organisation and NVLabs repositories through documented GitHub APIs;
- NVIDIA NGC public catalogue metadata where access terms permit;
- official model cards and datasets with explicit licence capture;
- other vendors' official APIs and public repositories using the same rights-aware connector interface.

For repository discovery, capture repository URL, visibility, default branch, release/tag and commit SHA. Download source archives only when permitted, and treat each repository's licence and dependencies separately.

## 8. Security controls

- No shell execution of downloaded content.
- No automatic package installation or code execution from discovered repositories.
- No automatic fetching of arbitrary URLs extracted from untrusted resource records; validate against allowlists.
- SSRF protection: block loopback, link-local, private and cloud metadata IP ranges; revalidate redirects and resolved addresses.
- TLS verification; timeout and byte caps.
- Safe JSON/HTML parser configuration.
- Secrets only from a secret manager/environment and never logged.
- Authenticated catalogue API with tenant scoping if user-specific collections are added.
- Audit logs and retention limits.
- Dependency scanning and tests for malformed input.

## 9. API proposal

- POST /api/v1/resource-scans — create an explicitly authorised scan for an approved source.
- GET /api/v1/resource-scans/{scan_id} — status and counts.
- GET /api/v1/resources — filter by provider, type, tag, rights status and product.
- GET /api/v1/resources/{resource_id} — resource metadata/provenance.
- POST /api/v1/resources/{resource_id}/review — authorised rights/integration review.
- GET /api/v1/resources/export?format=jsonl|csv — export metadata.
- POST /api/v1/resource-sources — admin-only source registration.
- POST /api/v1/resource-sources/{source_id}/pause — admin kill switch.

Actual API paths must be reconciled with the existing OpenAPI contract before implementation.

## 10. Acceptance criteria

- The scanner imports valid records from a saved NVIDIA feed fixture.
- It handles malformed records and partial feed failure without data loss.
- Duplicate URLs resolve to one canonical resource while retaining provenance.
- Unknown licences remain non-permissive.
- No URL outside approved domains is fetched.
- Redirects and DNS resolution are checked against SSRF protections.
- 429, Retry-After, timeout and oversized response tests pass.
- Each scan has a durable job record, audit log and reproducible counts.
- JSONL/CSV exports include rights status and provenance.
- All parser, policy and service tests pass.
- No production secret or customer data is present in fixtures or logs.

## 11. Staged implementation

1. Schema, migrations, domain model and saved-feed fixture.
2. NVIDIA JSON connector and parser coverage report.
3. Registry query/export API.
4. Rights-aware source policy, fetch worker and change detector.
5. GitHub public metadata connector.
6. Additional official NVIDIA catalogue connectors.
7. Admin UI, review queue and observability.
8. Additional vendors and cross-provider comparison.

This document specifies the intended build. Do not represent the scanner as implemented until code, migrations, tests and a verified sample scan have been completed.
