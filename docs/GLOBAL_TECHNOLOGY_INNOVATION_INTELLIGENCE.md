# Global Technology & Innovation Intelligence

## Implemented discovery API

- `GET /v1/technology-intelligence/providers`
- `POST /v1/technology-intelligence/organisations/{org_id}/discover`
- `POST /v1/technology-intelligence/organisations/{org_id}/commercialisation-discovery`
- `POST /v1/technology-intelligence/organisations/{org_id}/institution-network-discovery`
- `POST /v1/technology-intelligence/organisations/{org_id}/research-consortium-discovery`
- `POST /v1/technology-intelligence/organisations/{org_id}/company-registry-discovery`
- `POST /v1/technology-intelligence/organisations/{org_id}/ukri-research-discovery`
- `POST /v1/technology-intelligence/organisations/{org_id}/opportunities` (create)
- `GET /v1/technology-intelligence/organisations/{org_id}/opportunities` (search/list)
- `PUT /v1/technology-intelligence/organisations/{org_id}/opportunities/{opportunity_id}` (workflow/evidence update)
- `POST /v1/technology-intelligence/organisations/{org_id}/corporate-demand` (create demand/investor profile)
- `GET /v1/technology-intelligence/organisations/{org_id}/corporate-demand` (list/filter demand profiles)
- `GET /v1/technology-intelligence/organisations/{org_id}/candidate-matches` (explainable screening matches)
- `POST /v1/technology-intelligence/organisations/{org_id}/deal-rooms` (create internal deal room)
- `GET /v1/technology-intelligence/organisations/{org_id}/deal-rooms` (list deal rooms)
- `GET /v1/technology-intelligence/organisations/{org_id}/deal-rooms/{deal_room_id}` (room, evidence and terms)
- `POST /v1/technology-intelligence/organisations/{org_id}/deal-rooms/{deal_room_id}/evidence` (record evidence metadata)
- `POST /v1/technology-intelligence/organisations/{org_id}/deal-rooms/{deal_room_id}/terms` (record proposed term)
- `PUT /v1/technology-intelligence/organisations/{org_id}/deal-rooms/{deal_room_id}/status` (advance workflow)
- `POST /v1/technology-intelligence/organisations/{org_id}/ip-assets` (create IP asset record)
- `GET /v1/technology-intelligence/organisations/{org_id}/ip-assets` (filter/search IP assets and expiry dates)
- `POST /v1/technology-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/valuation-scenarios` (create valuation scenario)
- `GET /v1/technology-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/valuation-scenarios` (list valuation scenarios)
- `POST /v1/technology-intelligence/organisations/{org_id}/technology-transfer-offices` (create TTO directory entry)
- `GET /v1/technology-intelligence/organisations/{org_id}/technology-transfer-offices` (search TTO directory)
- `POST /v1/technology-intelligence/organisations/{org_id}/technology-transfer-offices/{tto_id}/listings` (record candidate licensing listing)
- `GET /v1/technology-intelligence/organisations/{org_id}/technology-transfer-listings` (search licensing listings)

Example request:

```json
{
  "topic": "solid state battery materials",
  "patent_query": "battery materials",
  "limit_per_source": 10
}
```

The discovery workflow queries OpenAlex and Crossref for scholarly works, extracts available authorship and institution affiliations from OpenAlex, preserves DOI/publisher/author metadata from Crossref, and optionally searches USPTO patent applications. Provider results are retained with source-specific fields and the underlying source data is audited in the existing public-data query ledger.

## Evidence boundaries

- OpenAlex author and institution links are bibliographic metadata, not proof of current employment, endorsement or IP ownership.
- Crossref is DOI and publication metadata, not a comprehensive research or patent registry.
- USPTO application results are discovery evidence, not proof of grant, current legal status, ownership or freedom to operate.
- Institution names are deduplicated by OpenAlex identifier where available. No automatic entity resolution is performed between universities, companies, inventors, assignees or legal entities.
- Patent discovery is optional and requires `USPTO_ODP_API_KEY`.
- EPO OPS international family integration, technology licensing availability, inventor identity resolution, citation-network construction and commercialisation scoring remain future work.

## Access and audit

All discovery is tenant-membership checked. API-key and OAuth clients require `technology:read` for GET routes and `technology:write` for discovery POST requests. OpenAlex, Crossref and USPTO requests are recorded in the existing public-data audit ledger; no new database migration is required.

## Validation status

Unit tests have been authored for OpenAlex and Crossref metadata extraction but have not been executed. No live provider calls, CI run, build, migration or deployment is claimed.


