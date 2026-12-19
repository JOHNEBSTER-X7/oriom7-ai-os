# ORIOM7 Universal AI, Integration, Agent and Tool Architecture

## Product requirement

ORIOM7 is to be a model-neutral AI operating environment, not a thin chat interface. It must coordinate model providers, modalities, search/retrieval, connectors, MCP, plugins, specialist agents, deterministic tools, automations, human approvals, governance and observability through common contracts.

This document is the capability architecture and implementation register. A catalog entry or roadmap item is not proof of a deployed integration. Runtime status must be measured from adapter registration, configuration, health checks and successful permissioned calls.

## 1. Model provider and modality layer

### Provider families
- Foundation model APIs: OpenAI, Anthropic, Google Gemini, DeepSeek, Mistral, Cohere, xAI, Perplexity.
- Open-weight model ecosystems: Meta Llama, Alibaba Qwen, Microsoft Phi, Gemma, Falcon, Yi and other licensed model families.
- Inference platforms: NVIDIA NIM, Groq, Together AI, Fireworks AI, OpenRouter, Hugging Face Inference, Replicate, Modal, Cloudflare Workers AI.
- Cloud model catalogues: Amazon Bedrock, Azure AI Foundry and Google Cloud Vertex AI.
- Local and self-hosted inference: Ollama, vLLM, llama.cpp and compatible OpenAI-style gateways.

### Model capability contract
Every adapter must declare supported modalities, context/output limits, structured output, tool calling, streaming, batch support, token accounting, rate limits, region/data residency, retention controls, safety features and pricing provenance. Do not infer feature parity from a common API shape.

Required modalities and tasks:
- Text chat, long-context analysis, reasoning, structured JSON, function/tool calling and streaming.
- Image understanding, image generation, image editing and OCR.
- Audio transcription, speech synthesis, realtime audio, diarisation and translation.
- Video understanding, timestamped summarisation and generation where available.
- Embeddings, sparse retrieval, reranking, moderation, classification and translation.
- Code generation, code review, repository understanding and test generation.

## 2. Routing and orchestration
Build a policy-driven router with explicit task profiles, capability matching, quality tiers, cost/latency budgets, residency and privacy constraints, provider health, quota awareness, fallback policy and user override. Add multi-model debate/critique only where useful and bounded. Track model/version, prompt version, tool calls, tokens, latency, cost estimate and outcome. Never silently route regulated or sensitive data to an unapproved provider.

## 3. Connectors and MCP
Connector framework requirements:
- OAuth2/OIDC and service-account credential flows; scoped permissions and tenant isolation.
- Read/write capability declarations, user consent, least privilege, token refresh, revocation and audit.
- Normalised objects for files, messages, events, contacts, records, tickets and transactions.
- Incremental sync, pagination, webhooks, retries, idempotency, deletion propagation and source lineage.
- MCP client and server support: tool discovery, resources, prompts, capability negotiation, transport lifecycle, authentication, allowlists, approval policy, schema validation, timeout, cancellation and audit.
- OpenAPI, GraphQL, webhooks and event-bus connectors in addition to MCP.

Initial connector targets include Google Workspace, Microsoft 365, Slack, Teams, GitHub, GitLab, Notion, Jira, Confluence, Salesforce, HubSpot, Stripe, Shopify, common SQL/NoSQL databases, cloud object stores, ERP/CRM/HR systems and user-defined APIs. Each connector requires an adapter, scopes, contract tests, documented data handling and a permission review.

## 4. Plugin ecosystem
Plugins are versioned packages declaring manifest, publisher identity, permissions, data classes, supported events, input/output schemas, dependencies, network access, billing implications and compatibility. Include first-party, third-party, private enterprise and industry-specific plugins; signed releases, sandboxing, review, revocation, version pinning and an admin allowlist. Plugins cannot inherit user authority beyond granted scopes.

## 5. Agent operating system
Agent runtime components:
- Agent registry, manifests, skills, tool grants, model profile and versioning.
- Planner, task decomposition, scheduler, queue, worker pool and delegation.
- State/memory with explicit scopes, retention, provenance and user controls.
- Tool broker, connector broker, MCP gateway and secrets boundary.
- Sandboxed code/browser execution, resource/time limits and egress policy.
- Human approval checkpoints for external writes, financial/legal/healthcare actions and irreversible operations.
- Tracing, replay, evaluation, red-team tests, rollback and incident kill switch.

