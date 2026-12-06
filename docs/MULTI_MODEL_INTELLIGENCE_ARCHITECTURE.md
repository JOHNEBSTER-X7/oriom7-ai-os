# ORIOM7 Multi-Model Intelligence Architecture — Milestone 10

## Purpose
A provider-independent control plane for model discovery, task routing policy and deliberate collaboration. It complements (does not replace) the existing OpenAI Responses, Anthropic Messages and DeepSeek-compatible adapters.

## Provider readiness
- **Supported adapters already present:** OpenAI, Anthropic Claude and DeepSeek. A provider is executable only when its server-side credentials and explicit model ID are configured.
- **Planned, not connected by this milestone:** Google Gemini, Alibaba Qwen, Mistral, Cohere, Meta Llama and Microsoft Phi. Their catalogue entries describe intended evaluation areas, not working integrations or verified current capabilities.

## Routing principles
1. Select providers by task intent (general assistant, research, coding, translation, Chinese-market content, independent review or retrieval reranking).
2. Only route to providers that are actually configured at runtime.
3. For sensitive or restricted data, require the caller to provide an explicit provider allowlist. This preview layer does not itself classify data; upstream policy must do so.
4. Collaboration is opt-in and requires at least two configured and explicitly allowed providers. No default multi-model fan-out.
5. No silent cross-provider fallback is introduced by this control plane. Existing orchestrator fallback behaviour remains a separate runtime configuration and must be reviewed for data sensitivity before use.
6. Model agreement is not proof. Preserve disagreements, provenance and source evidence; use independent source checks and human review for consequential decisions.

## API
Authenticated endpoints:
- `GET /v1/intelligence/providers` — catalogue with configured/unconfigured status and configured model IDs; never returns secrets.
- `POST /v1/intelligence/routing/preview` — validates a task, language, privacy classification, allowlist and optional collaboration request. Returns a routing plan only; it does not call models.

Example preview request:
```json
{
  "task": "independent_review",
  "language": "en-GB",
  "privacy": "standard",
  "collaboration": true,
  "allowed_providers": ["openai", "anthropic"],
  "max_models": 2
}
```

## Cost, privacy and operational boundaries
- No new provider credentials, external model calls, paid evaluations or vendor SDKs are introduced.
- No automatic multi-model invocation or prompt fan-out is enabled.
- Provider/model telemetry must not include prompt bodies or sensitive user content. Cost estimates remain unavailable unless current model-specific rates are configured.
- The routing preview is advisory; it is not yet wired into assistant generation, commerce agents or independent-review execution.
- Existing assistant provider selection and independent review remain unchanged.
- Provider capabilities and language quality must be benchmarked before production routing claims are made.

## Next milestones
- Milestone 11: implement provider-specific adapters and health/capability validation for selected vendors.
- Milestone 12: controlled multi-agent collaboration with bounded budgets, evidence comparison and explicit human review.
- Milestone 13: translation and multilingual quality evaluation across ORIOM7 country/language coverage.
- Milestone 14: voice input/output and accessible multimodal interaction.
- Milestone 15: reproducible model benchmarks, latency/cost reporting and regression gates.
- Milestone 16: open-weight and self-hosted deployment options.
