# ORIOM7 — AI Search Engine & AI Operating System

ORIOM7 is a hybrid AI search and intelligence platform combining an independently operated search index with external search providers, plus multi-model orchestration for sourced answers, research workflows and developer APIs.

Its product promise is universal access: people should be able to use ORIOM7 regardless of language, literacy, sight, hearing, mobility, cognitive needs or digital confidence.

## Four universal product pillars
1. **Universal Search** — discover information across sources and languages.
2. **Universal Intelligence** — understand, explain and help solve problems using evidence.
3. **Universal Access** — voice, translation, spoken answers and low-literacy interaction.
4. **Universal Accessibility and Inclusion** — adaptive access for blind and low-vision users and people with neurological, motor, cognitive, learning, sensory or mental-health-related access needs.

## Approved architecture decisions
1. Hybrid search: independent index plus external search providers.
2. Hybrid multi-model architecture: hosted model providers and a future self-hosted capability behind provider adapters.
3. Initial deployment: Vercel web frontend plus managed backend infrastructure.
4. Initial product priority: Search, AI assistant and developer API together.
5. Long-term ambition: proprietary AI cloud and hardware, developed progressively.
6. Universal language, low-literacy access and adaptive accessibility are core requirements, not late add-ons.

## Repository map
- `docs/` — architecture, specifications, implementation plan, universal language/voice access, accessibility/inclusion and adaptive accessibility.
- `packages/accessibility-engine/` — typed preference model, JSON Schema, resolver and contract test cases.
- `contracts/` — machine-readable API contract.
- `apps/web/` — frontend implementation notes.
- `services/api/` — FastAPI service, accessibility endpoints and provider-independent model orchestration.
- `infra/` — deployment guidance.
- `data/` — data and indexing design.
- `research/hardware/` — exploratory hardware research.
- `services/api/knowledge_graph.py` — evidence-linked entity and relationship API.

## Product specifications
- [Software Architecture](docs/SOFTWARE_ARCHITECTURE_DOCUMENT.md)
- [Universal Language and Voice Access](docs/UNIVERSAL_LANGUAGE_AND_VOICE_ACCESS.md)
- [Universal Accessibility and Inclusion](docs/UNIVERSAL_ACCESSIBILITY_AND_INCLUSION.md)
- [Adaptive Accessibility System](docs/ADAPTIVE_ACCESSIBILITY_SYSTEM.md)
- [Adaptive Accessibility Design System](docs/ACCESSIBILITY_DESIGN_SYSTEM.md)
- [Adaptive Accessibility Engine — Technical Design](docs/ADAPTIVE_ACCESSIBILITY_ENGINE.md)
- [Adaptive Accessibility Engine package](packages/accessibility-engine/README.md)
- [Technical Specifications](docs/TECHNICAL_SPECIFICATIONS.md)
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
- [Architecture Decisions](docs/architecture/ADRS.md)
- [OpenAPI contract](contracts/openapi.json)

## Status and scope
This repository establishes the architecture baseline; it does not claim that a global search index, agent catalogue, proprietary models, cloud or silicon already exist. Targets such as 195+ countries/languages, 120+ agents and 300+ tools are ambitions, not current capabilities. Language support must be evaluated per language, dialect and task before it is advertised. Accessibility must be tested with assistive technologies and disabled users; automated scans alone are insufficient.

The Adaptive Accessibility Engine now includes a shared TypeScript profile resolver, a global Next.js accessibility provider, local-only preference storage, account-sync endpoints, PostgreSQL migration and CI workflows. The provider applies text scaling, typography, themes, contrast, target sizing and reduced-motion preferences across the web application. A FastAPI assistant presentation endpoint resolves saved or temporary preferences into structured output directives while preserving citations, uncertainty and safety warnings. Production identity integration, database provisioning, actual model orchestration, translation, speech/voice adapters and assistive-technology validation remain integration work.

ORIOM7 does not diagnose or treat medical or mental health conditions. Accessibility settings are user-selected accommodations, not diagnostic labels or inferred health profiles.

Security: never commit credentials, secrets or private customer data. See SECURITY.md.


## Hybrid search implementation

The API now includes PostgreSQL lexical retrieval over a rights-basis-filtered first-party index, an optional SerpApi Google search adapter, canonical URL deduplication and evidence-aware assistant prompting with source-label mapping. The index schema is in `services/api/migrations/002_search_index.sql`. Controlled source registration, single-page ingestion and a PostgreSQL-backed distributed crawl queue/worker are implemented. Optional pgvector semantic retrieval is now available behind explicit configuration; multilingual evaluation, passage-level retrieval and semantic claim-to-source verification remain outstanding. See [Hybrid Search and Grounding](docs/HYBRID_SEARCH_AND_GROUNDING.md).


The search API now supports optional pgvector semantic retrieval alongside PostgreSQL lexical search, with reciprocal-rank fusion and cross-language vector matching when configured. Semantic indexing requires migration 005 and an explicitly configured embedding provider; see [Hybrid Search and Grounding](docs/HYBRID_SEARCH_AND_GROUNDING.md). Do not advertise broad language coverage until per-language retrieval quality has been benchmarked.


## Knowledge graph and intelligence layer

The graph now supports evidence-linked candidate extraction, temporal relationship validity, similarity-ranked entity resolution suggestions, potential-conflict triage for explicitly single-valued predicates, and bounded multi-hop paths through accepted assertions. Every traversed relationship retains its source evidence. Entity suggestions never auto-merge records; conflict reports are hypotheses for human review, not proof of contradiction. Apply migrations 006–008 after 001–005. See [Knowledge Graph Foundation](docs/KNOWLEDGE_GRAPH_FOUNDATION.md).


## Graph-aware research assistant

