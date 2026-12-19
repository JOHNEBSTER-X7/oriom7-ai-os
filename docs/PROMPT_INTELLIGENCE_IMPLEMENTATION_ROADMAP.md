# ORIOM7 Prompt Intelligence — Implementation Roadmap

## Phase 0 — Discovery and architecture alignment

- Map the existing Next.js routes, FastAPI routers, database migrations, authentication and provider adapters.
- Confirm tenancy, identity and authorisation model.
- Inventory current model integrations and provider terms.
- Complete a dated competitor capability matrix with evidence.
- Agree the prompt asset schema and licensing policy.

**Exit criteria:** architecture decision record, data model review, security threat model and approved MVP scope.

## Phase 1 — Prompt Library foundation

- Add prompt asset and version records.
- Add taxonomy, tags, search filters and visibility controls.
- Support private, workspace and public prompt records.
- Add provenance, author, licence and moderation status.
- Add create, edit, clone, archive and export workflows.
- Integrate permitted prompt records into ORIOM7 search.

**Exit criteria:** authenticated CRUD, tenant-isolation tests, audit events and licence-aware retrieval.

## Phase 2 — Prompt Studio and compatibility

- Structured message editor and typed variable definitions.
- Input validation and output-schema support.
- Provider/model capability registry.
- Model-specific rendering adapters.
- Prompt transformation preview with semantic-change warnings.
- BYOK/managed credential handling and usage limits.

**Exit criteria:** supported provider adapters pass contract tests; secrets are server-side only.

## Phase 3 — Evaluation Lab

- Test case and dataset management.
- Deterministic checks for structure, required fields and policy constraints.
- Rubric-based model evaluation with documented evaluator limitations.
- Side-by-side provider runs.
- Human review and adjudication.
- Cost, latency, token and reliability telemetry.

**Exit criteria:** repeatable evaluation reports with model/version, parameters, dataset and timestamp.

## Phase 4 — Versioning and release governance

- Immutable prompt versions and diffs.
- Draft, review, approved and deprecated states.
- Regression gates and rollback.
- Workspace roles and audit trail.
- Exportable prompt bundles and API version pinning.

**Exit criteria:** no production prompt changes without version, tests and authorised release.

## Phase 5 — Agent and workflow integration

- Compose prompts with ORIOM7 retrieval, tools and agents.
- Sandboxed tool execution.
- Human checkpoints for consequential actions.
- Run history, retries, quotas and spend ceilings.
- Reuse existing autonomous research worker where appropriate.

**Exit criteria:** threat-model review, tool permission tests and end-to-end auditability.

## Phase 6 — Marketplace and ecosystem

- Creator profiles and verified provenance.
- Licence catalogue and commercial permissions.
- Moderation, reporting and dispute handling.
- Optional payments and revenue share.
- Public API, SDKs and integration catalogue.

**Exit criteria:** legal review, rights verification, fraud controls and creator terms.

## MVP recommendation

Start with Phases 0–3 as the first product milestone. Do not launch a marketplace before provenance, licensing, moderation and creator rights are operational. Do not claim cross-model superiority before the evaluation harness produces reproducible evidence.

## Delivery discipline

- Work on a feature branch and use pull requests.
- Follow existing ORIOM7 migration and test conventions.
- Do not rewrite or replace existing search, graph, accessibility or agent subsystems.
- Add tests for tenancy, permissions, prompt injection, secret redaction, licence filtering and provider failures.
- Keep credentials, real customer prompts and private evaluation data out of Git.
