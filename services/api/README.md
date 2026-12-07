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


## Global commerce agentic operating system

Apply migrations 001–011 in numerical order. Migration 011 creates the initial country-desk registry, owner-scoped organisation prospects and outreach drafts. The five pilot desks (GB, CN, US, SG and AE) are research-only configuration records. Routes:

- GET/POST /v1/commerce/prospects
- GET /v1/commerce/country-desks
- GET/POST /v1/commerce/outreach-drafts
- POST /v1/commerce/outreach-drafts/{draft_id}/decision

These routes require the existing authenticated-subject integration and PostgreSQL. Outreach drafts are review records only. There is no message dispatch, purchase, payment, freight booking or customs submission capability in V1. See [GCAOS architecture](../../docs/GLOBAL_COMMERCE_AGENTIC_OS.md) and [data model](../../docs/GLOBAL_COMMERCE_DATA_MODEL.md).


## Global supplier discovery (GCAOS V1.1)

Apply migrations 001–012 in numerical order. Migration 012 stores discovery results separately from prospect records. Configure `SERPAPI_API_KEY` in the API secret manager to enable the existing SerpApi Google search adapter; external search provider charges and terms apply. No API key is committed to source control.

- `POST /v1/commerce/discovery/search` — run one targeted country/sector/role search and save returned links as unreviewed candidates.
- `GET /v1/commerce/discovery/candidates` — list the authenticated user's candidates by review status.
- `POST /v1/commerce/discovery/candidates/{candidate_id}/review` — accept a candidate into the prospects register or dismiss it.

The initial country desks are GB, CN, US, SG and AE. Searches are limited to 20 results per request. Search snippets and titles are discovery leads, not evidence that a company is legitimate, an authorised distributor or a capable supplier. Human acceptance creates a prospect whose verification status remains `unverified`; supplier due diligence is a separate process. Discovery does not automatically crawl result URLs, dispatch messages or create commercial commitments.


## Global commercial intelligence and qualification (GCAOS V1.2)

Apply migrations 001–013 in numerical order. Migration 013 adds source-linked evidence records and qualification snapshots.

- `POST /v1/commerce/prospects/{prospect_id}/evidence` — record a dated finding with source URL, source grade, evidence type and polarity.
- `GET /v1/commerce/prospects/{prospect_id}/evidence` — retrieve the prospect evidence register.
- `POST /v1/commerce/prospects/{prospect_id}/assess` — calculate deterministic role and buyer-signal assessments.
- `GET /v1/commerce/prospects/{prospect_id}/assessments` — retrieve prior snapshots.

Scores are explainable triage signals, not probabilities or certification. Classification uses manually recorded evidence; contradictions are surfaced for human review. Authorisation is not evidence-supported without a first-party or regulator/registry source. No messages or commercial commitments are initiated.


## Demand matching, RFQ drafts and quotations (GCAOS V1.3)

Apply migrations 001–014 in order. Create venture requirements with `POST /v1/commerce/requirements`, run matching with `POST /v1/commerce/requirements/{requirement_id}/match`, inspect matches with `GET /v1/commerce/requirements/{requirement_id}/matches`, create non-dispatched RFQ drafts with `POST /v1/commerce/matches/{match_id}/rfq-drafts`, list drafts with `GET /v1/commerce/rfq-drafts`, and record/retrieve quotes with `POST/GET /v1/commerce/matches/{match_id}/quotes`. Matching scores are explainable triage heuristics. RFQ drafts are not sent; quote records are not accepted offers or purchase commitments.


## Commercial operations (GCAOS V1.4)

Apply migrations 001–015 in numerical order. Supplier onboarding checklist: `POST/GET /v1/commerce/prospects/{prospect_id}/onboarding`, decision: `POST /v1/commerce/onboarding/{onboarding_id}/decision`. Product catalogue: `POST/GET /v1/commerce/prospects/{prospect_id}/products`. Landed-cost estimate: `POST /v1/commerce/landed-cost/estimate` using operator-supplied FX, freight, insurance, duty, taxes and handling. Opportunity pipeline: `POST/GET /v1/commerce/opportunities`, manual stage update: `POST /v1/commerce/opportunities/{opportunity_id}/stage`. Onboarding outcomes are internal review states, not regulatory clearance; landed-cost outputs are estimates, not customs or tax determinations.


## Buyer intelligence and sales pipeline (GCAOS V1.5)

Apply migrations 001–016 in numerical order. Discover buyer candidates using `POST /v1/commerce/discovery/search` with `target_role: "buyer"`, then human-review them. Buyer segmentation: `GET /v1/commerce/buyers` (optional country_code, sector and segment filters). CRM activity timeline: `POST/GET /v1/commerce/prospects/{prospect_id}/activities`. Indicative sales forecast: `GET /v1/commerce/sales-forecast` (optional venture filter). Segments are evidence-derived research priorities, not purchase intent; forecast weights are internal planning assumptions, not calibrated probabilities or booked revenue. No communications are sent.

## Anthropic Claude and independent model review

