# GCAOS Commercial Intelligence and Qualification — V1.2

## Purpose
Milestone 3 adds a source-linked evidence register and deterministic qualification snapshots to ORIOM7. It helps reviewers distinguish manufacturers, OEM/ODM providers, authorised distributors, resellers, freight forwarders, carriers and potential buyers. It does not certify an organisation or prove purchase intent.

## Evidence workflow
1. Discover a candidate and have a human promote it to a prospect.
2. Record each material finding with source URL, observation date, source grade, evidence type and polarity (supports, contradicts or neutral).
3. Generate an explainable assessment against the prospect's declared role.
4. Review original sources and contradictions before onboarding or commercial action.

Source grades: `regulator_or_registry`, `first_party`, `reputable_third_party`, `unassessed`. These are reviewer classifications, not independent source audits.

## Assessment interpretation
- `role_score`: capped deterministic score based on role-relevant evidence, source-grade multipliers and contradictions.
- `role_status`: `unassessed`, `needs_review`, `evidence_supported` or `conflicted`.
- `buyer_likelihood_score` and `buyer_likelihood`: demand signals from procurement notices, data-centre capacity, GPU/AI deployments, capital projects, tenders and hiring.
- `authorisation_evidence_status`: marked `evidence_supported` only where a supporting authorisation claim comes from a first-party or regulator/registry source.

Scores are triage aids, not probabilities. A high score does not prove a company is genuine, solvent, authorised, safe, compliant or ready to buy. First-party claims can be inaccurate. Buyer signals are not purchase orders or contracts.

## API
All routes require authenticated-subject integration and PostgreSQL:
- `POST /v1/commerce/prospects/{prospect_id}/evidence` — add dated source-linked evidence.
- `GET /v1/commerce/prospects/{prospect_id}/evidence` — list evidence.
- `POST /v1/commerce/prospects/{prospect_id}/assess` — create a deterministic assessment snapshot.
- `GET /v1/commerce/prospects/{prospect_id}/assessments` — list snapshots.

Apply migrations 001–013 in order. Evidence is append-only in this API; corrections should be recorded as new findings rather than silently rewriting history.

## DRAGO X QUANT pilot
Reviewers can assess GPU server manufacturers and OEM/ODM providers using manufacturing capability, facility, catalogue and certification evidence. Potential enterprise buyers can be triaged using public procurement, data-centre, GPU/AI deployment and capital-project signals. Initial focus: GPU servers, accelerators, storage, networking, data-centre power and cooling.

## Safeguards
No autonomous messages, purchases, contracts, credit commitments, freight bookings or customs declarations. No contact-person harvesting or automatic source-page crawling is introduced. Collect and retain public evidence only where lawful and consistent with source terms, privacy obligations and retention policy. Production still requires formal review roles, audit events, rate limits, freshness policies, tenant authorisation, migration validation and monitoring.
