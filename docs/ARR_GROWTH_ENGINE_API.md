# ARR Growth Engine API

These endpoints are part of the ORIOM7 API and require an authenticated ORIOM7 subject plus active membership in the requested organisation. They require migration 022.

## Segments

- `POST /v1/growth/organisations/{org_id}/segments`
- `GET /v1/growth/organisations/{org_id}/segments`

Segment creation accepts `name`, `description`, and `icp_score` (0–100).

## Opportunities

- `POST /v1/growth/organisations/{org_id}/opportunities`
- `GET /v1/growth/organisations/{org_id}/opportunities?stage=qualified`

Opportunity stages: discovery, qualified, pilot, proposal, negotiation, closed_won, closed_lost. Amounts are annual contract value in minor currency units and are pipeline data, not ARR.

## ARR movements

- `POST /v1/growth/organisations/{org_id}/arr/movements`
- `GET /v1/growth/organisations/{org_id}/arr/bridge?start_date=2026-01-01&end_date=2026-12-31&currency=USD`

ARR movement event types: new, expansion, contraction, churn, correction. Amounts are positive minor currency units; event type determines bridge sign. Source references are unique per organisation for idempotent ingestion. The movement ledger is append-only through this API.

The bridge endpoint returns net ARR movement for the selected period. It does not infer opening or closing ARR. Multiple currencies must be queried separately. Corrections are included as positive signed adjustments in this first version; negative corrections are not supported and should be represented by a correction policy in a future migration.

## Overview

- `GET /v1/growth/organisations/{org_id}/overview`

Returns segment count, open pipeline ACV and weighted pipeline ACV, plus ARR movement activity. Pipeline and ARR are deliberately separated.

## Important limitations

- Apply migration 022 before using these endpoints.
- The endpoints rely on existing organisation membership and authentication from ORIOM7 enterprise services.
- This milestone does not reconcile ARR movements to Stripe subscriptions, contracts, invoices or cash collections.
- This is not yet a full forecast, CAC/LTV, cohort, retention or revenue-recognition engine.
- Do not treat pipeline ACV, weighted pipeline or recorded movement as closing ARR.
- No production deployment or migration application is performed by this change.
