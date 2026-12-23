# ORIOM7 AI Model Economics

## Purpose
Track model-provider usage, cost, reliability and latency by organisation, provider, model and workload. The catalogue deliberately distinguishes model owners from inference hosts, cloud marketplaces, gateways, self-hosted runtimes and specialist multimodal providers.

## Provider catalogue
The initial catalogue is maintained in `services/api/ai_model_economics.py`. It includes major model owners (OpenAI, Anthropic, Google, Mistral, Cohere, xAI, DeepSeek, Meta, NVIDIA, Alibaba/Qwen, Moonshot/Kimi, Z.AI/GLM, MiniMax, Baidu, ByteDance, Tencent, AI21 and others); cloud marketplaces (AWS Bedrock, Azure AI Foundry, Azure OpenAI, Google Vertex); inference hosts (Together AI, Fireworks, Groq, Cerebras, DeepInfra, Replicate, fal.ai, Baseten, Novita, Nebius, Parasail, FriendliAI, Modal, RunPod, Vast.ai, Cloudflare Workers AI and NVIDIA NIM); gateways (OpenRouter, Vercel AI Gateway, Portkey, LiteLLM, LangDB, Hugging Face); self-hosted runtimes (Ollama, vLLM, SGLang, llama.cpp, LocalAI, LM Studio); and specialist providers for speech, image, video, search, embeddings and memory.

The catalogue is a discovery index, not a representation that every provider has a public API, is available in every geography, or supports every model and modality. Verify current provider documentation, terms, data residency, pricing and service availability before enabling a production integration.

## API
- `GET /v1/ai-economics/catalogue`: list the provider catalogue.
- `GET /v1/ai-economics/organisations/{org_id}/providers`: list enabled tenant providers.
- `POST /v1/ai-economics/organisations/{org_id}/providers`: enable a provider for tracking.
- `POST /v1/ai-economics/organisations/{org_id}/usage`: append usage and cost record.
- `GET /v1/ai-economics/organisations/{org_id}/summary`: aggregate costs, tokens, success and latency by model.

API key scopes: `ai-economics:read` and `ai-economics:write`.

## Data and cost integrity
- Monetary values are stored as integer micro-USD to avoid floating-point rounding.
- Cost source distinguishes estimated, provider-reported, invoice-imported and manually entered values.
- No live provider price is inferred. Cost per token requires a dated, verified rate card or provider invoice.
- Usage records include text tokens, cached input tokens, image units, audio seconds and video seconds.
- Provider credentials are not stored by this module; use secret management/environment configuration for integrations.
- Provider owner and inference host are separate concepts. Record the platform actually billing for inference.
- Do not combine currencies without an explicit FX rate, timestamp and conversion provenance.

## Pricing and invoice APIs
- `POST /v1/ai-economics/organisations/{org_id}/rate-cards`: add a dated, sourced model rate card.
- `GET /v1/ai-economics/organisations/{org_id}/rate-cards`: list rate-card snapshots.
- `POST /v1/ai-economics/organisations/{org_id}/invoices/import`: import an invoice and its line items as structured JSON.
- `GET /v1/ai-economics/organisations/{org_id}/invoices`: list imported invoices and line reconciliation counts.
- `POST /v1/ai-economics/organisations/{org_id}/invoices/{invoice_id}/reconcile`: reconcile eligible USD invoice lines against the model usage ledger.

Rate cards are not scraped automatically. Each record requires a source label, effective date and optional source URL/verification timestamp. Assistant usage accounting can use a matching active USD rate card when the provider adapter did not return a priced estimate. The rate card cost formula is input tokens × input USD per million / 1,000,000 plus output tokens × output USD per million / 1,000,000.

Invoice imports are structured JSON, not yet native CSV/PDF parsing or direct provider billing API ingestion. Reconciliation only matches USD lines that include a model identifier and invoice period. It compares invoice line amounts against recorded usage costs with one-cent tolerance. Non-USD lines remain variance pending an explicit FX conversion layer. This is a first-pass reconciliation aid, not accounting-grade invoice approval.

## Native provider integrations
Native adapters are included for Anthropic Messages, Google Gemini generateContent, AWS Bedrock Converse (Claude model requests) and Google Vertex AI Gemini using Google Application Default Credentials. They are opt-in and require explicit model identifiers.

Set `ORIOM7_NATIVE_PROVIDERS` to a comma-separated list, for example:
`ORIOM7_NATIVE_PROVIDERS=anthropic,google_ai,aws_bedrock,google_vertex`.

Anthropic:
- `ANTHROPIC_API_KEY`
- `ORIOM7_ANTHROPIC_MODEL`
- Optional `ORIOM7_ANTHROPIC_BASE_URL`
- Optional input/output USD-per-million environment rates.

