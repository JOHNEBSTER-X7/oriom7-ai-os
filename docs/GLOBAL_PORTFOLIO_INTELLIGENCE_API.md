# Global Economic Intelligence & Portfolio API

Requires authenticated ORIOM7 subjects and active organisation membership. Write operations require owner, admin or member role.

## Business units
- `POST /v1/global-scale/organisations/{org_id}/business-units`
- `GET /v1/global-scale/organisations/{org_id}/business-units`

Supports parent-child portfolio relationships, sector, business model, currency, baseline/target revenue, gross-margin assumption and lifecycle status.

## Market entry
- `POST /v1/global-scale/organisations/{org_id}/markets`
- `GET /v1/global-scale/organisations/{org_id}/markets`

Requires country code, industry, TAM, SAM and SOM. Validates `SOM <= SAM <= TAM`. Market values retain their currency; no cross-currency sum is produced.

## Capacity planning
- `POST /v1/global-scale/organisations/{org_id}/capacity-plans`
- `GET /v1/global-scale/organisations/{org_id}/capacity-plans`

Tracks planned FTE, annual transaction capacity, monthly compute units, annual energy consumption and required capex. These are assumptions/plans, not measured operating capacity.

## Portfolio overview
- `GET /v1/global-scale/organisations/{org_id}/portfolio-overview`

Returns counts and operational capacity totals. Revenue, market sizes and capex are not combined into one financial total.

## Limitations
This milestone stores structured planning inputs. It does not verify market data, infer regulatory permissions, estimate market penetration probability, consolidate financial statements, model intercompany eliminations or approve capital allocation. Apply migration 024 after 023 and prior required migrations. No migration or deployment is performed by this change.