## Research awards and funding opportunity discovery

The commercialisation discovery endpoint can query two additional official services:

- **NIH RePORTER V2**: public research award/project search via `POST https://api.reporter.nih.gov/v2/projects/search`. Returns historical/currently recorded funded project metadata, investigator and organisation fields, award amounts and project dates where supplied. It is a record of awards, not an open grant application feed.
- **Simpler.Grants.gov**: federal US funding opportunity search via `POST https://api.simpler.grants.gov/v1/opportunities/search`. Configure `SIMPLER_GRANTS_API_KEY` in the server environment. The API supports status and applicant-type filters; the adapter requests posted and forecasted opportunities and can optionally filter applicant types.

Example request:

```json
{
  "topic": "advanced battery materials",
  "include_nih_awards": true,
  "include_us_grants": true,
  "applicant_types": ["nonprofits"],
  "limit": 10
}
```

The endpoint is `POST /v1/technology-intelligence/organisations/{org_id}/commercialisation-discovery`. Provider results are audited in the existing public-data query ledger. API credentials are server-side only.

## Technology transfer and commercialisation boundaries

The endpoint provides documented candidate pathways (university technology-transfer office, spinout and industry collaboration), not a directory of verified live licensing deals. A publication affiliation is not proof of current employment, IP ownership or licensing authority. Historical research awards are not current funding calls. Grant opportunities are not eligibility determinations; confirm deadlines, applicant eligibility, geography, match-funding and award terms with the issuing agency. No automatic licensing marketplace, university TTO contact scraper, spinout verification or rights-holder approval is implemented.

## Validation status

Tests are authored but have not been executed. The NIH and Simpler.Grants.gov adapters have not been live-tested in this repository workflow. Simpler.Grants.gov requires an operator-provisioned API key. No CI/build/deployment is claimed.


## University and research-institution network discovery

The institution-network endpoint searches the OpenAlex institution index, optionally filtered by a two-letter country code. It returns the institution's OpenAlex identifier, ROR identifier when available, country, type, homepage, and aggregate research indicators. Requests are tenant-checked and written to the existing public-data query ledger.

Example request:

```json
{
  "query": "materials science",
  "country_code": "GB",
  "limit": 25
}
```

This creates a source-backed candidate institution network for subsequent due diligence. It does not claim that every result has a technology-transfer office or that any licensing, spinout, research partnership or investment opportunity is available. The workflow directs operators to verify official TTO contacts, licensing policies and rights-holder authority on each institution's own website. No arbitrary university-site scraping or unverified TTO contact directory is included.


## EU research consortium and partner discovery

The research-consortium endpoint queries the CORDIS EURIO Knowledge Graph through its public SPARQL endpoint:

- `POST /v1/technology-intelligence/organisations/{org_id}/research-consortium-discovery`
- Searches project titles by topic and can filter participating organisations by country code.
- Returns project title, project identifier and participant organisation name where exposed by the knowledge graph.
- Records query metadata in the existing tenant-scoped public-data query ledger.
- Uses a bounded result limit and does not issue federated SPARQL queries.

Example request:

```json
{
  "topic": "battery recycling",
  "country_code": "GB",
  "limit": 20
}
```

CORDIS describes EURIO as a linked-data knowledge graph for EU-funded research projects, participating organisations and project relationships. Its public SPARQL endpoint was displaying a maintenance notice during implementation, so live availability and the adapter's response shape have not been validated. The provider is therefore marked operational-status-unverified rather than live-tested. The separate CORDIS Data Extraction Tool API requires registration and an API key; this implementation does not use that authenticated API.

Project participation is evidence of a recorded consortium relationship, not proof that an organisation is a spinout, remains active, is seeking investment, owns project IP, or is open to a new partnership. Verify legal identity, current status, rights ownership and commercialisation authority independently. No spinout registry, live licensing inventory or corporate R&D opportunity feed is claimed.


## UK company registry discovery

The company-registry endpoint searches the official Companies House advanced company search API:

- `POST /v1/technology-intelligence/organisations/{org_id}/company-registry-discovery`
- Searches company names and returns registry-reported company number, status, type, incorporation date, registered office address, SIC codes and filing links where available.
- Configure `COMPANIES_HOUSE_API_KEY` as a server environment variable. The key is never accepted in the request body or persisted in query parameters.
- Query metadata and result counts are recorded in the existing tenant-scoped public-data query ledger.

Example request:

