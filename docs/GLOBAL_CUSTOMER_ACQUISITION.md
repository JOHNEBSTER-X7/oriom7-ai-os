# Global Customer Acquisition and Revenue Intelligence — GCAOS V1.5

## Purpose
V1.5 adds a buyer intelligence view, manual account activity timeline and indicative sales pipeline forecast.

## Buyer discovery and segmentation
The existing discovery endpoint supports `target_role: "buyer"`. Search candidates remain unreviewed until a user accepts them as prospects. The new `GET /v1/commerce/buyers` endpoint filters buyer-role prospects by country, sector and evidence-derived segment. Segments are:
- `strong_demand_signals`
- `developing_demand_signals`
- `emerging_demand_signals`
- `no_recorded_demand_signals`
- `unassessed`

These labels reflect recorded evidence such as procurement tenders, data-centre capacity, GPU/AI deployment, capital projects and hiring signals. They do not prove budget, authority, purchase intent or a contract.

## Account activity / CRM timeline
- `POST /v1/commerce/prospects/{prospect_id}/activities`
- `GET /v1/commerce/prospects/{prospect_id}/activities`

Records manually entered research notes, calls, meetings, manually sent email, events, referrals and proposals, with notes and next actions. No communication is sent by these endpoints.

## Sales forecast
- `GET /v1/commerce/sales-forecast`

Aggregates manually entered sales opportunities by currency and applies illustrative stage weights. Currency buckets remain separate. The weights are planning assumptions, not calibrated win probabilities; values are not booked revenue.

## Workflow
1. Discover buyer candidates with `POST /v1/commerce/discovery/search` using `target_role: buyer`.
2. Review candidates and accept only appropriate prospects.
3. Add source-linked evidence and run the prospect assessment.
4. Use buyer intelligence filters to prioritise accounts for research.
5. Record manual account activities and next actions.
6. Track opportunities in the existing pipeline and inspect the currency-separated forecast.

## Controls
All records are scoped to the authenticated owner. No automated email, social messages, contact scraping, payment or contract action is performed. Public signals and account scores must be validated by a human before commercial decisions.
