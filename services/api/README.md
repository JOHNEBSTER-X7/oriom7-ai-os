# ORIOM7 API Service

Runtime target: Python 3.12+ and FastAPI.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

The API starts with an in-memory accessibility-profile store when `DATABASE_URL` is unset and `ORIOM7_ENV` is not `production`. This is for local development and tests only; profiles are lost on restart.

For durable storage, apply `migrations/001_accessibility_profiles.sql`, set `DATABASE_URL`, then start the API. Production startup deliberately fails without `DATABASE_URL`.

## Authentication integration

The accessibility routes derive the profile owner from `request.state.user_id`, which must be set by trusted OIDC/session authentication middleware. They do not accept a user ID from the request body.

For local-only testing, set `ORIOM7_ALLOW_DEV_USER_HEADER=true` and send `X-ORIOM7-DEV-USER`. Never enable this option in a public or production deployment. The repository does not yet include a complete OIDC provider integration.

## Accessibility endpoints

- `GET /v1/accessibility/profile`
- `PUT /v1/accessibility/profile`
- `DELETE /v1/accessibility/profile`
- `POST /v1/accessibility/resolve` (temporary overrides; never persisted)

The profile stores functional preferences, not diagnoses or inferred health information.

## Tests

```bash
pip install -r requirements-dev.txt
PYTHONPATH=. pytest -q
```

Apply migrations 001–007 in numerical order before using all persistent search, semantic retrieval, queued ingestion and knowledge graph features. See [Hybrid Search and Grounding](../../docs/HYBRID_SEARCH_AND_GROUNDING.md) and [Knowledge Graph Foundation](../../docs/KNOWLEDGE_GRAPH_FOUNDATION.md). Controlled single-page ingestion and a PostgreSQL-backed queue worker are implemented; recursive link discovery and scheduled URL discovery are not.


## Model providers and assistant generation

The API loads configured model providers during startup. See [Model Provider Configuration](../../docs/MODEL_PROVIDER_CONFIGURATION.md) for environment variables, explicit model IDs, primary/fallback routing and pricing configuration.

- `GET /v1/models` — authenticated catalogue of configured model IDs and enabled capabilities.
- `POST /v1/assistant/responses` — authenticated non-streaming generation endpoint.

Set provider secrets in the deployment secret manager. A provider is enabled only when both its API key and explicit model ID are configured. The initial adapters use the OpenAI Responses API-compatible contract, including DeepSeek's documented Responses endpoint.

The assistant endpoint applies the saved accessibility profile. It returns token usage and provider metadata, with estimated cost only when configured rates are supplied. It does not yet connect to hybrid retrieval, citation verification, tool execution, streaming or durable conversation history; the response explicitly identifies grounding as not connected.


## Controlled search ingestion

Configure `ORIOM7_INGESTION_TOKEN` as a long random secret in the API secret manager. Do not expose it in the browser application. The ingestion routes use the `X-ORIOM7-INGESTION-TOKEN` header and require a configured database pool.

- `POST /v1/ingestion/sources` — register an HTTPS host with a documented rights basis, approval reference and approving operator.
- `POST /v1/ingestion/crawl` — fetch and index one URL on an approved host.

The initial crawler is deliberately single-page: it does not follow links or redirects, accepts only HTTPS on port 443, checks public DNS resolution and robots.txt, accepts HTML/plain text only, and caps page downloads at 2 MB. It records indexed/unchanged/blocked/failed outcomes. The ingestion token is an operator credential, not a replacement for an enterprise identity and role-management system.

A host registration is an operator attestation. Confirm licence/terms, privacy, copyright, retention and deletion permissions before registering a source. Deploy network-level egress restrictions as an additional SSRF defence, because DNS validation at application level cannot guarantee address pinning across a later HTTP connection.


## Controlled search ingestion

Configure `ORIOM7_INGESTION_TOKEN` as a long random secret in the API secret manager. Do not expose it in the browser application. The ingestion routes use the `X-ORIOM7-INGESTION-TOKEN` header and require a configured database pool.

- `POST /v1/ingestion/sources` — register an HTTPS host with a documented rights basis, approval reference and approving operator.
- `POST /v1/ingestion/crawl` — fetch and index one URL on an approved host.

The initial crawler is deliberately single-page: it does not follow links or redirects, accepts only HTTPS on port 443, checks public DNS resolution and robots.txt, accepts HTML/plain text only, and caps page downloads at 2 MB. It records indexed/unchanged/blocked/failed outcomes. The ingestion token is an operator credential, not a replacement for an enterprise identity and role-management system.

