# GCAOS Demand-to-Supply Matching — V1.3

## Objective
V1.3 turns the prospect and evidence registers into a demand-led matching workflow. A venture creates a requirement, runs a match against reviewed prospects, prepares an RFQ draft for a selected match, and records supplier quotations for comparison.

## Workflow
1. Create a requirement for a DRAGO X venture. Choose `find_supplier` or `find_buyer`.
2. Specify sector, product/service, desired organisation roles, preferred countries, technical requirements and quantity.
3. Run matching against the owner's prospect register.
4. Review fit score and reasons. The algorithm scores sector (40), role (30), country preference (15) and available qualification evidence (up to 15). A prospect is eligible only if sector, role and country conditions match.
5. Prepare an RFQ draft for a selected match. Draft creation does not contact the prospect.
6. Record supplier quotation currency, unit price, MOQ, lead time, Incoterm, delivery country, validity and source notes.

## API
- `POST /v1/commerce/requirements`
- `GET /v1/commerce/requirements`
- `POST /v1/commerce/requirements/{requirement_id}/match`
- `GET /v1/commerce/requirements/{requirement_id}/matches`
- `POST /v1/commerce/matches/{match_id}/rfq-drafts`
- `GET /v1/commerce/rfq-drafts`
- `POST /v1/commerce/matches/{match_id}/quotes`
- `GET /v1/commerce/matches/{match_id}/quotes`

## Initial DRAGO X QUANT demand profile
Create requirements for GPU servers, accelerators, high-speed networking, enterprise storage, UPS/power systems, liquid/air cooling and rack integration. Keep each requirement separate so suppliers can be compared on a like-for-like basis.

## Interpretation and controls
Fit scores are prioritisation heuristics, not probabilities, certifications or recommendations to transact. Sector and role labels may be incomplete. Technical specification compliance, stock, price, credit, sanctions/export controls, warranty, delivery and supplier legitimacy require independent review. RFQs are saved as drafts; there is no dispatch endpoint. Quotes are recorded information, not accepted offers or purchase commitments.

## Production readiness still required
Apply migrations 001–014 in order, validate database constraints, add audit events and role-based approvals, implement evidence freshness rules, and run the API test suite. External discovery continues to require a separately configured search provider and may incur provider charges.
