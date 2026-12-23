# ARR Growth Engine — Architecture

## 1. Logical architecture

```text
ORIOM7 AI OS
  |
  +-- Identity / Organisations / Workspaces
  +-- API Platform / OAuth / Developer Console
  +-- Usage Metering / Billing
  |
  +-- ARR Growth Engine
        |
        +-- Strategy & Market Intelligence
        +-- ICP / Segmentation / Account Intelligence
        +-- Campaign & Experiment Orchestration
        +-- CRM / Pipeline / Forecasting
        +-- Product-led Growth & Activation
        +-- Pricing / Packaging / Monetisation
        +-- Customer Success / Retention / Expansion
        +-- Partner & Ecosystem Management
        +-- ARR Analytics / Scenario Planning
        +-- Agent Orchestration / Approval Queue
        |
        +-- Connectors and event ingestion
        +-- Metric definitions and audit trail
        +-- Executive dashboards and reports
```

## 2. Core bounded contexts

### Strategy
Stores company goals, target segments, value propositions, positioning hypotheses, competitive intelligence and stage-specific growth plans.

### Revenue intelligence
Stores accounts, contacts, buying committees, qualification evidence, opportunities, pipeline stages, deal values, close dates and loss reasons.

### Growth experiments
Stores hypotheses, target cohorts, channels, budgets, creative variants, experiment windows, leading indicators, outcomes and decision records.

### Product growth
Tracks acquisition source, signup, activation events, time-to-value, usage depth, feature adoption, conversion and expansion triggers.

### Customer lifecycle
Tracks onboarding milestones, support signals, account health, renewal dates, churn risks, expansion opportunities and customer outcomes.

### Revenue ledger and metrics
Separates contracted recurring revenue, recognised revenue, one-time fees, usage revenue, bookings, cash collections and pipeline. ARR must not be conflated with GMV, total contract value, bookings or annualised one-off revenue.

### Agent control plane
Provides role-scoped agents, tool permissions, approval gates, execution logs, prompt/version lineage, and rollback or cancellation controls.

## 3. Initial data entities

- organisations
- growth_plans
- strategic_targets
- market_segments
- icp_profiles
- target_accounts
- contacts
- buying_committees
- campaigns
- channels
- experiments
- leads
- opportunities
- pipeline_stage_history
- products
- plans
- price_versions
- subscriptions
- subscription_items
- invoices
- payments
- usage_events
- customer_accounts
- onboarding_milestones
- health_snapshots
- renewals
- churn_events
- expansion_events
- partners
- referrals
- metric_definitions
- metric_snapshots
- forecast_scenarios
- agent_runs
- approval_requests
- audit_events

All tenant-owned records must carry an organisation/workspace boundary and enforce server-side authorisation. PII and commercial data require retention, access and deletion policies.

## 4. Integration strategy

Reuse existing ORIOM7 services rather than creating parallel identity or billing systems:

- Enterprise organisations/workspaces for tenancy and roles.
- API key and OAuth infrastructure for service access.
- Usage ledger for metered product consumption, with explicit event semantics.
- Existing billing service for subscription checkout and plan status, after its lifecycle limitations are addressed.
- Developer Console for API credentials and webhook configuration.

Do not treat the existing webhook endpoint registry as an operational delivery system until dispatch, retry, delivery logging and SSRF-safe egress are implemented.

## 5. Event model

Proposed domain events include:

- lead.created
- lead.qualified
- opportunity.created
- opportunity.stage_changed
- opportunity.won
- opportunity.lost
- user.signed_up
- user.activated
- trial.started
- subscription.started
- subscription.changed
- invoice.paid
- invoice.payment_failed
- usage.recorded
- renewal.upcoming
- customer.at_risk
- subscription.churned
- expansion.closed
- experiment.completed

Events must be idempotent, timestamped, tenant-scoped and traceable to their source. Financial events require reconciliation against the billing/payment system of record.

## 6. Agent roles

- Market Research Agent: evidence-backed market and competitor research.
- ICP Analyst: segment scoring and account prioritisation.
- Positioning Agent: messaging hypotheses and objection handling.
- Campaign Planner: channel plans, budgets and experiments.
- SDR Copilot: research, draft outreach and qualification summaries.
- Sales Analyst: pipeline hygiene, next-step recommendations and forecast risks.
- PLG Analyst: activation and conversion funnel diagnostics.
- Pricing Analyst: packaging and price-test analysis.
- Customer Success Agent: onboarding, health and renewal preparation.
- Revenue Analyst: ARR bridge, cohort, CAC payback and forecast scenarios.
- Executive Briefing Agent: board-ready reporting with data lineage.

Agents must not autonomously send bulk outreach, alter prices, issue refunds, commit spend, change customer subscriptions or make binding financial commitments. Require explicit human approval for consequential external actions.

## 7. Security and governance

- Enforce organisation and workspace isolation at every query and write.
- Apply least-privilege scopes to API and OAuth access.
- Store credentials as hashes or in a managed secret store; never log plaintext secrets.
- Validate and rate-limit connector webhooks; verify signatures and deduplicate events.
- Apply SSRF protections to outbound webhook delivery and URL fetches.
- Record agent inputs, tool calls, approvals and outcomes without unnecessarily retaining sensitive payloads.
- Treat customer-provided content and retrieved web content as untrusted input.
- Use consent, lawful basis, retention and deletion controls for personal data.
- Keep financial actuals immutable or correction-ledger based; never silently overwrite history.

## 8. Non-goals for the foundation milestone

This specification does not claim a functioning CRM, live marketing automation, real-time revenue forecasting, Stripe reconciliation, or autonomous sales execution. Those require separate implementation and testing.
