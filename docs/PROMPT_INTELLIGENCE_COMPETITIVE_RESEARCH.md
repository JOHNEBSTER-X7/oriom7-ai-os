# Prompt Intelligence — Competitive Research Framework

**Status:** Initial research framework; findings require ongoing dated verification.

## Competitor categories

| Category | Examples | What to investigate |
|---|---|---|
| Model-native assistants | ChatGPT, Claude, Gemini, DeepSeek, Copilot, Perplexity | Saved instructions, projects/spaces, agents, prompt management, evaluation and export |
| Prompt libraries and marketplaces | AIPRM, FlowGPT, PromptBase, prompts.chat | Discovery, quality controls, licensing, creator economics, portability |
| Developer prompt tooling | Provider prompt tools, Promptfoo and comparable evaluation tools | Versioning, experiments, testing, tracing, deployment and governance |
| Agent/workflow platforms | Major agent builders and orchestration frameworks | Tool execution, approvals, observability, portability and safety |

## Research rules

1. Date every finding and link to an official product page, documentation page or reproducible test.
2. Separate native product capabilities from third-party integrations.
3. Distinguish unavailable, undocumented and merely untested features.
4. Do not infer that a feature is absent because it is not visible in a marketing page.
5. Test free and paid tiers separately where possible.
6. Record region, plan, model/version, test date and evidence.
7. Avoid competitor marketing claims that cannot be independently substantiated.

## Capability comparison template

For each competitor, score 0–5 and attach evidence:

- Cross-model portability and semantic preservation.
- Prompt creation and structured variables.
- Prompt search and discovery.
- Version history, diff and rollback.
- Automated evaluation and regression testing.
- Side-by-side model benchmarking.
- Cost, latency and quality measurement.
- Prompt provenance and licence metadata.
- Private team libraries and access controls.
- Data privacy, retention and BYOK.
- Agent/workflow composition and human approvals.
- API/SDK and deployment integration.
- Multilingual quality and accessibility.
- Export, interoperability and open formats.
- Creator monetisation and marketplace protections.

A score of 0 means verified absent in the tested scope; 1 means very limited; 2 means basic; 3 means capable; 4 means advanced; 5 means leading. Use N/E (not evaluated) where evidence is insufficient.

## Initial differentiation hypotheses

The opportunity is not to claim that ChatGPT, Claude or DeepSeek have no prompt capabilities. They each provide model or product-specific ways to guide and reuse instructions, and their API documentation describes prompt engineering and caching. The potential ORIOM7 advantage is to unify the complete lifecycle across providers:

1. Author once, manage model-specific variants.
2. Evaluate the same test set across providers.
3. Preserve provenance, licences and reproducibility.
4. Gate releases on regression and policy tests.
5. Combine prompt retrieval with ORIOM7 evidence and knowledge graph.
6. Provide private, accessible and multilingual workflows.
7. Deploy approved prompts through an API and agent runtime.

## Primary evidence starting points

- OpenAI prompting and prompt engineering documentation: https://developers.openai.com/api/docs/guides/prompting
- OpenAI model optimisation and evaluation guidance: https://developers.openai.com/api/docs/guides/model-optimization
- Anthropic prompt caching documentation: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- AIPRM: https://www.aiprm.com/
- prompts.chat: https://prompts.chat/
- PromptBase: https://promptbase.com/
- FlowGPT: https://flowgpt.com/

This document is a research plan, not a completed independent competitor audit.