```json
{
  "company_query": "university spinout battery",
  "limit": 25
}
```

A Companies House match is only a UK registry identity candidate. It does not establish a university spinout relationship, beneficial ownership, current trading activity, IP ownership, investment readiness or licensing rights. A defensible spinout match needs corroboration from the university/institution, company filings and relevant rights holders. No automatic matching between OpenAlex institutions, CORDIS participants and Companies House companies is claimed.


## UKRI Gateway to Research integration

The UKRI Gateway to Research (GtR) API v3 is integrated as a public research and innovation evidence source:

- `POST /v1/technology-intelligence/organisations/{org_id}/ukri-research-discovery`
- Search resources: `awards`, `outcomes`, `organisations`, and `persons`.
- Uses the public GtR API at `https://gtr.ukri.org/api/v3`; no API key is required.
- Results and query metadata are recorded in the existing tenant-scoped public-data query ledger.
- Requests are bounded to a maximum of 100 results.

Example request:

```json
{
  "query": "advanced materials",
  "resource": "outcomes",
  "limit": 40
}
```

UKRI states that GtR exposes research and innovation it has funded, including awarded organisations, researchers, outcomes and publications. Its API is free and open; the v3 API reference was updated in November 2026. The GtR data is not a live spinout/licensing register. Records are evidence of funded research and reported outcomes, not proof of current IP ownership, commercialisation status, investment readiness or an open corporate partnership. GtR award data is refreshed quarterly, so record dates and update cadence must be considered.


## Technology commercialisation opportunity registry

Migration 038 introduces a tenant-scoped opportunity registry. It is a governed internal pipeline, not a public marketplace or a verified deal exchange.

Supported opportunity types:

- `licensing`
- `research_partnership`
- `corporate_r_and_d_need`
- `spinout`
- `investment`
- `acquisition`

Workflow states are `candidate`, `under_review`, `qualified`, `in_discussion`, `closed` and `withdrawn`. Evidence states are deliberately separate: `unverified`, `source_recorded`, `institution_confirmed` and `rights_holder_confirmed`. Creating a record defaults it to candidate/unverified; an operator must not promote evidence status without supporting verification.

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/opportunities`
- `GET /v1/technology-intelligence/organisations/{org_id}/opportunities`
- `PUT /v1/technology-intelligence/organisations/{org_id}/opportunities/{opportunity_id}`

The list endpoint supports filters for type, workflow status, sector and keyword, with bounded pagination. The update endpoint changes workflow/evidence state and notes. All operations are tenant-membership checked. The migration must be applied before these endpoints can be used.

Example create request:

```json
{
  "opportunity_type": "licensing",
  "title": "Battery recycling process licence",
  "description": "Candidate technology licence requiring institution and rights-holder verification.",
  "sector": "CleanTech",
  "technology_keywords": ["battery recycling", "hydrometallurgy"],
  "geography": "United Kingdom",
  "evidence_status": "unverified"
}
```

This registry does not publish listings externally, match counterparties automatically, verify ownership, determine licensing authority, provide investment recommendations or execute transactions. Evidence and commercial terms require independent diligence and explicit approval.


## Corporate technology demand and strategic capital intelligence

Migration 039 adds tenant-scoped corporate demand and investor-interest profiles. Supported profile types:

- `corporate_r_and_d`
- `technology_acquisition`
- `industrial_buyer`
- `corporate_venture_capital`
- `strategic_investor`

Profiles capture the organisation name, stated technology needs or investment focus, sector, technology keywords, geography, collaboration models, optional budget band and investment stage, source URL, evidence status and workflow status. New profiles default to `candidate` and `unverified`. A submitted profile is not proof of an active investment mandate, available capital, acquisition authority or willingness to transact.

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/corporate-demand`
- `GET /v1/technology-intelligence/organisations/{org_id}/corporate-demand`
- `GET /v1/technology-intelligence/organisations/{org_id}/candidate-matches?opportunity_id=...`
- `GET /v1/technology-intelligence/organisations/{org_id}/candidate-matches?demand_id=...`

Candidate matching is deterministic and explainable. It awards 15 points per shared technology keyword (maximum 70), 20 for an exact sector match and 10 for an exact geography match. The maximum score is 100. Matching is limited to records in the same organisation tenant and excludes closed/withdrawn opportunities and closed/paused demand profiles. The response includes factor-level reasons and verification warnings.

Scores are screening signals only. They do not verify IP ownership, licensing authority, commercial availability, investor mandates, capital availability, corporate authority or deal suitability. No external introductions, outreach or transaction actions are performed. Migration 039 must be applied before these endpoints can be used.


