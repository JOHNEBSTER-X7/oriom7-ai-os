# Anthropic Claude integration — ORIOM7

## Decision
Claude is an optional enhancement to ORIOM7's existing multi-model stack. OpenAI and DeepSeek remain supported. No existing provider is removed, and Anthropic is not made a mandatory dependency.

## Implemented in this change
1. Native Anthropic Messages API adapter in `services/api/model_orchestration.py`.
2. Optional provider registration when both `ANTHROPIC_API_KEY` and `ORIOM7_ANTHROPIC_MODEL` are configured.
3. Provider-specific token usage and optional operator-configured cost estimates.
4. Explicit provider selection through `ModelOrchestrator.generate_with_provider`; this path never silently falls back to another vendor.
5. Authenticated `POST /v1/assistant/independent-review` endpoint for a sceptical second opinion across supplier discovery, evidence qualification, supplier matching, commercial operations and buyer intelligence.
6. Repository-level `CLAUDE.md` instructions and a read-only Claude Code reviewer subagent at `.claude/agents/oriom7-independent-reviewer.md`.

## Configuration
Set the following in the backend secret manager. Never commit values to Git:

| Variable | Purpose |
|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API credential |
| `ORIOM7_ANTHROPIC_MODEL` | Explicit Anthropic model identifier |
| `ORIOM7_ANTHROPIC_BASE_URL` | Optional API base URL; defaults to `https://api.anthropic.com` |
| `ORIOM7_ANTHROPIC_INPUT_USD_PER_MILLION` | Optional operator-configured input token rate |
| `ORIOM7_ANTHROPIC_OUTPUT_USD_PER_MILLION` | Optional operator-configured output token rate |

The provider is not registered unless both credential and explicit model ID are present. Claude is appended as an optional fallback after the existing configured providers; existing primary/fallback defaults remain OpenAI/DeepSeek. An operator may set `ORIOM7_MODEL_PRIMARY=anthropic` or `ORIOM7_MODEL_FALLBACK=anthropic` to change routing deliberately.

## Independent review API
`POST /v1/assistant/independent-review` requires the same trusted authenticated-subject middleware as other assistant routes.

Example request:

```json
{
  "workflow": "evidence_qualification",
  "material": "Supplier evidence and assessment to challenge...",
  "initial_assessment": "Initial model or analyst assessment...",
  "source_notes": "Operator-supplied source references and notes...",
  "review_provider": "anthropic",
  "initial_provider": "openai",
  "max_output_tokens": 1600
}
```

The review provider must differ from `initial_provider` when the latter is supplied. The endpoint calls only the explicitly selected provider: it does not fall back to a different vendor. This makes the additional model call visible and intentional, rather than silently doubling every request's cost.

The output challenges unsupported claims, distinguishes supplied evidence from inference, identifies contradictions and missing evidence, and recommends human checks. It is advisory and does not update GCAOS records or approve any action.

## How this enhances milestones 1–6
- **Foundation:** model diversity without vendor lock-in; provider-level usage and failure telemetry.
- **Supplier discovery:** challenge company and product claims against the supplied discovery material; identify gaps before promotion.
- **Evidence qualification:** independently challenge evidence grades, contradictions and unsupported authorisation claims.
- **Demand matching:** critique fit assumptions, specification gaps and weak match rationale.
- **Commercial operations:** review onboarding summaries, product data and landed-cost assumptions; it cannot clear a supplier or certify a landed cost.
- **Buyer intelligence:** challenge demand-signal interpretations and forecast assumptions; it cannot establish buying intent or budget.

The endpoint does not fetch external sources itself. Original evidence must be supplied by the caller and checked by a human.

## Claude Code workflow
The repository includes a root `CLAUDE.md` with architecture and safety constraints and a read-only specialist subagent definition. The subagent can inspect files but has no shell or write tools. These files guide Claude Code when a developer uses it; they do not provision a Claude Code subscription, API access, or an autonomous background agent.

## Deliberately not enabled
- No Anthropic tool execution, computer use, shell access or MCP server permissions are granted to production agents by this change.
- No persistent cross-session memory is created from customer or supplier records.
- No automatic dual-model call is added to every milestone operation.
- No live API call, external search, message dispatch, purchase, payment, freight booking or customs filing is performed.
- No migration or deployment is required for this provider integration.

## Testing
The adapter and independent-review route are covered with fake providers and mocked HTTP responses. Tests do not require an Anthropic key or call Anthropic. Run from `services/api`:

```bash
PYTHONPATH=. pytest -q
```

Do not report tests as passing unless that command has actually been run in the target environment.

## Procurement intelligence review — Milestone 8
The explicit independent-review endpoint also supports `workflow: "procurement_intelligence"`. Claude can challenge supplied tender descriptions, publication/deadline details, source freshness, amendments, eligibility claims, mandatory specifications and award-criteria gaps. It must distinguish operator-supplied facts from assumptions and cannot declare a tender current without a recent primary-source check. It does not submit bids, make award decisions or update procurement records. Each invocation remains a separately billed, explicit provider call.