A host registration is an operator attestation. Confirm licence/terms, privacy, copyright, retention and deletion permissions before registering a source. Deploy network-level egress restrictions as an additional SSRF defence, because DNS validation at application level cannot guarantee address pinning across a later HTTP connection.


## Distributed crawl workers

Apply `004_distributed_crawl_queue.sql` after migration 003. The API exposes `POST /v1/ingestion/queue`, protected by `X-ORIOM7-INGESTION-TOKEN`; it validates that the exact HTTPS host is registered and approved, then stores a durable queue job without fetching the page in the API process.

Run one or more independent worker processes from `services/api`:

```bash
python worker.py
```

Each worker claims jobs using PostgreSQL row locks and `SKIP LOCKED`, records a lease, checks source approval again, enforces per-source request spacing and a rolling 24-hour page quota, checks robots.txt, and indexes the page. Expired worker leases can be reclaimed. Transient failures use bounded exponential retry; policy/content failures are terminal until an operator explicitly requeues the page. Repeated queue requests refresh terminal/completed jobs.

Worker settings:
- `DATABASE_URL` — required.
- `ORIOM7_CRAWL_WORKER_ID` — optional worker identifier; defaults to hostname.
- `ORIOM7_CRAWL_IDLE_SECONDS` — idle polling interval; defaults to 3 seconds.

Run workers as a separately supervised service (for example, a container or process manager), not inside the FastAPI web process. Configure database backups, metrics, queue-age alerts and network egress controls before production use. A worker fleet is not automatically provisioned by this repository change.


## Multilingual semantic search

Semantic retrieval is optional. The PostgreSQL target must support pgvector; apply `migrations/005_semantic_search.sql` after migrations 001–004. Set `ORIOM7_SEMANTIC_SEARCH_ENABLED=true` and configure `ORIOM7_EMBEDDING_API_KEY`, `ORIOM7_EMBEDDING_BASE_URL` and `ORIOM7_EMBEDDING_MODEL` in the API and worker secret managers. Defaults are the OpenAI embeddings endpoint and `text-embedding-3-small` (1,536 dimensions). Never expose embedding credentials to the web client.

When enabled, search combines PostgreSQL lexical results with pgvector cosine similarity using reciprocal-rank fusion. Semantic retrieval is cross-language by default; set `ORIOM7_SEMANTIC_LANGUAGE_FILTER=true` to constrain results to the requested language. This depends on embedding-model quality and must be evaluated per language before advertising coverage.

The queue worker embeds new/updated pages. To populate the existing eligible corpus, run `python semantic_index.py` from this directory. The backfill sends up to 12,000 characters per document to the configured embedding provider in batches. It only processes indexed, non-deleted documents with a non-empty rights basis and an allowed/not-applicable robots status. Review data-processing terms and provider costs first.

Vectors are document-level, fixed at 1,536 dimensions and do not establish factual support. Passage chunking, claim-to-passage verification and multilingual evaluation benchmarks remain future work. Lexical search remains available when semantic search is disabled.


## Evidence-linked knowledge graph

Apply migrations 006–008 after migrations 001–005. Migration 008 adds optional temporal validity dates to assertions. The API provides candidate submission, token-protected human review, entity/alias lookup, one-hop graph reads, duplicate-identity suggestions, potential-conflict triage and bounded multi-hop paths:

- `POST /v1/knowledge/observations`
- `POST /v1/knowledge/assertions/{assertion_id}/review`
- `GET /v1/knowledge/entities?q=...`
- `GET /v1/knowledge/entities/{entity_id}`
- `GET /v1/knowledge/entities/{entity_id}/resolution-candidates`
- `GET /v1/knowledge/assertions/potential-conflicts?predicate=...&single_valued=true`
- `GET /v1/knowledge/entities/{entity_id}/paths?max_depth=2&as_of=YYYY-MM-DD`
- `POST /v1/knowledge/documents/{document_id}/extract`

Assertions may include `valid_from` and `valid_to` when dates are explicitly supported by source evidence. Unknown bounds remain null. Multi-hop traversal is limited to depth 1–3 and includes evidence for every edge. Optional `as_of` filters relationships by their recorded validity window.

Resolution candidates are similarity-ranked suggestions only; ORIOM7 does not merge entities automatically. Potential conflicts are returned only when the caller explicitly confirms the predicate should be single-valued; overlapping accepted claims with different objects are flagged for human assessment, not automatically labelled false. Multi-valued relationships must not be analysed as single-valued.