The assistant can now use accepted, source-backed knowledge-graph assertions alongside hybrid search. It keeps graph citations separate from search citations and reports unresolved potential inconsistencies without presenting them as verified contradictions. This is a bounded first integration: entity matching is name/alias based, paths do not prove causation, and semantic claim verification remains future work. See [Graph-Aware Research Assistant](docs/GRAPH_AWARE_RESEARCH_ASSISTANT.md).


## Research intelligence workspace

The Next.js app now includes a dedicated `/research` workspace for hybrid source search, graph entity exploration, source comparison, historical relationship timelines and Markdown research-report export. It uses a same-origin authenticated API proxy and keeps graph evidence provenance visible. See [Research Intelligence Workspace](docs/RESEARCH_INTELLIGENCE_WORKSPACE.md).


## Evidence verification centre

The `/research/review` workspace lets explicitly authorised human reviewers inspect pending graph assertions, open their source, and accept or reject claims. The API restricts access to an explicit authenticated-subject allow-list and a server-held review token. See [Evidence Verification Centre](docs/EVIDENCE_VERIFICATION_CENTRE.md).


## Autonomous research agents

ORIOM7 now queues user-initiated research for a separate PostgreSQL-backed worker. It uses specialist planning, evidence-retrieval and synthesis stages, stores run history, retries bounded failures and supports opt-in recurring schedules. Candidate graph assertions still require human review. Apply migration 010 and run `python worker.py` alongside the API. See [Autonomous Research Agents](docs/AUTONOMOUS_RESEARCH_AGENTS.md).


## Prompt Intelligence

ORIOM7 is expanding to include a proprietary, model-independent prompt engineering and intelligence layer for prompt discovery, creation, optimisation, cross-model evaluation, versioning, governance and deployment. This is a documented architecture foundation; implementation is phased and must follow the existing security, tenancy, evidence and accessibility principles.

- [Prompt Intelligence Platform](docs/PROMPT_INTELLIGENCE_PLATFORM.md)
- [Competitive Research Framework](docs/PROMPT_INTELLIGENCE_COMPETITIVE_RESEARCH.md)
- [Implementation Roadmap](docs/PROMPT_INTELLIGENCE_IMPLEMENTATION_ROADMAP.md)


## Full-stack search engine audit

The primary homepage now provides a search-first experience backed by the existing search and grounded assistant endpoints. The complete architecture inventory, frontend/middle-end/backend breakdown, wireframe blueprint, gaps and phased implementation backlog are documented in [ORIOM7 Full-Stack Search Engine Audit](docs/ORIOM7_FULL_STACK_SEARCH_ENGINE_AUDIT.md).

Accessibility preferences remain available at `/settings`; the research workspace remains available at `/research`.


## Universal integration and agent architecture

See [`docs/ORIOM7_UNIVERSAL_INTEGRATION_AND_AGENT_ARCHITECTURE.md`](docs/ORIOM7_UNIVERSAL_INTEGRATION_AND_AGENT_ARCHITECTURE.md) for the model, modality, connector, MCP, plugin, agent, industry-specialist, automation, governance and developer-platform architecture. The capability inventory is exposed at `GET /v1/capabilities`.


## Global multilingual and literacy-inclusive search

ORIOM7's global language and inclusion programme is specified in [Global Multilingual Search and Accessibility](docs/ORIOM7_GLOBAL_MULTILINGUAL_SEARCH_AND_ACCESSIBILITY.md). The API includes Unicode-normalized query profiling, explicit language-tag validation and writing-system evidence in search responses. It also supports an optional operator-supplied local fastText language-identification model, reporting predicted language and confidence without silently filtering cross-language results. Translation, speech, visual search, cross-language quality evaluation and per-language benchmarks remain separate implementation work. Worldwide coverage is a target, not a current support claim.


## Developer console API foundation

Organisation-level developer console endpoints now expose a plan and usage overview, daily usage series, subscription and recent checkout state, and webhook endpoint configuration. Webhook signing secrets are returned once and stored as HMAC digests. The endpoint/delivery-ledger schema is migration 018. **Webhook delivery is not active**: an SSRF-hardened dispatcher, retry worker and delivery log API must be implemented before production use. Invoice retrieval and the graphical console are also outstanding. See [Developer Console API](docs/DEVELOPER_CONSOLE_API.md).

Minimal dependency-free JavaScript and Python SDK starters are in `sdks/javascript` and `sdks/python`; they are scaffolds and have not been published to package registries.


## Developer console

The Next.js application includes an initial `/developer` console for organisation selection, plan and request metrics, daily usage visualisation, API key creation/revocation and webhook endpoint configuration. It uses a same-origin authenticated proxy to the FastAPI developer and enterprise APIs. The console depends on the developer-console endpoints and database migrations 016–018 being deployed. Webhook delivery is not active; the UI explicitly warns against relying on configured endpoints for production event delivery. See [Developer Console API](docs/DEVELOPER_CONSOLE_API.md).


### Developer experience additions

The `/developer` dashboard now includes a read-only interactive API explorer for selected catalogue and plan endpoints. A TypeScript SDK starter is available at `sdks/typescript`, alongside the JavaScript and Python starters. The explorer does not persist entered API keys; SDK packages remain unpublished and require release validation.


### OAuth developer applications
The developer console supports confidential OAuth 2.0 client registration, secret rotation and revocation, short-lived client-credentials tokens, and organisation security audit events. The platform supports confidential client_credentials and authorisation-code + PKCE grants, signed-in user consent, single-use authorisation codes, rotating refresh tokens and the `prompt:read` scope. It is not an OpenID Connect provider and public browser/mobile clients without a secret are not supported. Apply migration 019 before enabling.