## Global Technology Deal Room & Licensing Transaction Workflow

Migration 040 adds an internal deal-room foundation linked to a tenant's opportunity and/or corporate demand profile. A room must reference at least one such record, and any supplied linked IDs are checked against the same organisation before creation.

Deal types: `licence`, `research_collaboration`, `acquisition`, `investment`, `joint_venture`.

Workflow states: `draft`, `nda_pending`, `diligence`, `term_negotiation`, `approval`, `completed`, `terminated`.

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/deal-rooms`
- `GET /v1/technology-intelligence/organisations/{org_id}/deal-rooms`
- `GET /v1/technology-intelligence/organisations/{org_id}/deal-rooms/{deal_room_id}`
- `POST /v1/technology-intelligence/organisations/{org_id}/deal-rooms/{deal_room_id}/evidence`
- `POST /v1/technology-intelligence/organisations/{org_id}/deal-rooms/{deal_room_id}/terms`
- `PUT /v1/technology-intelligence/organisations/{org_id}/deal-rooms/{deal_room_id}/status`

Evidence records support NDA, patent records, chain-of-title, assignments, licences, research agreements, financial, technical and regulatory evidence. Evidence metadata defaults to `unverified`; the API does not upload or validate document bytes. A storage reference is metadata only and does not imply that a document-storage service is configured.

Commercial terms are versioned and typed (licence fee, royalty, milestone, territory, exclusivity, field of use, duration, equity or other). New terms default to `proposed`. They are internal draft terms, not accepted or binding offers.

The deal room is tenant-scoped and is not yet an external collaboration portal: no counterparty invitations, external user access, NDA signing, e-signature, document upload, legal approval, payment, escrow or transaction execution is implemented. Migration 040 must be applied before these endpoints can be used. Access control currently follows the existing organisation-member write permission model; deployments should separately review whether highly restricted deal rooms require a stricter role/attribute policy before production use.


## Global IP asset register and valuation scenarios

Migration 041 adds a tenant-scoped IP asset register for patent applications, granted patents, trademarks, designs, copyright, trade secrets, software, know-how and other assets. Records can store jurisdiction, application/publication/registration numbers, filing/publication/grant/expiry dates, reported owner, inventor names, technology tags, source URL, legal status and a separate ownership-evidence status.

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/ip-assets`
- `GET /v1/technology-intelligence/organisations/{org_id}/ip-assets`

The list endpoint filters by asset type, legal status, keyword and an expiry window of up to 3,650 days. This is a user-maintained register and expiry-date filter; it is not a global legal-event monitoring feed and does not calculate statutory deadlines. Dates and ownership claims require verification against the relevant official register and qualified counsel.

### Illustrative valuation scenarios

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/valuation-scenarios`
- `GET /v1/technology-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/valuation-scenarios`

The scenario uses a transparent relief-from-royalty screening calculation. User-supplied year-one revenue is grown annually; the royalty stream is discounted over the selected forecast horizon. Currency, royalty rate, growth, discount rate and forecast horizon are explicit stored inputs.

The result is an illustrative model output, not a professional IP appraisal, fair-market-value opinion, tax valuation or investment recommendation. It does not independently verify ownership, enforceability, legal status, remaining useful life, market comparables, tax or commercial demand. No automated patent valuation or market-data calibration is claimed.

Migration 041 must be applied before these endpoints can be used. The register and scenario records are organisation-tenant scoped.


## Technology transfer office network and licensing listings

Migration 042 adds a tenant-managed technology transfer office (TTO) directory and associated candidate technology listings.

TTO directory entries store institution name/type, jurisdiction, country code, official website/TTO/contact URLs, technology focus and an evidence status. Listing records store technology descriptions, keywords, sector, jurisdiction, patent identifiers, proposed licensing model, source URL and an availability status.

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/technology-transfer-offices`
- `GET /v1/technology-intelligence/organisations/{org_id}/technology-transfer-offices`
- `POST /v1/technology-intelligence/organisations/{org_id}/technology-transfer-offices/{tto_id}/listings`
- `GET /v1/technology-intelligence/organisations/{org_id}/technology-transfer-listings`

Availability states distinguish `unverified`, `reported_available`, `institution_confirmed_available`, `under_discussion`, `unavailable` and `withdrawn`. New listings default to `unverified`. The platform does not crawl or ingest external TTO catalogues in this milestone; users record candidate directory/listing data with provenance. A source URL or a submitted record does not prove that an institution controls the rights or that a technology is available. Confirm directly with the institution and rights holder.