Every assertion must reference eligible indexed evidence. Submitted and extracted assertions remain `unverified`; graph reads return accepted assertions only. Set `ORIOM7_GRAPH_REVIEW_TOKEN` in backend secrets to enable review. The model extraction endpoint requires a configured provider and the optional worker hook remains disabled by default. These capabilities are research and review aids, not automated fact verification. See [Knowledge Graph Foundation](../../docs/KNOWLEDGE_GRAPH_FOUNDATION.md).


## Research agent worker

Run `python worker.py` as a separate supervised process. Apply migrations 001–010 first. The worker processes approved crawl jobs and durable research-agent jobs, and enqueues due recurring schedules. Configure the worker with DATABASE_URL, model provider credentials and search provider credentials. Without a configured model provider, research jobs cannot execute.

## Multidimensional vector retrieval

Apply migrations 001–011 in numerical order. Migration 011 preserves existing 1,536-dimensional embeddings while adding dimension-aware storage and support for multiple embedding models per document. Configure `ORIOM7_EMBEDDING_DIMENSIONS` (default 1536) to a dimension supported by the selected model/provider. HNSW cosine indexing is used up to 2,000 dimensions; higher dimensions use exact cosine ranking up to 16,000 dimensions, with higher compute cost. See [Vector Retrieval and Embeddings](../../docs/VECTOR_RETRIEVAL_AND_EMBEDDINGS.md).

## Visual Intelligence V1

The optional `POST /v1/vision/analyze` endpoint accepts JPEG, PNG and WebP images up to 10 MB plus a question up to 2,000 characters. It requires a developer API key and an operator-configured HTTPS provider. Configure `ORIOM7_VISION_ENDPOINT`, optional `ORIOM7_VISION_API_KEY`, and optional `ORIOM7_VISION_MODEL`. The provider receives a JSON request containing the model, question and base64-encoded image, and must return a non-empty `description` plus optional bounded `answer`, `objects` and `text_found` fields. Images are not persisted by ORIOM7, but are forwarded to the configured provider. Review provider privacy, retention and data residency before enabling it. See [Visual Intelligence V1](../../docs/VISUAL_INTELLIGENCE_V1.md).


## Universal technology and academic catalogue

Apply migration `019_universal_technology_catalogue.sql` after migrations 001–018. It seeds the 60-domain taxonomy and 36 academic/research provider catalogue records. `catalog.py` exposes authenticated read routes at `/v1/catalog/domains`, `/v1/catalog/providers`, `/v1/catalog/resources` and `/v1/catalog/resources/{resource_id}`. The operator-token-protected `POST /v1/catalog/resources/import` endpoint validates metadata, HTTPS canonical URLs, provider/domain IDs and rights states; full-text payloads are rejected. Provider entries remain proposed until individual connectors are implemented, tested and enabled. See [Universal Catalogue API](../../docs/ORIOM7_UNIVERSAL_CATALOGUE_API_V1.md).


## Academic metadata discovery connectors

The catalogue API includes provider-backed metadata discovery routes: `GET /v1/catalog/discover/arxiv` and `GET /v1/catalog/discover/crossref`. arXiv results are parsed from Atom metadata and protected by a PostgreSQL advisory-lock throttle enforcing a minimum 3.1-second interval across instances sharing the database. Crossref requests are capped at 25 results and can include `ORIOM7_CROSSREF_MAILTO` in the User-Agent. These endpoints return candidate metadata; they do not automatically persist results. Apply migration 020 after migration 019. See [Academic Metadata Discovery Connectors](../../docs/ORIOM7_ACADEMIC_METADATA_DISCOVERY_CONNECTORS_V1.md).


## Academic discovery connectors v2

The metadata catalogue now has additional authenticated discovery routes: `GET /v1/catalog/discover/openalex`, `/discover/semantic-scholar` and `/discover/pubmed`, alongside the earlier arXiv and Crossref routes. Configure `ORIOM7_OPENALEX_API_KEY`, optional `ORIOM7_SEMANTIC_SCHOLAR_API_KEY`, and optional `ORIOM7_NCBI_API_KEY` / `ORIOM7_NCBI_EMAIL` in backend secrets. All return candidate metadata only and do not auto-persist results or copy abstracts/full text. Provider requests use shared PostgreSQL advisory-lock throttling and surface 429 responses. ORCID is intentionally not called: its public API is restricted to non-commercial use; a commercial integration requires the appropriate member agreement and user-authorised OAuth. See [Academic Metadata Discovery Connectors v2](../../docs/ORIOM7_ACADEMIC_METADATA_DISCOVERY_CONNECTORS_V2.md).
