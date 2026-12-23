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