Anthropic Claude is an optional native Messages API provider. Configure `ANTHROPIC_API_KEY` and `ORIOM7_ANTHROPIC_MODEL` in backend secrets; optional cost-rate variables enable estimated token cost reporting. Existing OpenAI/DeepSeek routing is preserved unless an operator explicitly changes the primary/fallback settings. See [Anthropic Claude Integration](../../docs/ANTHROPIC_CLAUDE_INTEGRATION.md).

- `POST /v1/assistant/independent-review` — authenticated, explicit second-opinion review for supplier discovery, evidence qualification, supplier matching, commercial operations and buyer intelligence. It calls only the selected review provider, requires a different provider from the initial assessment when specified, and does not mutate commerce records or approve actions. The request may incur provider charges; it is not called automatically.

Tests use mocked HTTP responses and fake providers; no Anthropic credentials or paid API requests are required.

## Global trade intelligence and execution (GCAOS V1.6)

Apply migrations 001–017 in numerical order after review. Routes and logistics shortlist: `POST/GET /v1/commerce/trade/routes`, `POST /v1/commerce/trade/routes/{route_id}/match-logistics`. Operator-supplied freight quotes: `POST/GET /v1/commerce/trade/routes/{route_id}/freight-quotes`. Trade cases link opportunities, supplier quotes, freight quotes and routes: `POST/GET /v1/commerce/trade/cases`. Document drafts: `POST/GET /v1/commerce/trade/cases/{trade_case_id}/documents` (pro forma invoice, commercial invoice draft, packing list, PO draft, shipping instructions). Readiness checks: `POST /v1/commerce/trade/cases/{trade_case_id}/checks/{check_key}`, summary: `GET /v1/commerce/trade/cases/{trade_case_id}/readiness`. Route matching is country/role triage only; quotes and transit inputs are operator-supplied. HS codes and origin are not classified or verified. No live freight/tariff/FX APIs, booking, customs filing, document dispatch or transaction authorisation. See [Global Trade Intelligence](../../docs/GLOBAL_TRADE_INTELLIGENCE.md).

## Global procurement and enterprise buyer network (GCAOS V1.7)

Apply migrations 001–018 in numerical order after review. Tender/procurement lead register: `POST/GET /v1/commerce/procurement/opportunities`, human review: `POST /v1/commerce/procurement/opportunities/{opportunity_id}/review`. Recurring buyer demand plans: `POST/GET /v1/commerce/procurement/recurring-plans`. Supplier response register: `POST/GET /v1/commerce/procurement/opportunities/{opportunity_id}/responses`. Currency-separated response comparison: `GET /v1/commerce/procurement/opportunities/{opportunity_id}/comparison`. Contract pipeline: `POST/GET /v1/commerce/procurement/contract-opportunities`, manual stage change: `POST /v1/commerce/procurement/contract-opportunities/{contract_opportunity_id}/stage`. Records are source-linked, operator-entered and owner-scoped. No tender portal connector, bid submission, supplier invitation or contract execution is included. See [Global Procurement Network](../../docs/GLOBAL_PROCUREMENT_NETWORK.md).

Claude's explicit `POST /v1/assistant/independent-review` workflow catalogue now includes `procurement_intelligence`. It can challenge operator-supplied tender records, deadline/source freshness, eligibility and specification assumptions; it remains advisory and cannot submit a bid or award a contract.


## Global multilingual knowledge repositories and universal accessibility — Milestone 9

Apply migrations 001–019 in numerical order after review. The global knowledge layer provides country and language catalogs, domain repository catalogs, owner-scoped source candidates and human review:
- GET/POST /v1/global-knowledge/countries
- GET/POST /v1/global-knowledge/languages
- GET/POST /v1/global-knowledge/repositories
- GET/POST /v1/global-knowledge/sources
- POST /v1/global-knowledge/sources/{source_id}/review
- GET /v1/global-knowledge/accessibility-contract

The framework is designed for all-country and multilingual expansion. It does not arrive pre-populated with every country's data or every language. Catalog entries are coverage metadata, not proof of populated repositories. Source candidates require documented rights and human review; accepted candidates still require the existing approved-host ingestion workflow. Voice, speech synthesis, speech recognition, translation execution and picture-based UI are specified as product contracts but are not connected by this milestone. See [Global Knowledge Repositories and Universal Accessibility](../../docs/GLOBAL_KNOWLEDGE_REPOSITORIES_AND_ACCESSIBILITY.md).


## Multi-model intelligence architecture (Milestone 10)

The authenticated `/v1/intelligence/providers` endpoint lists supported and planned providers and reports only configured model IDs. `POST /v1/intelligence/routing/preview` validates task, language, privacy and optional collaboration policy without calling a model. See `docs/MULTI_MODEL_INTELLIGENCE_ARCHITECTURE.md`. Gemini, Qwen, Mistral, Cohere, Llama and Phi are catalogue-only planned providers; no new vendor credentials or paid calls are required. The preview is not yet wired into assistant generation.
