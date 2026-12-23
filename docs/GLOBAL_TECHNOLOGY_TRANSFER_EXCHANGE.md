# Global Technology Transfer, Licensing & Research Commercialisation Exchange

## Purpose
The exchange is the workflow layer connecting ORIOM7's existing research, patent, institutional, corporate-demand, licensing and deal-room capabilities. It creates a tenant-scoped commercialisation case that links existing source records instead of duplicating their underlying facts.

## Unified workflow
1. Discovery — identify publications, research outputs, patents, software, know-how and technology projects.
2. Initial screening — capture technical domain, use cases, sector, geography and preliminary commercial fit.
3. Rights review — collect patent/application records, assignments, inventor declarations, chain-of-title evidence and rights-holder identity.
4. Institution review — identify the university, research institute, hospital, government laboratory or corporate research owner and record TTO/authorised representative confirmation.
5. Market validation — document target applications, customer problems, competing approaches, regulatory constraints and evidence quality.
6. Partner matching — connect candidate technologies with corporate R&D needs, industrial buyers, licensees, investors and research collaborators.
7. Term development — capture proposed licence structure, field of use, territory, exclusivity, fees, royalties, milestones, sublicensing and support.
8. Diligence and approvals — manage technical, legal, IP, regulatory, financial and institutional reviews.
9. Contracting and execution — track external legal/contract steps and record evidence of completion; the platform does not itself execute legal agreements or transfer rights.
10. Post-agreement — track milestones, reporting, royalty obligations, renewal/expiry dates and follow-on collaboration.

## Migration 049: unified case orchestration
The migration adds:
- oriom7_commercialisation_cases: unified case records linked to existing opportunity, IP asset, TTO, institution, corporate demand, deal room and technology-readiness records.
- oriom7_commercialisation_case_participants: researchers, inventors, universities, TTOs, rights holders, licensees, corporate buyers and advisers, with separate consent and authority states.
- oriom7_commercialisation_case_evidence: provenance references, optional SHA-256 integrity hashes and explicit review states for IP, technical, market and legal evidence.
- oriom7_commercialisation_case_events: append-only lifecycle and audit timeline.

All records are tenant-scoped. Application handlers must verify that every linked record belongs to the same organisation before creating or changing a case. UUID foreign keys alone do not establish tenant ownership.

## Proposed API surface
The next implementation slice should expose these routes through the existing technology_intelligence router:
- POST /v1/technology-intelligence/organisations/{org_id}/commercialisation-cases
- GET /v1/technology-intelligence/organisations/{org_id}/commercialisation-cases
- GET /v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}
- PATCH /v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}
- POST /v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/participants
- POST /v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/evidence
- POST /v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/events
- GET /v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/timeline

Use existing tenant membership and API-scope controls. Mutations must create corresponding event records transactionally. Stage changes should be validated against an explicit transition map; clients must not be able to mark rights confirmed, consent recorded, or a contract executed merely by changing a free-form status field.

## Evidence and trust model
Keep these dimensions separate:
- Source evidence: a publication, patent-office record, registry entry or supplied document exists.
- Institutional authority: the institution/TTO confirms its role and authority to discuss the technology.
- Rights-holder authority: the relevant rights holder confirms ownership or authority to license.
- Participant consent: each participant explicitly agrees to recorded participation or contact.
- Commercial availability: the authorised party confirms availability for the proposed transaction.

A bibliographic affiliation, patent assignee field, directory entry, public listing or corporate match is not by itself proof of current ownership, authority, consent or availability. New evidence and participant records default to unverified/not recorded.

## Matching and commercialisation intelligence
Combine explainable candidate matching across technology keywords, CPC/IPC classes and research topics; TRL and market readiness; institution capabilities and facilities; corporate innovation challenges and stated R&D demand; target application, geography and regulatory context; licensing model and proposed field of use. Every match must expose contributing signals, source records, missing evidence and uncertainty. Scores are triage aids, not proof of fit, legal clearance, willingness to transact or an investment recommendation.

## Security and governance
- Enforce organisation membership and same-tenant linkage checks on every read/write.
- Keep confidential invention disclosures and unpublished research out of public discovery indexes by default.
- Store document bytes in an approved private object store; database rows contain references and optional SHA-256 hashes only.
- Do not expose participant contact references to unauthorised tenant members.
- Apply least-privilege API scopes and audit all evidence reviews, authority changes and stage transitions.
- Keep event history append-only at the database-role level.
- Require explicit human approval before external invitations, disclosure, NDA exchange or other side effects.
- Do not provide automated legal opinions, patent validity conclusions, freedom-to-operate clearance or valuation certification.

## Validation and delivery status
Migration 049 and this workflow specification establish the persistence model and implementation contract. API routes, UI, automated tests, migration execution, live provider validation, CI/build and deployment remain separate validation/delivery steps and must not be represented as complete until executed.


## Implemented API slice

The existing FastAPI technology-intelligence router now exposes:
- Create and list commercialisation cases.
- Retrieve a case with its participant and evidence summaries.
- Advance a case through an explicit lifecycle transition map.
- Add candidate participants with consent/authority left unverified.
- Add evidence metadata with optional SHA-256 integrity hash.
- Retrieve the case event timeline.