### Cross-industry specialist catalogue
Finance/banking/insurance: financial, treasury, credit, risk, compliance, fraud, actuarial and investment research agents.
Legal/government: legal research, contract, policy, regulatory monitoring, procurement and casework agents.
Healthcare/life sciences: literature, coding, pharmacovigilance, clinical-trial and operations agents. These support professionals; they do not diagnose or make clinical decisions.
Manufacturing/industrial: industrial engineering, quality, maintenance, supply chain, semiconductor process and digital-twin agents.
Energy/mining/utilities: energy markets, renewables, mining research, asset integrity and environmental compliance agents.
Retail/e-commerce: merchandising, catalogue, pricing, customer support, marketplace operations and demand forecasting agents.
Agriculture/food/hospitality: agronomy, food safety, restaurant operations, hospitality revenue and food supply chain agents.
Construction/real estate: quantity surveying, property research, planning, project controls and facilities agents.
Logistics/trade/transport: customs documentation, trade compliance, freight, routing and warehouse agents.
Education/research/media: academic research, curriculum, learning coaching, editorial, media production and fact-checking agents.
Technology/telecom/cyber: software, DevOps, security, data engineering, telecom and product agents.
Travel/environment/nonprofit: travel research, sustainability, impact measurement, grants and programme operations agents.

Each specialist must have a task taxonomy, permitted tools, required source evidence, domain-specific evaluation set, prohibited decisions, escalation rules and human owner. Names in the registry are planned profiles until implemented and tested.

## 6. Tools: automation and non-automation

Non-automation tools are user-invoked capabilities such as search, research, document and spreadsheet analysis, code workspace, visualisation, translation, comparison, simulation, knowledge management, accessibility and media creation.

Automation tools execute repeatable or conditional work: schedules, event triggers, webhook listeners, workflow graphs, approvals, notifications, retries, dead-letter queues, agent delegation and browser/desktop/API actions. All external write operations require scoped authorisation, idempotency and audit. High-impact actions require confirmation.

## 7. Search, knowledge and data plane
Maintain lexical, vector and graph retrieval; document parsing/OCR; chunking; metadata and access-control filters; reranking; freshness; deduplication; multilingual search; citation mapping and claim-level evidence checks. Support user files, enterprise sources and licensed public web sources with provenance, rights metadata, deletion and retention controls.

## 8. Trust, security and governance
Tenant isolation, RBAC/ABAC, secret vault, key rotation, encryption, audit logs, data residency, retention, export/deletion, prompt-injection defences, SSRF protection, content safety, malware scanning, supply-chain signing, policy enforcement, DLP/PII controls and abuse monitoring. Provider and connector data-use policies must be reviewed before production enablement.

## 9. Developer and operator platform
Provide API gateway, typed SDKs, webhooks, connector/agent/plugin developer portal, manifests, sandbox, test harness, model and tool catalogue, tenant admin, usage metering, quotas, billing hooks, feature flags, health dashboard, traces, SLOs, alerts, backups, disaster recovery and incident runbooks.

## 10. Delivery sequence
- P0: capability contracts and registry; provider adapters and contract tests; credential/permission boundaries; tenant/auth review; tool broker and audit.
- P1: dedicated Anthropic and Gemini adapters; embeddings/rerankers; MCP client; connector SDK and first-party connectors; streaming and cancellation.
- P2: modality adapters; plugin runtime; agent registry and sandbox; approvals; workflow scheduler and event triggers.
- P3: industry specialist packs, developer marketplace, advanced evaluations, billing, multi-region and enterprise controls.

## 11. Definition of done
A capability is complete only when it has: implementation, manifest/schema, secrets and permission model, unit/contract/integration tests, failure and timeout handling, observability, documentation, security review, evaluation criteria and a verified deployment/configuration state. A roadmap label is never a live integration claim.
## 12. Multilingual retrieval evaluation

