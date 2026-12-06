# GCAOS Data Model and API — V1

## Core entities
- CountryDesk: country configuration, owner, status, sectors, languages, legal checks and logistics coverage.
- Organisation: legal entity, country, official website, organisation role, sectors, evidence and verification status.
- Contact: optional business contact record, only when necessary and lawfully collected; includes source, purpose, lawful-basis assessment, retention and suppression controls.
- SupplierCapability: product/service taxonomy, manufacturer/distributor role, specifications, capacity, certifications and coverage.
- RFQ: buyer requirement, specification, quantity, delivery point, required date, Incoterms and response deadline.
- Quotation: supplier offer, line items, currency, validity, lead time, exclusions, shipping and payment terms.
- LogisticsPartner: carrier, freight forwarder, customs broker, warehouse or other operator; modes, routes, facilities, licences and insurance.
- ShipmentPlan: origin, destination, mode, milestones, customs responsibilities, insurance and cost breakdown.
- OutreachDraft: proposed communication, target organisation, channel, purpose, reviewer and decision. V1 does not dispatch messages.
- AuditEvent: actor, action, object, timestamp, decision, rationale and correlation ID.

## V1 API
All routes require existing ORIOM7 authenticated-subject middleware and a configured PostgreSQL database.
- GET /v1/commerce/country-desks
- GET /v1/commerce/prospects
- POST /v1/commerce/prospects
- GET /v1/commerce/outreach-drafts
- POST /v1/commerce/outreach-drafts
- POST /v1/commerce/outreach-drafts/{draft_id}/decision

The prospect API records evidence and marks new organisations unverified. It does not certify suppliers. The outreach API creates drafts in pending_review. A decision can mark a draft approved_for_manual_dispatch or rejected; this is not a sending mechanism and does not establish that dispatch is lawful.

## Security
Scope every record to its authenticated owner/tenant. Validate country codes, URLs, lengths and enumerations. Parameterise SQL and reject unexpected fields. Keep personal contact details out of V1 prospect records. Never store provider credentials in prospect or agent payloads. Preserve provenance and reviewer rationale. Add tenant/role permissions before multi-customer production use. Use rate limits, audit logging, retention controls and database backups before production.

## Future integration
ORIOM7 search results can propose organisation records, but must retain source citations and remain unverified until a review workflow accepts them. GCAOS may later send approved requests to CRM, email, ERP, TMS, WMS and freight APIs through provider adapters. Each connector must have scoped credentials, idempotency, audit logging and explicit action permissions.


## V1.2 evidence and qualification

`CommerceProspectEvidence` stores source URL, observation timestamp, evidence type, source grade, polarity, finding and reviewer note. `CommerceQualificationAssessment` stores dated JSON snapshots of deterministic role scores, buyer-demand signals, authorisation evidence status and limitations. These are not probability estimates or legal verification. New evidence creates a new snapshot; prior assessments remain available.

Routes: POST/GET `/v1/commerce/prospects/{prospect_id}/evidence`, POST `/v1/commerce/prospects/{prospect_id}/assess`, GET `/v1/commerce/prospects/{prospect_id}/assessments`.

## V1.6 — Global trade execution

Migration 017 adds owner-scoped `TradeRoute`, `FreightQuote`, `TradeCase`, `TradeDocumentDraft` and `TradeReadinessCheck` records. Routes describe operator-entered origin/destination nodes and transport modes. Logistics partner matches reuse prospect roles and country codes as a research shortlist only. Freight quote components are operator-supplied and summed without live rates. Trade cases connect existing opportunities, supplier quotes, freight quotes and route lanes. Document drafts contain structured line items and optional operator-entered HS/origin fields; they are not issued documents or customs declarations. Twelve readiness checks capture human review states; the system can mark a case ready for human review but never authorises a transaction. See [Global Trade Intelligence and Execution](GLOBAL_TRADE_INTELLIGENCE.md).

## V1.7 — Global procurement network

Migration 018 adds `ProcurementOpportunity`, `RecurringProcurementPlan`, `ProcurementResponse` and `ContractOpportunity`. Tender leads retain source URL, source publication/checked timestamps, review status and deadline. Recurring procurement patterns link to buyer prospects and are explicitly unconfirmed unless researched. Supplier responses link to owner-scoped supplier prospects and accepted procurement leads. Quote comparison separates currencies and scores only price and stated delivery time as a triage aid. Contract opportunity stages are manually updated and do not create or execute legal agreements. See [Global Procurement Network](GLOBAL_PROCUREMENT_NETWORK.md).


## V1.8 — Global multilingual repositories and universal accessibility

Migration 019 adds country, BCP-47 language, knowledge repository and owner-scoped source-candidate catalogs. Country and language coverage can expand beyond the initial five GCAOS pilot desks. Source candidates require rights-basis documentation and human review. APIs are under `/v1/global-knowledge`; see [Global Knowledge Repositories and Universal Accessibility](GLOBAL_KNOWLEDGE_REPOSITORIES_AND_ACCESSIBILITY.md). Catalog presence is not proof of complete data coverage or evaluated language capability.