The API uses the existing authenticated subject and organisation membership helper. Linked source records are checked against the same organisation before case creation. Case creation, participant/evidence insertion and corresponding event creation use database transactions. Stage changes lock the case row and reject invalid transitions.

Evidence and participant status are deliberately not promoted by client input. This API slice does not yet implement privileged evidence review, consent recording, external invitations, document upload, commercial matching, TTO dashboard UI or legal contract execution. The database migration must be applied before the routes can operate.


## Research discovery and institutional partner matching

The exchange API now includes a deterministic, explainable screening endpoint:

`GET /v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/matches`

It compares a case against same-tenant:
- Corporate technology demand profiles.
- Institutional partnership profiles and capability tags.
- Technology-transfer-office licensing listings.

The screening score uses shared technology keywords (15 points each, capped at 70), sector match (20), geography match (10), and case-title term hits in the candidate description (2 each, capped at 10). The response includes each signal and evidence status. Candidates without a positive signal are omitted.

The dashboard includes a “Find partner matches” action and displays candidate scores, category, evidence status and matching signals.

This is not an external global research crawler. It currently screens records already present in the organisation's ORIOM7 workspace. Public publication/patent ingestion, cross-tenant discovery opt-in, institutional identity resolution, deduplication and source refresh scheduling remain subsequent work. No confidential invention details are exposed to other tenants.


## Public research and patent discovery

Each commercialisation case now supports:

`POST /v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/research-discovery`

The endpoint derives a research topic from the case title and technology keywords, then queries existing public-source adapters:
- OpenAlex works and author-affiliation institution records.
- Crossref publication metadata.
- UKRI Gateway to Research award records (optional).
- USPTO Open Data Portal patent applications, using an optional explicit patent query or the case title.

Provider requests are audited in the organisation's public-data query history; patent requests use the existing patent-query audit helper. Provider failures are returned as per-source limitations so one unavailable source does not discard successful results.

The dashboard now exposes a **Discover global research** action and displays source counts, sample publication titles and provider limitations. This is live-source discovery on demand, not a continuously crawling or comprehensive worldwide patent/research index. Provider quotas, API credentials, coverage and result quality remain dependent on the respective source. Records are not automatically treated as owned, licensable or institution-approved assets.


## Institutional identity resolution

Migration 050 adds a tenant-scoped identity-candidate registry. The API:

`POST /v1/technology-intelligence/organisations/{org_id}/institution-identity-discovery`

accepts a tenant-owned TTO or institutional partnership profile, its local UUID, the institution name and optional country code. It queries the public Research Organization Registry (ROR) API, normalises names, calculates a transparent name-similarity ratio, and stores candidate identifiers with source payload and evidence URL. Repeated searches refresh unreviewed candidates; confirmed or rejected human decisions are not overwritten.

The response labels all matches as candidates. Name similarity is a triage aid, not an identity assertion. This increment does not yet implement the human confirmation/rejection workflow or automatic linking of ROR identifiers into institution profiles. Those are separate approval steps.


### Human review and confirmation

A reviewer can confirm or reject a stored candidate:

`PATCH /v1/technology-intelligence/organisations/{org_id}/institution-identity-candidates/{candidate_id}`

The decision requires a reasoned review note. Confirming a candidate writes the ROR identifier and a confirmed identity state to the linked local TTO/institution profile. The database prevents multiple confirmed ROR candidates for the same local record. Rejecting a candidate does not create a confirmed identity. These controls apply only to registry identity; they do not confer authority over patents, inventions or licensing.


## Global institution directory and licensing marketplace

Migration 051 adds a global ROR-backed institution cache and structured licensing listing fields: field of use, target territories, indicative terms, institution contact URL and publication status.

New endpoints:
- `POST /v1/technology-intelligence/organisations/{org_id}/global-institution-directory/search` — search the public ROR registry, return and cache organisation identity, aliases, type, country, city and official website where present. Query provenance is recorded in the tenant's public-data query log.
- `PATCH /v1/technology-intelligence/organisations/{org_id}/technology-transfer-listings/{listing_id}/publication` — tenant member controls draft/published/withdrawn state.
- `GET /v1/technology-intelligence/organisations/{org_id}/licensing-marketplace` — browse published listings within the tenant workspace, filter by keyword, country and licensing model.

Listing creation now accepts field of use, target territories, indicative commercial terms and an institutional contact URL. New listings remain draft by default. Publishing controls visibility only; it is not evidence of institutional endorsement, rights ownership or actual licensing availability. The marketplace is currently tenant-scoped; a cross-tenant public marketplace requires institution opt-in, publication consent, moderation, and access-control design before implementation.


### Publication safeguards

Publishing a licensing listing now requires the linked TTO profile to have both institution-confirmed evidence status and a human-confirmed ROR identity. Otherwise the API returns a conflict and keeps the listing unpublished. This is an initial workflow gate; it does not independently prove the person operating the account has authority to bind the institution, nor does it validate patent title or actual availability. A dedicated institution-admin verification and delegated-authority process remains necessary.