Google Gemini Developer API:
- `GOOGLE_API_KEY`
- `ORIOM7_GOOGLE_AI_MODEL`
- Optional `ORIOM7_GOOGLE_AI_BASE_URL`
- Optional input/output USD-per-million environment rates.

AWS Bedrock:
- `ORIOM7_AWS_BEDROCK_MODEL`
- `AWS_REGION` and AWS SDK credential chain (IAM role or supported credential provider).
- Optional input/output USD-per-million environment rates.
- The adapter currently uses the Bedrock Converse API and is intended for compatible Claude models; model-specific support must be verified.

Google Vertex AI:
- `ORIOM7_GOOGLE_VERTEX_MODEL`
- `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`
- Google Application Default Credentials with Vertex AI permissions.
- Optional input/output USD-per-million environment rates.

Aliases `gemini`, `bedrock` and `vertex` are accepted in the native provider allowlist and normalised to catalogue keys `google_ai`, `aws_bedrock` and `google_vertex`. Provider identifiers in the usage ledger use catalogue keys.

## Limitations / next integrations
Provider-specific native request adapters are implemented for the four integrations above, but no live provider connectivity has been verified. Provider model discovery, automatic pricing scraping, native provider billing API connectors, CSV/PDF invoice parsers, non-USD FX conversion, invoice reconciliation workflows/approvals, provider health probes, dynamic quality/cost/latency routing, per-customer workload attribution and a production credential vault remain outstanding. Migration 026 follows migrations 011–025. Tests are authored but have not been executed in CI; no migration or production deployment is claimed.

## Provider orchestration configuration

The existing provider-neutral orchestration supports OpenAI and DeepSeek using their configured adapters, plus opt-in OpenAI-compatible Chat Completions endpoints. Supported compatible keys include `mistral`, `groq`, `together_ai`, `fireworks_ai`, `openrouter`, `perplexity`, `nvidia_nim`, `ollama`, `deepinfra`, `cerebras` and `novita_ai`.

Set `ORIOM7_COMPATIBLE_PROVIDERS` to a comma-separated allowlist, then configure for each provider:
- `ORIOM7_<PROVIDER>_API_KEY` (Ollama may use local placeholder `local`)
- `ORIOM7_<PROVIDER>_MODEL`
- Optional `ORIOM7_<PROVIDER>_BASE_URL`
- Optional `ORIOM7_<PROVIDER>_INPUT_USD_PER_MILLION`
- Optional `ORIOM7_<PROVIDER>_OUTPUT_USD_PER_MILLION`

For example, `ORIOM7_COMPATIBLE_PROVIDERS=groq,together_ai,mistral`. Existing primary/fallback selection remains controlled by `ORIOM7_MODEL_PRIMARY` and `ORIOM7_MODEL_FALLBACK`. Only explicitly configured providers with a model identifier are loaded. Do not put provider secrets in source control.

The assistant endpoint now attempts to append usage and latency to the organisation ledger when the request carries a tenant organisation context from API-key authentication. Cookie-authenticated requests are not assigned to an organisation by guesswork. Ledger failures are logged and do not fail an otherwise successful assistant response. If provider rate cards are not configured, the recorded cost is zero and must be treated as unpriced rather than free inference.

## Not yet implemented
 The generic compatible adapter must not be assumed to support provider-specific features such as tool calling, image input, structured output or streaming.


## Intelligent model routing and cost optimisation

The assistant API accepts optional routing controls on `POST /v1/assistant/responses`:

- `routing_profile`: `economy`, `balanced` (default), `quality`, or `low_latency`.
- `max_cost_usd`: optional per-request estimated USD cap. When supplied, providers without configured input and output rates are excluded because their cost cannot be bounded.
- `privacy_tier`: `standard` (default) or `restricted`. Restricted requests are routed only to providers explicitly marked as private deployments.
- The existing assistant `mode` (chat, research, coding, business, education) contributes to a coarse task-complexity estimate.

Provider routing metadata is configured per provider using:
- `ORIOM7_<PROVIDER>_QUALITY_TIER= economy|standard|premium`
- `ORIOM7_<PROVIDER>_LATENCY_CLASS= fast|standard|slow`
- `ORIOM7_<PROVIDER>_PRIVATE_DEPLOYMENT=true|false`

The router ranks configured providers using the requested profile, available rate-card metadata, configured quality/latency labels, task mode and privacy/budget constraints. It attempts eligible providers in ranked order and falls back after provider unavailability. It does not currently benchmark providers live, validate quality scores, infer actual regional data residency, or guarantee latency/accuracy. Operators must only mark a provider private when its deployment, contract, retention settings and data path have been verified.

The API response includes the routing profile, budget cap, privacy tier, eligible provider order, selected provider and fallback indicator. Migration 027 adds routing policy, fallback and budget fields to the AI usage ledger. Budget enforcement is an estimate based on configured token rates and approximate input token count; it is not a hard guarantee against provider-side charges, taxes, retries or tokenisation variance.