Migration 042 must be applied before the endpoints can be used. This is a tenant-managed directory, not a global, pre-populated TTO dataset.


## Patent relationship graph and evidence network

Migration 043 adds tenant-scoped relationship edges connecting patent records, companies, institutions and technology concepts. The graph supports recorded relationships including patent citations, cited-by references, priority and continuation relationships, reported assignment/ownership, development, commercialisation, technology relationships and licensing.

Endpoints:

- `POST /v1/patent-intelligence/organisations/{org_id}/relationship-edges`
- `GET /v1/patent-intelligence/organisations/{org_id}/relationship-graph`

Each edge records subject and object types/identifiers, relationship type, source provider, optional source URL, jurisdiction, observation date, notes and evidence status. Evidence states distinguish `unverified`, `source_recorded`, `independently_reviewed` and `rights_holder_confirmed`. Duplicate edges are updated within the same tenant rather than duplicated.

This milestone provides an evidence-governed graph store and query API; it does not automatically extract global citations, ingest EPO/WIPO records, resolve company identities, infer beneficial ownership or verify patent rights. A relationship entered by a user is not proof of a legal relationship. Missing edges do not establish that no relationship exists. Migration 043 must be applied before these endpoints can be used.


## Technology readiness and commercialisation pipeline

Migration 044 adds a tenant-scoped project pipeline for recording technology development and commercialisation progress. Projects capture technology description and keywords, sector, originating institution, lead company, jurisdiction, target market, technology readiness level (TRL 1–9), market-readiness level (1–9), development stage, workflow status and evidence classification.

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/readiness-projects`
- `GET /v1/technology-intelligence/organisations/{org_id}/readiness-projects`
- `POST /v1/technology-intelligence/organisations/{org_id}/readiness-projects/{project_id}/assessments`
- `GET /v1/technology-intelligence/organisations/{org_id}/readiness-projects/{project_id}/assessments`

The project list supports workflow, sector, keyword and TRL-range filters. Each assessment is stored as a dated history record and updates the project's current TRL, market-readiness, development stage and evidence classification in the same database transaction. The assessment history is append-only through these endpoints.

TRL and market-readiness ratings are user-entered assessments; this implementation does not certify TRL, validate test results, or automatically derive market readiness. Evidence classifications are submitter-provided and are not independent certification. Migration 044 must be applied before these endpoints can be used.


## Global technology acquisition screening and diligence

Migration 045 adds tenant-scoped acquisition screening scorecards linked to at least one existing opportunity, corporate demand profile or technology deal room. Each screen identifies a target (company, spinout, patent portfolio, technology asset, research institution or other) and records analyst-entered ratings across eight dimensions:

| Dimension | Weight |
| --- | ---: |
| Strategic fit | 20% |
| Technology maturity | 10% |
| IP position | 20% |
| Market potential | 15% |
| Commercial evidence | 10% |
| Team and execution | 10% |
| Regulatory and compliance | 10% |
| Integration feasibility | 5% |

Each dimension is scored 0–5. The weighted result is a transparent 0–100 screening score. The weights are fixed in this implementation and returned with the API result.

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/acquisition-screens`
- `GET /v1/technology-intelligence/organisations/{org_id}/acquisition-screens`
- `PUT /v1/technology-intelligence/organisations/{org_id}/acquisition-screens/{screen_id}/status`

Screening workflow states: draft, under_review, diligence, shortlisted, rejected, paused and closed. Records may capture indicative value/currency, source URL, evidence status, rationale and key risks. Linked opportunity, demand and deal-room IDs are checked against the same tenant before creation.

The score is a prioritisation aid, not a valuation, investment recommendation, legal opinion or transaction approval. All ratings and evidence classifications are analyst-entered. The model does not validate title, liabilities, financial statements, regulatory compliance, market demand or seller authority. Migration 045 must be applied before these endpoints can be used.


## Global corporate innovation and strategic partnership exchange

