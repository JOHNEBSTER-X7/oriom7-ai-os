# ORIOM7 Model Provider Configuration

## Provider architecture

ORIOM7 uses a provider-neutral adapter contract and the Responses API format. The initial hosted adapters are:

- OpenAI: `https://api.openai.com/v1/responses`
- DeepSeek: `https://api.deepseek.com/responses`

DeepSeek documents an OpenAI Responses-compatible endpoint. Both adapters normalize the response text, model identifier and token usage into ORIOM7's internal result contract. Provider-specific features remain behind the adapter boundary.

Official references:
- OpenAI Responses API and migration guidance: https://platform.openai.com/docs/guides/migrate-to-responses
- DeepSeek Responses API: https://api-docs.deepseek.com/api/create-response/
- DeepSeek Responses API guide: https://api-docs.deepseek.com/guides/responses_api/

## Environment configuration

Set these variables in the deployment secret manager or local untracked environment file. Never commit API keys.

| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` | OpenAI secret |
| `ORIOM7_OPENAI_MODEL` | Explicit OpenAI model ID |
| `ORIOM7_OPENAI_BASE_URL` | Optional OpenAI-compatible base URL; defaults to OpenAI API |
| `DEEPSEEK_API_KEY` | DeepSeek secret |
| `ORIOM7_DEEPSEEK_MODEL` | Explicit DeepSeek model ID |
| `ORIOM7_DEEPSEEK_BASE_URL` | Optional DeepSeek base URL |
| `ORIOM7_MODEL_PRIMARY` | Preferred provider; defaults to `openai` |
| `ORIOM7_MODEL_FALLBACK` | Secondary provider; defaults to `deepseek` |
| `ORIOM7_OPENAI_INPUT_USD_PER_MILLION` | Optional configured input-token price |
| `ORIOM7_OPENAI_OUTPUT_USD_PER_MILLION` | Optional configured output-token price |
| `ORIOM7_DEEPSEEK_INPUT_USD_PER_MILLION` | Optional configured input-token price |
| `ORIOM7_DEEPSEEK_OUTPUT_USD_PER_MILLION` | Optional configured output-token price |

A provider is registered only when both its API key and explicit model ID are configured. ORIOM7 does not assume a model name or silently choose one. Configure model-specific prices from the provider's current pricing page; estimates remain unavailable when rates are omitted.

## Runtime behaviour

- The primary provider is attempted first, then the configured fallback.
- Network, HTTP, malformed-response and empty-response failures are treated as provider failures.
- The request payload and user prompt are not written to application logs.
- Logs record provider, model, latency, token usage, estimated cost when configured, and whether fallback was used.
- API keys are only read from server environment variables.
- The current endpoint uses non-streaming responses and requests `store: false`.
- Conversation persistence, streaming, retrieval grounding, source validation and provider-specific tool execution are not implemented in this slice.

## API

Authenticated endpoint: `POST /v1/assistant/responses`

Example request:

```json
{
  "input": "Explain hybrid search in simple terms.",
  "mode": "education",
  "max_output_tokens": 1200
}
```

The response includes the generated text, provider/model metadata, token usage and the active accessibility presentation directives. It currently returns `grounding.status = not_connected` and an empty source list. This is deliberate: the model must not imply that independent search or citation verification has occurred.

## Local verification

From `services/api`:

```bash
pip install -r requirements.txt -r requirements-dev.txt
PYTHONPATH=. pytest -q
```

Tests use fake providers; they do not require paid provider credentials or make external API calls.


## Additional OpenAI-compatible providers

The adapter registry now supports opt-in compatible endpoints for Mistral, Groq, Together AI, Fireworks AI, OpenRouter, Perplexity, NVIDIA NIM and local Ollama. These services are not automatically activated: add provider IDs to `ORIOM7_COMPATIBLE_PROVIDERS`, then configure an explicit model ID and credentials. Ollama is treated as a local endpoint and does not require an API key.

Example:

```env
ORIOM7_COMPATIBLE_PROVIDERS=groq,together,openrouter,ollama
ORIOM7_GROQ_API_KEY=
ORIOM7_GROQ_MODEL=
ORIOM7_TOGETHER_API_KEY=
ORIOM7_TOGETHER_MODEL=
ORIOM7_OPENROUTER_API_KEY=
ORIOM7_OPENROUTER_MODEL=
ORIOM7_OLLAMA_MODEL=
ORIOM7_OLLAMA_BASE_URL=http://localhost:11434/v1
```

For each provider, the optional variables are `ORIOM7_<PROVIDER>_BASE_URL`, `ORIOM7_<PROVIDER>_INPUT_USD_PER_MILLION` and `ORIOM7_<PROVIDER>_OUTPUT_USD_PER_MILLION`. These providers use a dedicated OpenAI Chat Completions-compatible adapter, while OpenAI and DeepSeek retain the Responses API adapter. Provider-specific extensions (for example tool calling, multimodal payloads and provider metadata) are not assumed to be portable. The configured model ID is never guessed.

## Providers not yet integrated

Anthropic Claude, Google Gemini, Amazon Bedrock, Azure AI Foundry, Hugging Face Inference, and other non-compatible APIs require dedicated provider adapters, authentication handling and provider-specific response normalization. Listing a vendor in a roadmap is not evidence of an implemented or connected integration. No API credentials are supplied or activated by this repository change.
