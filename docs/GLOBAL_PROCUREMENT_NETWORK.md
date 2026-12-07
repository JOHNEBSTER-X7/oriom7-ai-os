# Global Procurement and Enterprise Buyer Network — GCAOS V1.7

## Purpose
Provide an owner-scoped procurement workspace that connects source-linked enterprise/public-sector demand, recurring buyer requirements, supplier response records, quote comparisons and contract opportunity tracking.

## Procurement and tender intelligence
- `POST/GET /v1/commerce/procurement/opportunities`
- `POST /v1/commerce/procurement/opportunities/{opportunity_id}/review`

Create a tender/procurement lead with buyer identity, country, title, category, reference, method, optional value/currency, publication and deadline dates, source URL and source notes. Every new record begins `pending_review`. Review decisions are accept, dismiss or request_update. Acceptance is an internal research decision only; it does not confirm tender validity, buyer authority or eligibility. Source URL and checked timestamp are retained for provenance.

## Recurring buyer demand
- `POST/GET /v1/commerce/procurement/recurring-plans`

Record recurring procurement patterns linked to an owner-scoped buyer prospect: category, specification summary, cadence, expected next date, optional value/currency and source notes. Cadence can be weekly, monthly, quarterly, twice yearly, annually, ad hoc or unknown. These are analyst-recorded demand hypotheses, not confirmed purchase schedules or purchase orders.

## Supplier response register
- `POST/GET /v1/commerce/procurement/opportunities/{opportunity_id}/responses`

Supplier responses can be linked only to an accepted procurement lead and an owner-scoped supplier prospect. Track research candidate, manually invited, bid preparation, manually submitted, withdrawn or disqualified status. Optional price/currency, delivery days, capability and compliance summaries, source URL and notes are retained. The system does not invite suppliers or submit bids. The `submitted_manually` status is an operator-entered record, not evidence of portal receipt.

## Supplier comparison
- `GET /v1/commerce/procurement/opportunities/{opportunity_id}/comparison`

The comparison is separated by currency. Within each currency, recorded price contributes up to 60 points and stated delivery time up to 40 points. Withdrawn and disqualified responses are excluded. Rows without a price are not ranked. This arithmetic is a shortlist aid, not an award recommendation: quality, technical compliance, warranty, capacity, legal eligibility, payment terms and delivery reliability are not scored. Different currencies are never converted or ranked against one another.

## Contract opportunity pipeline
- `POST/GET /v1/commerce/procurement/contract-opportunities`
- `POST /v1/commerce/procurement/contract-opportunities/{contract_opportunity_id}/stage`

Track lead, qualification, bid preparation, manually submitted, shortlisted, awarded, not awarded, withdrawn and closed stages. An optional response reference and value/currency may be associated. Stage changes require a human rationale. The pipeline does not create contracts, sign agreements or prove award notification.

## Data model and safeguards
Migration 018 creates owner-scoped procurement opportunities, recurring procurement plans, supplier responses and contract opportunity records. API routes derive owner identity from the trusted authenticated subject and validate references against that owner. Amounts require a matching currency code and currencies remain separate.

No tender feed or procurement portal is scraped by this milestone. No external search or paid API calls are made. The system does not submit bids, dispatch supplier invitations, accept purchase orders, sign contracts or make payments. Use only sources you are authorised to access and review the tender issuer's official documents, amendments, eligibility rules and deadline before acting.

## Migration
Apply migrations 001–018 in numerical order in a controlled environment after review and backup. Migration 018 has not been applied to a live database.
