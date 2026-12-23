# ORIOM7 Prompt Evaluation API

## Endpoints

- `POST /v1/prompt-evaluation/run` evaluates a prompt against 1–10 test cases using explicitly configured model providers.
- `POST /v1/prompt-evaluation/compare` runs two prompt variants against the same cases and configured providers.

Both routes require an authenticated ORIOM7 identity and the operator token in `X-ORIOM7-INGESTION-TOKEN`. They do not expose model credentials or tool execution.

## Evaluation design

- Runs each test case separately against each selected provider/model.
- Returns outputs, latency, token usage and provider-reported estimated cost when available.
- Returns deterministic descriptive metrics: word/character/sentence counts, prompt-term overlap, refusal marker and citation marker.
- Does not claim factual correctness, instruction-following quality, safety, robustness or overall prompt quality.
- Does not automatically rank or approve prompts.

## Security

The prompt under test and test cases are wrapped as untrusted data. No external tools are exposed to the model in this harness. This is a defence-in-depth measure, not a guarantee against all model/provider behaviours. Do not submit secrets or personal data as test content.

## Cost and rate control

Each run can make up to 8 providers × 10 test cases requests. Use small test sets and monitor provider billing. There is no persistent result store in this initial implementation. A later phase can add quota enforcement, evaluation job persistence and scheduled benchmarks.

## Validation

Run unit tests and live provider smoke tests with explicitly configured test credentials before enabling in production.
