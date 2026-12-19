# ORIOM7 Full-Stack Search Engine Audit

**Repository:** `JOHNEBSTER-X7/oriom7-ai-os`  
**Audit basis:** source-tree and implementation review of the feature branch.  
**Status vocabulary:** Implemented in repository; partial/foundation; missing or not evidenced; operationally unverified.

This is a code-evidence audit, not a live penetration test, production readiness certification, benchmark, or exhaustive comparison of competitor products.

## Executive findings

ORIOM7 already has meaningful search and research foundations: PostgreSQL lexical retrieval, optional pgvector semantic retrieval, external SerpApi search, reciprocal-rank fusion, provider-neutral model orchestration, grounded assistant responses, knowledge graph, evidence review, ingestion queue, autonomous research agents, and accessibility components.

The most urgent product gap was the primary frontend: `apps/web/app/page.tsx` rendered accessibility settings rather than a conventional search homepage. The research workspace contained the search flow, but the primary entry path was not a search experience. This branch adds a search-first homepage using the existing same-origin API proxy and existing search/assistant endpoints.

## Architecture inventory — all major body parts

### 1. Frontend / experience layer
- [x] Next.js App Router application and global design tokens.
- [x] Adaptive accessibility provider and settings.
- [x] Research workspace with evidence, graph and timeline views.
- [x] Evidence review centre and autonomous research panel.
- [x] Primary search homepage and query suggestions (added in this branch).
- [x] Search result cards and grounded assistant response presentation (added in this branch).
- [ ] Dedicated search verticals: images, video, news, maps, shopping, academic, code, datasets and local services.
- [ ] Search history, saved searches, bookmarks, collections and user preferences backed by authenticated accounts.
- [ ] Conversation history, rename/archive/delete, branch/continue and export controls.
- [ ] Rich result renderers, media preview, safe URL previews and structured answer blocks.
- [ ] Responsive visual regression and end-to-end interaction suite.
- [ ] Design-system component library and documented wireframes for every state (empty, loading, partial, error, offline, no results, permission denied).

### 2. Middle-end / BFF / orchestration
- [x] Next.js same-origin route proxy for research APIs.
- [x] Model orchestration with primary/fallback provider sequence.
- [x] Search + assistant workflow in research workspace and new homepage.
- [ ] Streaming transport (SSE or fetch streams), cancellation and reconnect/resume.
- [ ] Intent classification and query planning across verticals.
- [ ] Query rewrite, decomposition, spelling correction, language detection and safe expansion.
- [ ] Unified policy, authentication, tenant context, quota and billing middleware.
- [ ] Per-provider timeout budgets, circuit breakers, concurrency limits and retry policy at orchestration boundary.
- [ ] Cache policy, request coalescing and idempotency.
- [ ] Tool permission registry and human-approval gates for agent actions.
- [ ] Central response schema/versioning and typed client SDK.

### 3. Backend / API
- [x] FastAPI service and OpenAPI contract.
- [x] Search endpoint and PostgreSQL lexical index.
- [x] Optional vector index and embedding provider.
- [x] External SerpApi adapter.
- [x] Assistant response generation and model catalog.
- [x] Ingestion, knowledge graph and research-agent routers.
- [ ] Dedicated vertical-search adapters and provider abstraction for each vertical.
- [ ] Full-page fetch/extraction and passage-level chunking with source-to-passage mappings.
- [ ] Claim-to-passage citation entailment/verification.
- [ ] First-class streaming response endpoint and token-level usage accounting.
- [ ] API key lifecycle, OAuth/OIDC integration, tenant-scoped authorization and role-based access control (not evidenced in reviewed route layer).
- [ ] Rate limiting, abuse controls, spend limits and per-tenant usage ledger.
- [ ] Formal error taxonomy and request correlation IDs propagated across services.
- [ ] API contract compatibility and generated client tests.

