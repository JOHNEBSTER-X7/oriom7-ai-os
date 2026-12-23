# Global Scale Engine API

All routes require an authenticated ORIOM7 subject. Organisation routes require active organisation membership. Writes require owner, admin or member role.

## Metric taxonomy
- `GET /v1/global-scale/metrics` — supported independent metrics and horizon templates.
- `GET /v1/global-scale/organisations/{org_id}/horizons` — $100B, $1T, $5T and $50T template targets. Templates are not forecasts.

## Scenarios
- `POST /v1/global-scale/organisations/{org_id}/scenarios`
- `GET /v1/global-scale/organisations/{org_id}/scenarios`

Create payload example:
```json
{
  "name": "Five-trillion GMV scenario",
  "metric": "gmv",
  "currency": "USD",
  "baseline_amount": "1000000000",
  "target_amount": "5000000000000",
  "horizon_years": 25,
  "baseline_date": "2026-12-23",
  "target_date": "2051-12-23",
  "assumptions": {"annual_active_buyers": 1000000, "average_order_value": 250}
}
```

The response includes target gap, mathematically required CAGR and an illustrative annual path. A zero baseline produces no CAGR; the API marks it as requiring a verified baseline rather than inventing a growth rate.

## Metric integrity
ARR, recognised revenue, bookings, GMV, market capitalisation, enterprise value, AUM, balance-sheet assets and economic value are separate metric types. Currency, dates and assumptions are stored with each scenario. No cross-metric aggregation is performed.

## Limitations
This milestone is a scenario arithmetic service, not a predictive AI model or feasibility engine. It does not connect to accounting systems, reconcile actuals, validate market size, or estimate the probability of achieving a target. Apply migration 023 after migrations 011–022. No migration is applied and no production deployment is performed by this change.
