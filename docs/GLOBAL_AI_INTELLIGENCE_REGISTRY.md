# ORIOM7 Global AI Intelligence Registry

**Status:** Initial implementation foundation; catalogue expansion in progress.  
**Coverage target:** 500+ records across China, United States, Europe, South Korea, Japan and international projects.

## Purpose

A source-backed directory of AI models, autonomous agents, frameworks, providers, research organisations, platforms, infrastructure, datasets and benchmarks. This extends ORIOM7's existing search, research-agent and evidence-review capabilities.

## Data contract

Each record has a stable slug, entity type, developer, region/country, description, official website, optional GitHub/API/research/partnership URLs, categories, modalities, model-weight access, licence metadata, commercial-use review status, availability, evidence status, source records, metadata and verification timestamp.

Unknown means unknown. Do not infer an open-source licence from downloadable weights, an API endpoint from a product page, or a partnership contact from a corporate homepage. Use official contact pages rather than collecting personal contact details.

## Regions

- China
- United States
- Europe (country is recorded separately)
- South Korea
- Japan
- International (multi-region projects)
- Other

## Entity types

`model`, `agent`, `framework`, `provider`, `research_organisation`, `platform`, `infrastructure`, `dataset`, `benchmark`.

## API

- `GET /v1/global-ai/stats` — published counts by region and entity type; shows progress toward 500.
- `GET /v1/global-ai/entities?q=&region=&entity_type=&category=&weights_access=&limit=&offset=` — searchable, filterable catalogue.
- `GET /v1/global-ai/entities/{slug}` — one published entry.
- `POST /v1/global-ai/entities` — token-protected upsert for approved ingestion.
- `POST /v1/global-ai/seed` — token-protected, idempotent import of the curated starter set.

Set `ORIOM7_GLOBAL_AI_INGESTION_TOKEN` in the API secret manager. Send it only from a trusted server-side operator or ingestion worker as `X-ORIOM7-REGISTRY-TOKEN`. Never expose it in the browser.

Apply `services/api/migrations/017_global_ai_intelligence_registry.sql` after migration 016. Then run the API and call the protected seed endpoint once. The migration is additive and does not alter existing LAB OS tables.

## Source and evidence policy

1. Prefer official model cards, developer documentation, release announcements, GitHub repositories and institutional research pages.
2. Preserve source URLs and identify source type.
3. Separate official statements from third-party reporting and independent benchmarks.
4. Record exact licence name and licence URL only when checked against the applicable model/repository licence.
5. Treat weights access and commercial-use rights as separate fields.
6. Mark unknown licence and commercial rights as `unknown` or `review_required`.
7. Use `primary_source_verified` only after reviewing a relevant primary source; otherwise use `single_source` or `corroborated`.
8. Recheck availability, licence, API docs and model versions periodically.
9. Respect terms, robots policies, copyright, database rights, privacy and rate limits. Do not bulk scrape sites without a lawful basis.
10. No record constitutes endorsement, security assurance, legal advice or a live availability promise.

## Expansion plan to 500+

The starter set is intentionally curated and smaller than the 500-record target. Expand in audited batches:
- 150 foundation models and specialist models.
- 100 agents and agentic products.
- 100 frameworks, SDKs and developer tools.
- 75 providers, research labs and AI platforms.
- 75 infrastructure, datasets and benchmarks.

Before a batch is published, validate canonical identity, official source, duplicate status, region, entity type and evidence status. The stats endpoint reports actual published rows; it must never display the target as the current count.

## ORIOM7 integration

The registry is a first-party data domain. It can be indexed by ORIOM7's existing hybrid retrieval pipeline and connected to its knowledge graph after record-level evidence validation. The API is a persistent catalogue foundation; it does not by itself create a finished UI, run a live crawler, verify all 500 entries, or establish external partnerships.

## Initial source discovery references

- Stanford AI Index: https://hai.stanford.edu/ai-index
- Hugging Face models: https://huggingface.co/models
- ModelScope: https://www.modelscope.cn/models
- GitHub AI agents topic: https://github.com/topics/ai-agents
- GitHub LLM topic: https://github.com/topics/llm
- China model tracker (secondary research): https://asiaai.fyi/guides/china-frontier-models-tracker/
- South Korea model tracker (secondary research): https://asiaai.fyi/guides/south-korea-frontier-models-tracker/
- Open model tracker (secondary research): https://agibytes.net/models/

Secondary directories are discovery aids, not authoritative licence or availability records.
