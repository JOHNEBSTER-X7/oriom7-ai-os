# GCAOS Commercial Operations — V1.4

## Scope
V1.4 adds an internal supplier-onboarding checklist, prospect product catalogue, transparent landed-cost estimator and owner-scoped opportunity pipeline.

## Supplier onboarding
Create a review at `POST /v1/commerce/prospects/{prospect_id}/onboarding`. The checklist covers legal identity, registry, beneficial ownership, sanctions/restricted-party screening, export controls, bank-account verification, authority, product compliance, quality/warranty, references and data security. Record a human decision at `POST /v1/commerce/onboarding/{onboarding_id}/decision`.

An internal status of `approved_for_commercial_review` is not legal or regulatory clearance and does not prove legitimacy. Every checklist item is an operator attestation unless separately evidenced. Screening must use current, lawful, jurisdiction-appropriate sources and be reviewed by qualified personnel.

## Product catalogue
Use `POST/GET /v1/commerce/prospects/{prospect_id}/products` to record supplier products, SKU, category, specs, certificates, MOQ, availability and source URL. Claims remain supplier-provided until independently verified.

## Landed-cost estimator
Use `POST /v1/commerce/landed-cost/estimate`. Supply unit price, quantity, freight, insurance, duty, taxes, handling, other costs, source currency and a manually supplied FX conversion rate. Output includes total and per-unit cost in a reporting currency. No live FX, tariff, VAT, customs classification or freight rates are queried. Incoterms, country of origin, HS code, destination, valuation rules and tax treatment can materially change the result.

## Opportunity pipeline
- `POST /v1/commerce/opportunities`
- `GET /v1/commerce/opportunities`
- `POST /v1/commerce/opportunities/{opportunity_id}/stage`

Stages are manually updated and stage changes are recorded with rationale. Pipeline value is indicative, not booked revenue. A stage change does not send messages, accept offers, issue POs or make commitments.

## Controls and production gaps
All records are owner-scoped. No automated outreach, payments, banking verification, sanctions-screening API, customs filing, freight booking or contract execution is implemented. Production requires security review, role-based permissions, independent screening providers, audit-retention policy and full migration/test validation.