## Global patent portfolio intelligence

Migration 052 adds tenant-scoped patent portfolio evidence snapshots linked to existing IP asset records. New endpoints:

- `POST /v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-intelligence/refresh`
- `GET /v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-intelligence`

The refresh operation uses the existing USPTO ODP adapter to retrieve application bibliographic data, recorded assignment transactions, domestic continuity and foreign-priority relationships, and CPC/IPC technology classifications. It stores timestamped, source-linked snapshots rather than overwriting the asset's recorded legal or ownership status. The response includes transparent portfolio signals and limitations.

The family response is limited to the USPTO domestic continuity and foreign-priority data exposed by ODP; it is not a comprehensive global family graph. Assignment data is not a chain-of-title opinion. No automatic expiry, legal-status or ownership conclusion is made. European Patent Office OPS and WIPO adapters remain separate future integrations.


### Portfolio intelligence dashboard

The Technology Transfer Exchange dashboard now includes a Patent Portfolio Intelligence panel. It loads patent-application assets from the tenant IP register and lets a user refresh USPTO evidence for each asset with a recorded application number. The panel surfaces assignment, continuity, foreign-priority and classification counts from the saved snapshot. It does not overwrite local legal or ownership status fields.


## European Patent Office OPS integration

The EPO OPS adapter uses OAuth 2.0 client credentials. Configure `EPO_OPS_KEY` and `EPO_OPS_SECRET` from an application registered in the EPO Developer Portal. The adapter requests a token from the EPO OPS v3.2 token endpoint and retrieves the family response with bibliographic and legal data using the publication identifier in DOCDB format.

Endpoint:

- `POST /v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/epo-ops/refresh`

Optional query parameter: `publication_number`. If omitted, the IP asset's recorded publication number is used. The response and timestamped snapshot preserve family members and legal-event records, with source provenance. It does not automatically update the asset's legal status or ownership.

Provider status endpoint:

- `GET /v1/patent-intelligence/organisations/{org_id}/providers`

WIPO PATENTSCOPE remains catalogued as a research portal, not a general public search API adapter. No WIPO API connectivity is claimed.

EPO documentation: https://www.epo.org/en/searching-for-patents/data/web-services/ops


## Patent monitoring and change events

Migration 054 adds tenant-scoped monitoring watches and an append-only change-event ledger. Users can configure USPTO ODP or EPO OPS watches for an IP asset, set a cadence from 24 to 2160 hours, invoke a check, review detected source-record differences and acknowledge events.

API:
- `POST /v1/patent-intelligence/organisations/{org_id}/monitor-watches?ip_asset_id={uuid}`
- `GET /v1/patent-intelligence/organisations/{org_id}/monitor-watches`
- `POST /v1/patent-intelligence/organisations/{org_id}/monitor-watches/{watch_id}/check`
- `GET /v1/patent-intelligence/organisations/{org_id}/monitor-events?unacknowledged_only=true`
- `PATCH /v1/patent-intelligence/organisations/{org_id}/monitor-events/{event_id}/acknowledge`

Detected changes include family members added/removed, new EPO legal-event records, changes in USPTO assignment evidence and provider failures. A first check creates a baseline. A watch's cadence is stored, but automatic recurring execution requires a separately configured scheduler/worker; the current dashboard supports manual checks. A provider response omission is not proof that a right has lapsed or ceased to exist. All alerts require human review against authoritative national registers.


### Monitoring operations and alert review

Migration 054 introduces monitoring subscriptions and a tenant-isolated change-event ledger. The dashboard lets an organisation create USPTO or EPO watches for an IP asset, set a polling cadence, manually run checks, review unacknowledged events and acknowledge reviewed items.

The current implementation stores the requested cadence and computes each watch's next due timestamp. It does not yet run background polling automatically; deployment must connect a scheduler/worker to due watches. Event detection compares provider snapshots and records evidence changes. It does not infer patent lapse, enforceability, ownership transfer or expiry from missing records. Human review against authoritative national registers remains required.


## Patent portfolio risk and commercial readiness assessment

Migration 055 adds immutable, timestamped assessment snapshots for each tenant IP asset. The API computes two transparent screening indicators:

- **Portfolio risk score (0–100):** weighted from recorded legal status, ownership evidence, recorded expiry proximity, snapshot review status and monitoring-event severity.
- **Commercial readiness score (0–100):** based on legal/ownership evidence completeness, presence of source-backed technical snapshots, valuation scenario records and basic jurisdiction/technology metadata.

Endpoints:
- `POST /v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-assessment`
- `GET /v1/patent-intelligence/organisations/{org_id}/portfolio-assessments`
- `GET /v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-assessments`

The response includes component scores, evidence summary and limitations. Unknown expiry is not treated as a long remaining term. Missing source evidence produces an insufficient-evidence band rather than an implied low risk. Scores are screening indicators only; they do not determine patent validity, enforceability, ownership, freedom to operate, market demand, commercial value or investment suitability. Legal and ownership fields are tenant-recorded assertions unless separately verified.
