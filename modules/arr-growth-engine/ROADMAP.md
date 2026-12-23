# ARR Growth Engine — Delivery Roadmap

## Milestone 0 — Foundation (this branch)
- Product thesis and stage-aware GTM playbook.
- Logical architecture and integration boundaries.
- ARR definitions and scenario model.
- Delivery roadmap and explicit implementation status.

## Milestone 1 — Data and metric foundation
- Inspect existing ORIOM7 schema, tenancy, billing and usage ledger.
- Define migration ownership and event contracts.
- Add tenant-scoped GTM entities and metric definitions.
- Add immutable event ingestion and idempotency.
- Add ARR bridge calculations with unit tests.
- Add seeded synthetic fixtures, visibly labelled.

Acceptance:
- Tenant isolation tests pass.
- ARR bridge reconciles against fixtures.
- ARR excludes one-time and uncontracted amounts.
- Actual, estimated and simulated values are clearly distinguished.

## Milestone 2 — GTM workspace
- ICP and segment workspace.
- Account and opportunity pipeline.
- Campaign and experiment register.
- Discovery, pilot and proof-of-value tracking.
- Weekly operating review.

Acceptance:
- End-to-end record creation and audit history.
- Role-based access checks.
- Funnel metrics reproducible from source records.

## Milestone 3 — Revenue intelligence
- Subscription and contract ingestion.
- ARR/MRR bridge and cohort analytics.
- CAC and channel attribution.
- GRR, NRR, churn and expansion analysis.
- Downside/base/upside forecasting.

Acceptance:
- Reconciliation against billing source.
- Explicit metric policy and source lineage.
- Tests for cancellations, amendments, discounts, FX and usage commitments.

## Milestone 4 — Agentic GTM workflows
- Research and ICP analyst agents.
- Campaign and sales copilot.
- PLG and customer-success agents.
- Forecast analyst and executive briefing.
- Approval queue, scopes and audit events.

Acceptance:
- No unauthorised external actions.
- Human approval for outreach, spend, pricing and contract changes.
- Prompt injection and untrusted-data tests.
- Tool permission and tenant-boundary tests.

## Milestone 5 — Integrations
Prioritise based on customer demand and commercial value:
- CRM systems.
- Billing and payment providers.
- Product analytics.
- Marketing automation.
- Customer support and success.
- Data warehouse and BI.
- Partner and marketplace ecosystems.

Acceptance:
- Signed webhooks, replay protection, retry policy and dead-letter handling.
- Secret rotation and least-privilege scopes.
- Connector health monitoring and data reconciliation.

## Milestone 6 — Production hardening
- Security review and privacy assessment.
- Load, reliability and performance tests.
- Observability, alerting and incident runbooks.
- Backup, restore and disaster recovery.
- Billing reconciliation and financial controls.
- Documentation and operator training.

No milestone is considered complete until code, tests, migrations, deployment and operational evidence are independently verified.