### 4. Retrieval, indexing and ranking
- [x] Weighted PostgreSQL full-text search.
- [x] Optional pgvector semantic retrieval (fixed 1,536 dimensions in current implementation).
- [x] Reciprocal-rank fusion and canonical URL deduplication.
- [x] Search ingestion eligibility checks for rights basis, robots decision and deletion state.
- [x] Queue-backed ingestion and worker leases.
- [ ] Passage/chunk index with document hierarchy and contextual metadata.
- [ ] Cross-encoder or learned reranking, calibrated confidence and rank-feature logging.
- [ ] Query intent-aware ranking and freshness decay.
- [ ] Language/script-aware tokenisation and evaluated multilingual ranking.
- [ ] Duplicate/syndication detection beyond canonical URL matching.
- [ ] Index sharding, incremental re-index, tombstone propagation and rebuild tooling.
- [ ] Crawl discovery, sitemap handling, scheduled refresh and source health monitoring.
- [ ] Search quality benchmark corpus and offline/online relevance evaluation.

### 5. Model and agent layer
- [x] Provider-neutral generation contract.
- [x] OpenAI-compatible and DeepSeek configuration adapters.
- [x] Sequential provider fallback.
- [x] Autonomous research agent foundation.
- [ ] Additional provider adapters and capability-aware routing.
- [ ] Model selection by task, quality, latency, privacy, residency and cost.
- [ ] Streaming, structured output validation and tool-call lifecycle.
- [ ] Prompt registry, versioning, evaluations and regression gates.
- [ ] Agent sandbox, tool allowlists, scoped credentials, approval and replay.
- [ ] Model/provider health, quota and spend dashboards.
- [ ] Red-team tests for prompt injection, data exfiltration and tool misuse.

### 6. Data / persistence
- [x] PostgreSQL-backed search, graph and queue migrations.
- [x] Optional vector storage.
- [ ] Verified account, tenant, role and API-key schema integration across every route.
- [ ] Conversation/message and user search-history schema with retention/deletion controls.
- [ ] Saved item, collection and feedback schemas.
- [ ] Object storage contract for documents, media and exports.
- [ ] Cache and distributed coordination design validated against real workloads.
- [ ] Backup, restore, point-in-time recovery and disaster-recovery exercises.
- [ ] Data lineage, classification, retention schedule and deletion propagation.

### 7. Security, privacy, trust and legal controls
- [x] Ingestion host checks, robots checks and rights metadata.
- [x] Evidence-review workflow for knowledge assertions.
- [x] Backend-only provider secret configuration documented.
- [ ] End-to-end tenant isolation and row-level security evidence.
- [ ] Authentication/session security review and API key rotation/revocation.
- [ ] SSRF hardening with network egress restrictions and DNS-rebinding-resistant transport.
- [ ] Content sanitisation and safe rendering for hostile HTML/URLs.
- [ ] Prompt injection isolation for retrieved documents and tool outputs.
- [ ] PII minimisation, consent, export, deletion and retention enforcement.
- [ ] Audit logging, security event alerting and incident response runbooks.
- [ ] Dependency/SBOM scanning, secret scanning, SAST, DAST and independent penetration testing.
- [ ] Copyright, licensing, database rights, publisher terms and data-provider contract review for every index/provider.

### 8. Infrastructure / operations / DevOps
- [x] GitHub Actions accessibility workflow.
- [x] API and worker processes documented.
- [ ] Complete CI pipeline: lint, typecheck, unit, integration, contract, e2e, accessibility and security tests.
- [ ] Staging/production environment separation and infrastructure-as-code.
- [ ] Deployment health checks, rollback and release approvals.
- [ ] Central logs, metrics and distributed tracing.
- [ ] SLO dashboards for availability, latency, relevance, freshness and cost.
- [ ] Alerting for provider failure, queue backlog, stale index, spend anomalies and database saturation.
- [ ] Capacity/load/soak tests and recovery drills.
- [ ] Production runbooks and on-call ownership.