A deterministic benchmark smoke suite lives at `services/api/tests/test_multilingual_retrieval_benchmark.py`. It covers language-tagged fixtures for English, Spanish, French, Arabic, Hindi, Swahili and Chinese, and checks Recall@k, reciprocal rank (MRR), nDCG@k and cross-language result retention.

This suite verifies metric implementations and retrieval plumbing only. Its synthetic fixtures do not establish real-world relevance quality, language parity or production coverage. Before tuning query translation, expansion, embeddings or reranking, build a human-labelled corpus with native-speaker review, query intents, graded relevance, script/locale variants and train/validation separation. Report per-language and macro-averaged metrics, plus confidence intervals where corpus size permits.
### Human-labelled relevance corpus and evaluator

The evaluator at `services/api/evaluation/multilingual_relevance.py` accepts UTF-8 JSONL with one query per record:

```json
{"query_id":"q-001","language":"en","split":"test","relevant":{"doc-17":3,"doc-22":1},"ranked":["doc-17","doc-04","doc-22"]}
```

- `language`: BCP 47-style language tag, preferably including region/script where useful.
- `split`: `train`, `validation` or `test`; query IDs must be unique across the file.
- `relevant`: human-assigned graded relevance from 0 (not relevant) to 3 (highly relevant).
- `ranked`: unique document IDs in the system's returned order.

Run from `services/api` with `PYTHONPATH=.`:

```bash
python -m evaluation.multilingual_relevance path/to/labels.jsonl --split test --k 10
```

The report includes per-language Recall@k, MRR and graded nDCG@k plus an unweighted macro-average across represented languages. Dataset owners should record annotator instructions, native-speaker review, adjudication, query provenance and document snapshot/version. Keep query and near-duplicate leakage out of the held-out test split. Do not publish language quality claims from synthetic fixtures or a small convenience sample.

### Evaluating exported ORIOM7 search runs

The evaluator can consume actual search output exported as JSONL, joined by the same stable `query_id` used in the labelled corpus. Each line may contain either `ranked` (an ordered array of document IDs) or the API response's `results` array (each result must contain an `id`). Query IDs must match the selected labelled split exactly; missing, extra or duplicate IDs are rejected.

Export one result per query, for example:

```json
{"query_id":"q-001","results":[{"id":"doc-17"},{"id":"doc-04"},{"id":"doc-22"}]}
```

Then run from `services/api`:

```bash
PYTHONPATH=. python -m evaluation.multilingual_relevance path/to/labels.jsonl --split test --k 10 --runs-file path/to/search-runs.jsonl
```

The API's `results[].id` is the document identifier expected by the evaluator. Preserve the exact IDs and query text/parameters used for each run, and record the index snapshot, provider/model configuration and timestamp alongside the export. This adapter does not execute searches or create labels; it evaluates only the supplied run export against human-assigned relevance.

### Repeatable HTTP benchmark runner

The runner at `services/api/evaluation/search_benchmark.py` executes a JSONL query set against a running ORIOM7 API. Each input line contains a unique `query_id`, a `query`, and optional `language` and `sources` fields:

```json
{"query_id":"q-001","query":"grid battery storage","language":"en","sources":["oriom7_index"]}
```

Start the API using the normal project configuration, then from `services/api` run:

```bash
PYTHONPATH=. python -m evaluation.search_benchmark queries.jsonl --base-url http://127.0.0.1:8000 --limit 10 --output search-runs.jsonl --summary benchmark-summary.json
```

Authentication is not bypassed. Set `ORIOM7_BENCHMARK_BEARER_TOKEN` for a deployment whose auth middleware accepts bearer tokens, or set `ORIOM7_BENCHMARK_DEV_USER` only in a development environment where `ORIOM7_ALLOW_DEV_USER_HEADER=true` is deliberately enabled. Never put credentials in the query dataset or committed files.

The run export is compatible with the relevance evaluator's `--runs-file` option. It records ranked document IDs, response status, provider failure/unavailability lists and request latency. The summary reports successful/failed requests, partial searches, mean/median/p95 latency. HTTP errors are recorded per query so the remaining batch continues. This runner does not estimate provider cost; reliable cost comparisons require provider billing/usage telemetry and a consistent accounting window. For fair provider comparisons, use identical query sets, index snapshots, limits and source configuration, and retain the configuration alongside each run.
