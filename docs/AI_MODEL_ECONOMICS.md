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

## Limitations / next integrations
This foundation does not yet call provider APIs, ingest provider billing exports, discover models dynamically, reconcile invoices, apply rate cards, or calculate customer-level AI gross margin. Those require provider-specific adapters, credential management, pricing snapshots and usage attribution. Tests are authored but must be executed in CI before deployment. Migration 025 must be applied after migrations 011–024.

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
Anthropic Messages and Gemini native adapters, AWS Bedrock and Vertex native adapters, provider model discovery, automated invoice import/reconciliation, provider health probes, dynamic quality/cost/latency routing, per-customer workload attribution, live FX and billing currency conversion, and production-grade credential vault integration remain separate work items. The generic compatible adapter must not be assumed to support provider-specific features such as tool calling, image input, structured output or streaming.