### 9. Developer / ecosystem platform
- [ ] Public developer portal, API keys, usage dashboard and docs.
- [ ] SDKs, webhooks, sandbox and sample apps.
- [ ] Plugin/connector directory and permission model.
- [ ] Marketplace, billing, subscription and revenue-share systems.
- [ ] Admin console for providers, sources, crawl policies, prompts and evaluations.

## Wireframe blueprint

### Search homepage
1. Header: ORIOM7 brand; Search, Research, News, Images, Video, Maps, Shopping, Academic, Code; account and settings.
2. Main query composer: natural-language search, attachment affordance when upload is implemented, voice affordance when speech service is implemented, submit and keyboard help.
3. Search mode selector: Web, AI answer, Research, Images, News, Video, Academic, Code.
4. Suggested queries and recent searches (recent searches only after account/history support).
5. AI answer panel: streaming state, concise answer, inline source markers, expandable evidence, copy/share/export.
6. Results: title, URL, snippet, publisher, publication date, freshness, source type, safe preview and pagination/infinite scroll.
7. Refinement rail: time, language, region, source, file type, domain and safe search.
8. Footer: privacy, source policy, accessibility, status and developer API.

### Research workspace
1. Query and research-plan editor.
2. Source collection and inclusion/exclusion.
3. AI synthesis with evidence references.
4. Source comparison and claim verification.
5. Knowledge graph, timeline and contradiction review.
6. Export and reproducibility metadata.

### Enterprise console
1. Tenant and user management.
2. Roles, policies and audit events.
3. Provider/source registry and secrets references.
4. Usage, quotas, billing and spend alerts.
5. Index freshness, job queues and system health.
6. Prompt/model evaluations and release approvals.

## Priority implementation backlog

### P0 — user-visible search product
- Search-first homepage (implemented in this branch).
- Search result states and accessibility semantics (initial implementation added; requires browser/e2e testing).
- Streaming answer experience and cancellation.
- Search history and saved items after identity model is agreed.

### P1 — answer quality and retrieval
- Passage chunking and citation mapping.
- Claim-level citation verification.
- Query understanding and reranking.
- Search benchmark corpus, relevance evaluation and regression gates.

### P2 — security and platform controls
- Authentication, tenant/RBAC, rate limits and usage ledger.
- SSRF/egress hardening and prompt-injection red-team suite.
- Retention/deletion, audit and operational controls.

### P3 — breadth and ecosystem
- Vertical search adapters.
- Developer portal, SDKs and connectors.
- Enterprise console and marketplace.

## Acceptance gates before production claims

- Unit, integration, typecheck, accessibility and end-to-end tests pass.
- Real provider credentials are configured in a secret manager and provider plans permit intended use.
- Migrations are applied and backup/restore is proven.
- Auth and tenant isolation are tested with cross-tenant negative tests.
- Citation evaluation measures claim support, not just citation-ID validity.
- Load tests establish p50/p95/p99 latency and cost per query.
- Monitoring, alerts, rollback and incident runbooks are operational.
- Source licensing, privacy, retention and deletion obligations are reviewed.
- No feature is described as live unless its end-to-end path is implemented and verified.

## Important limitations of this audit

A repository inspection cannot prove that a service is deployed, credentials are active, data sources are licensed, provider plans permit a use, or production security controls are correctly configured. Items marked missing/not evidenced require implementation or environment verification. Competitor comparison must be maintained as a dated evidence-based review rather than assuming features are absent from competitors.


## Implementation progress — retrieval resilience slice

Following the initial homepage integration, the retrieval layer has been strengthened:
- Independent owned-index, semantic-index and external-provider searches now execute concurrently.
- Each retrieval path has a bounded timeout (12 seconds by default).
- A failed or slow provider no longer discards results returned by healthy providers.
- API responses expose `failed_sources` separately from sources that were never configured.
- Failure metadata is isolated per asynchronous request using a context variable.
- Unit tests cover provider exceptions and timeout degradation.

These changes improve resilience but do not replace production circuit breakers, provider-level spend limits, request-wide deadlines, load tests or distributed tracing. The existing test suite and web typecheck still need to pass in GitHub Actions before this slice is considered verified.