Migration 046 adds an organisation-tenant innovation challenge registry and strategic partnership pipeline. Corporate challenges record the sponsoring organisation name, challenge brief, sector, technology keywords, target geographies, collaboration models, optional budget range/currency, TRL range, source and evidence classification. New challenges default to draft and unverified; an open listing is not proof of a live mandate, approved budget or authority to contract.

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/innovation-challenges`
- `GET /v1/technology-intelligence/organisations/{org_id}/innovation-challenges`
- `GET /v1/technology-intelligence/organisations/{org_id}/innovation-challenges/{challenge_id}/matches`
- `POST /v1/technology-intelligence/organisations/{org_id}/strategic-partnerships`
- `GET /v1/technology-intelligence/organisations/{org_id}/strategic-partnerships`
- `PUT /v1/technology-intelligence/organisations/{org_id}/strategic-partnerships/{partnership_id}/status`

Challenge matching compares tenant-owned technology readiness projects using a deterministic score: shared technology keywords (15 points each, capped at 60), exact sector (20), project TRL within the challenge range (15) and geography text match (5). The response exposes factor-level reasons. This is a discovery shortlist, not an endorsement or verified introduction.

Strategic partnership records track partner type, collaboration model, fit score, qualification status and pipeline stage. Qualification levels distinguish unverified, source recorded, identity checked and authority checked. These are operator-entered labels; the platform does not independently verify identity, institutional consent, IP title, budget, authority or willingness to partner. No external invitations, outreach, messaging, contract execution or payment is performed. Migration 046 must be applied before these endpoints can be used.


## University, research institution and corporate partnership network

Migration 047 adds a tenant-managed institutional partner profile registry. Profiles record institution type, jurisdiction, country, website/contact URL, technology capabilities, sectors, collaboration models, facilities/assets, evidence status and qualification status. New profiles default to candidate/unverified; directory presence is not an institutional endorsement or confirmed offer to collaborate.

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/institution-partners`
- `GET /v1/technology-intelligence/organisations/{org_id}/institution-partners`
- `GET /v1/technology-intelligence/organisations/{org_id}/institution-partners/matches/{challenge_id}`

Challenge matching scores tenant-managed institution profiles against a corporate innovation challenge: shared technology capabilities (15 points each, capped at 60), exact sector (20), shared collaboration model (10) and geography (10). Factor-level reasons and matched capabilities are returned. Institution profiles can be linked directly to strategic partnership pipeline records using the optional institution profile ID; the API validates that linked profiles belong to the same organisation tenant.

This is an internal candidate discovery and network-management layer, not a global verified institution directory. No institution identity, contact authority, facilities, funding, IP ownership, active mandate or willingness to partner is independently verified. No external introduction or outreach is performed. Migration 047 must be applied before the endpoints can be used.


## Global research funding, grants and innovation consortium exchange

Migration 048 adds a tenant-managed funding programme registry, applicant profiles and consortium workspaces.

Funding programme records capture funder, programme type, description, source URL, countries, eligible applicant types/sectors, technology keywords, funding range/currency, deadline, status and evidence. Statuses distinguish unverified, reported open, confirmed open, closed, forecasted and withdrawn. Applicant profiles record applicant type, country, incorporation status, company age, sectors, technology keywords and project summary.

Endpoints:

- `POST /v1/technology-intelligence/organisations/{org_id}/funding-programmes`
- `GET /v1/technology-intelligence/organisations/{org_id}/funding-programmes`
- `POST /v1/technology-intelligence/organisations/{org_id}/funding-applicants`
- `GET /v1/technology-intelligence/organisations/{org_id}/funding-applicants/{applicant_id}/matches`
- `POST /v1/technology-intelligence/organisations/{org_id}/innovation-consortia`
- `POST /v1/technology-intelligence/organisations/{org_id}/innovation-consortia/{consortium_id}/members`
- `GET /v1/technology-intelligence/organisations/{org_id}/innovation-consortia`
- `GET /v1/technology-intelligence/organisations/{org_id}/innovation-consortia/{consortium_id}/members`

Funding matching uses a transparent 0–100 screening rubric: applicant type 30, country 25, sector 20 and shared technology keywords 5 each up to 25. Unspecified programme restrictions are treated as unknown/not restrictive for candidate ranking, not as confirmed eligibility. Mismatches are exposed in factor-level reasons.

Consortium workspaces can be linked to a funding programme and/or corporate innovation challenge, then populated with institution partners and roles. Member evidence distinguishes unverified, invited, interest reported and confirmed; adding a member record does not send an invitation or establish consent.

This is an internal funding and consortium workflow, not a global verified grants feed or automated eligibility decision. Existing NIH RePORTER and Simpler.Grants.gov discovery adapters remain separate source-search functions. Official deadlines, applicant rules, match funding, incorporation requirements, state-aid restrictions and award terms must be verified with each funder. Migration 048 must be applied before these endpoints can be used.
