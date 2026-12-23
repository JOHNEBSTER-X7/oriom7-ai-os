# Patent, IP & Technology Intelligence

## Implemented: USPTO Open Data Portal search

The tenant-scoped API exposes:

- `GET /v1/patent-intelligence/providers`
- `POST /v1/patent-intelligence/organisations/{org_id}/search`
- `GET /v1/patent-intelligence/organisations/{org_id}/applications/{application_number}`
- `GET /v1/patent-intelligence/organisations/{org_id}/applications/{application_number}/assignments`
- `GET /v1/patent-intelligence/organisations/{org_id}/applications/{application_number}/family`
- `GET /v1/patent-intelligence/organisations/{org_id}/applications/{application_number}/technology-profile`

Configure `USPTO_ODP_API_KEY` in the API runtime. The adapter calls the official USPTO Open Data Portal patent application search endpoint using the documented `X-API-KEY` header and JSON query body. Search syntax and available fields are controlled by the current USPTO ODP API specification.

Example request body:

```json
{
  "query": "applicationMetaData.applicationTypeLabelName:Utility",
  "offset": 0,
  "limit": 25
}
```

The API also retrieves individual application bibliographic records, recorded assignment history, domestic parent/child continuity and foreign-priority relationships through the USPTO Patent File Wrapper API. It exposes a technology profile from CPC/IPC classification fields when those fields are present in the returned application record. Assignment records are exposed as returned by USPTO; they are not treated as an automatically verified chain of title. The API records the tenant, requesting subject, bounded query parameters, provider, source URL and retrieval metadata in the existing public-data audit table. The API key is read only from the server environment and is never accepted in the request body or persisted in query history.

## IP asset to corporate demand matching

The Technology Intelligence API exposes a tenant-scoped discovery screen:

- `GET /v1/technology-intelligence/organisations/{org_id}/ip-demand-matches?ip_asset_id={uuid}`
- `GET /v1/technology-intelligence/organisations/{org_id}/ip-demand-matches?demand_id={uuid}`

At least one of `ip_asset_id` or `demand_id` is required. The route compares registered IP asset metadata with active/candidate corporate demand profiles in the same organisation tenant. Its deterministic score uses exact case-insensitive shared technology keywords (15 points each, capped at 60), exact sector text (20) and exact jurisdiction/geography text (20). Results include the matched signals and recorded legal/ownership fields for review.

This is a discovery aid only. Tenant-entered legal and ownership statuses are not independently verified. A candidate match does not establish ownership, chain of title, licensing authority, freedom to operate, commercial availability, buyer mandate, available capital or willingness to transact. Jurisdiction-to-geography matching is a deliberately simple exact-text comparison and may omit relevant territories. Assets with no matching metadata signals are not returned.

## Acquisition screening linked to IP assets

Acquisition screens can now be linked directly to a registered IP asset using the optional `ip_asset_id` field on:

- `POST /v1/technology-intelligence/organisations/{org_id}/acquisition-screens`

The linked asset is checked within the requesting organisation tenant before the screen is created. Migration 056 adds the nullable IP-asset reference to acquisition screens. The acquisition-screen listing returns the latest saved patent portfolio risk and commercial-readiness assessment for a linked asset, when one exists.

The analyst-entered acquisition score remains separate from the portfolio assessment: the former is a weighted 0–100 screening rubric, while the latter is an evidence/completeness indicator calculated from recorded asset fields and provider snapshots. Neither is a valuation, legal opinion, due-diligence conclusion or investment recommendation. A missing portfolio assessment is returned as missing evidence, not as a zero-risk result.

## Provider roadmap

- **USPTO ODP:** adapter implemented; requires a valid deployment API key and live verification.
- **EPO Open Patent Services:** catalogued, not connected. Requires registration, OAuth credentials, quota and XML response handling.
- **WIPO PATENTSCOPE:** research portal/catalogue entry only. WIPO describes programmatic access for selected document retrieval use cases; no general-purpose search adapter is claimed.

## Important limitations

This release provides patent application discovery, not a legal opinion. It does not establish current enforceability, ownership, assignment chain, patent family completeness, claim scope, infringement, validity, novelty, patentability, trademark clearance or freedom to operate. Search results must be checked against the relevant official register and reviewed by qualified IP counsel before commercial decisions.

The family endpoint exposes the available USPTO continuity and foreign-priority relationships for one application; it is not a complete international family graph. Cross-jurisdiction family resolution, inventor disambiguation, independent assignee entity resolution, trademark search, licensing marketplace, citation network and research-to-commercialisation scoring are not yet implemented. Classification extraction is limited to CPC/IPC fields present in the retrieved USPTO record; it does not infer classifications.

## Validation and deployment

Unit tests are authored but have not been executed in this environment. The USPTO adapter has not been live-tested because deployment credentials are not available here. Database migrations are unchanged by this feature; the audit write depends on migration 037 being applied first. No CI, build, merge or production deployment is claimed.

## Official documentation

- USPTO ODP getting started: https://data.uspto.gov/apis/getting-started
- USPTO ODP API specification: https://data.uspto.gov/swagger/index.html
- USPTO Patent File Wrapper API catalogue (including application, continuity, assignment and foreign-priority data): https://catalog.data.gov/dataset/open-data-portal-odp-patent-file-wrapper-pfw-api-search-application-data-continuity-docume
- USPTO ODP API syntax and Swagger: https://data.uspto.gov/swagger/index.html
- EPO OPS: https://www.epo.org/en/searching-for-patents/data/web-services/ops
- WIPO PATENTSCOPE: https://www.wipo.int/en/web/patentscope

## Consolidated commercialisation intelligence

The tenant-scoped endpoint
`GET /v1/technology-intelligence/organisations/{org_id}/commercialisation-intelligence`
provides a single analyst view over technology-readiness projects, technology opportunities, corporate demand profiles, IP assets, latest available IP portfolio assessments and acquisition screens.

Optional query parameters:
- `sector`: exact case-insensitive sector filter.
- `keyword`: title, description, organisation or technology-keyword search (where supported by the source record).
- `limit`: maximum records returned per category (1–100; default 25).

The response preserves each source category rather than merging unlike records into a synthetic score. Source records retain their own evidence and workflow statuses. IP assets and acquisition screens expose the latest stored portfolio assessment when one exists.

This is a consolidated tenant portfolio view, not a global discovery engine or a cross-category investment ranking. It only aggregates records already present in the tenant. It does not establish IP ownership, chain of title, licensing authority, freedom to operate, buyer intent, willingness to transact, investor interest, grant eligibility or funding availability. User-entered evidence/readiness statuses and portfolio scores require independent validation before material commercial, legal or investment decisions. Missing evidence is not proof of low risk or lack of potential.

## Expanded UK and European commercialisation discovery

The existing endpoint
`POST /v1/technology-intelligence/organisations/{org_id}/commercialisation-discovery`
now supports additional source families:

- UKRI Gateway to Research: research-funding records via the existing v3 adapter (`include_ukri_awards`, enabled by default).
- CORDIS EURIO: EU research-project and participant organisation candidates (`include_cordis_projects`, enabled by default; optional two-letter `country_code` filter).
- UK Companies House: company-register candidate matches (`include_uk_company_candidates`, disabled by default; requires `COMPANIES_HOUSE_API_KEY`).

The existing NIH Reporter and US Simpler.Grants.gov search options remain available. Each successful source query is written to the tenant public-data query audit table with provider, query type, parameters, response metadata, result count and source URL. Provider failures are returned as per-provider limitations rather than suppressing successful results from other sources.

These sources have different meanings: UKRI and NIH records are research-award history; CORDIS records describe EU project participation; Companies House results identify registered companies. None proves an active spinout, current institutional affiliation, IP ownership, commercial availability, investor interest or grant eligibility. Company search is deliberately opt-in because searching a technology phrase in a company register may produce broad or weak identity candidates. The endpoint does not yet perform automated cross-source entity resolution or verify TTO authority.

## Institution and spinout candidate discovery network

A dedicated endpoint is available:

`POST /v1/technology-intelligence/organisations/{org_id}/institution-spinout-discovery`

Request fields:
- `topic` (required): research or technology theme.
- `country_code` (optional): two-letter country code for CORDIS participant filtering.
- `include_company_candidates` (optional; default false): include UK Companies House candidate matches; requires `COMPANIES_HOUSE_API_KEY`.
- `limit` (1–50; default 20): per-source result limit.

The endpoint searches UKRI Gateway to Research organisation and outcome resources, CORDIS EURIO project participants, and optionally Companies House. Successful queries are audited in the tenant public-data query log. Provider failures are isolated and returned in `limitations`.

The output is deliberately labelled as discovery candidates. UKRI organisation/outcome records and CORDIS project participation do not establish a university spinout, active institutional affiliation or current partnership. Companies House records do not prove that a company is a spinout or owns a technology. The endpoint does not resolve researcher identities across sources, prove inventorship, verify IP title or licensing authority, or confirm commercial availability. Those checks require direct institutional and rights-holder confirmation plus authoritative IP records.

## Researcher and inventor candidate discovery

A new endpoint is available:

`POST /v1/technology-intelligence/organisations/{org_id}/researcher-inventor-discovery`

Request:
- `topic` (required): research or technology theme.
- `institution_openalex_id` (optional): restrict results to an OpenAlex institution identifier.
- `from_year` (optional): earliest publication year.
- `limit` (1–50; default 20).

The endpoint searches OpenAlex works, groups publication author records by OpenAlex author ID, and returns observed publication affiliations and linked works. ORCID identifiers are included when supplied by OpenAlex. The query is audited in the tenant public-data query log.

This is publication-author candidate discovery, not a verified researcher directory. An OpenAlex author record or publication affiliation does not prove legal identity, current employment, inventorship, patent ownership, institutional endorsement or willingness to commercialise. ORCID matching and patent-inventor comparisons are not automatically performed by this endpoint; identity and rights verification must occur independently before outreach or commercial decisions.

## Patent inventor candidate extraction

A USPTO application-level endpoint is available:

`GET /v1/patent-intelligence/organisations/{org_id}/applications/{application_number}/inventor-candidates`

It reads the existing USPTO ODP application bibliographic response, extracts records under inventor-labelled fields when present, preserves each source record, and audits the extraction. The response labels records as `provider_record_unverified`.

This is not a legal inventorship determination. Provider response coverage and field naming may vary; an empty result does not establish that an application has no inventors. The endpoint does not automatically match patent inventor names to OpenAlex or ORCID author records, and it does not create relationship-graph edges. Identity, inventorship, affiliation, ownership and licensing authority must be reviewed independently. Assignment history remains a separate source of ownership evidence.

## Researcher-to-patent-inventor candidate comparison

A comparison endpoint is available:

`POST /v1/patent-intelligence/organisations/{org_id}/researcher-inventor-comparison`

Request fields:
- `application_number`: USPTO application identifier.
- `researcher_name`: supplied researcher name.
- `openalex_author_id` (optional): source identifier for the researcher candidate.
- `orcid` (optional): syntactically validated ORCID identifier.

The endpoint retrieves USPTO inventor-labelled records and compares their names with the supplied researcher name using normalised exact full-name equality. It reports candidate matches separately from non-matches and audits the comparison. It does not use fuzzy matching, retrieve or validate the ORCID record, or create graph edges.

An exact name match is not identity resolution and does not prove inventorship, employment, affiliation, ownership or licensing authority. Homonyms and name changes can create false positives or false negatives. A qualified reviewer must inspect authoritative identity, institutional and patent prosecution evidence before confirming any relationship.

## ORCID public researcher profile integration

A tenant-scoped endpoint is available:

`POST /v1/technology-intelligence/organisations/{org_id}/orcid-public-profile`

Request:
`{"orcid":"0000-0002-1825-0097"}`

Configure `ORCID_PUBLIC_API_TOKEN` in the API runtime. The adapter calls the ORCID Public API v3 record endpoint using a bearer token and requests JSON. It validates the ORCID checksum before making the request.

The response extracts public name and other-name fields, biography, researcher URLs, employment summaries, education summaries and works where present. The query is audited in `oriom7_public_data_queries`. Only public record fields are returned; private or restricted fields are not accessible through this integration.

An ORCID identifier and profile are not proof of legal identity, current employment, patent inventorship, IP ownership or institutional authority. Profile information may be user- or trusted-party supplied, incomplete or outdated. Check current affiliation directly with the institution and verify patent and rights evidence separately. The endpoint does not automatically link the ORCID record to OpenAlex or create graph edges.

## OpenAlex–ORCID researcher identity reconciliation

A tenant-scoped comparison endpoint is available:

`POST /v1/technology-intelligence/organisations/{org_id}/researcher-identity-reconciliation`

Request:
`{"openalex_author_id":"https://openalex.org/A123456789","orcid":"0000-0002-1825-0097","works_limit":50}`

The endpoint retrieves the OpenAlex author record and a bounded set of that author's works, then retrieves the ORCID public record. It reports whether the OpenAlex author record contains the exact supplied ORCID identifier and whether DOI identifiers overlap between the returned OpenAlex works and ORCID works. It records the source URLs and audits the reconciliation in the tenant public-data query log.

Classifications are deliberately limited to:
- `provider_identifier_link_match`: OpenAlex contains the same ORCID identifier.
- `publication_identifier_overlap_only`: one or more DOI identifiers overlap, without an exact ORCID link in the OpenAlex author record.
- `insufficient_cross_source_linkage_evidence`: neither linkage signal was observed.

These are evidence classifications, not identity confidence scores or legal identity decisions. Provider data may be incomplete, stale or incorrectly attributed. DOI overlap links publication records, not necessarily a natural person. Name similarity is not used as a decision signal. Observed institutions do not prove current employment. The endpoint does not create graph edges, identify inventors or establish IP rights. Manual identity, affiliation and rights review remains required.

## Global researcher identity review workflow

Migration `057_researcher_identity_review_workflow.sql` adds tenant-scoped candidate and review-event tables.

Endpoints:
- `POST /v1/technology-intelligence/organisations/{org_id}/researcher-identity-reviews` — create a review candidate with one or both provider identifiers, evidence JSON and source URLs.
- `GET /v1/technology-intelligence/organisations/{org_id}/researcher-identity-reviews` — list candidates, optionally filtered by review status.
- `POST /v1/technology-intelligence/organisations/{org_id}/researcher-identity-reviews/{review_id}/decision` — record a reviewer decision and additional evidence.
- `GET /v1/technology-intelligence/organisations/{org_id}/researcher-identity-reviews/{review_id}/events` — retrieve the review event history.

Review states are `pending`, `needs_more_evidence`, `confirmed` and `rejected`. Decisions are tenant-scoped, use a row lock and transaction, and append an event record containing actor, prior/new state, notes and evidence delta. Review confirmation means only that an authorised tenant user recorded a review decision; it is not independent proof of legal identity, current employment, inventorship, patent ownership, licensing authority or institutional endorsement.

Candidate creation does not create relationship-graph edges. Evidence is stored as supplied and is not independently authenticated by this workflow. The review event table is append-only by application convention; database grants should restrict application roles to INSERT/SELECT on that table and deny UPDATE/DELETE.

## Global researcher–inventor–institution relationship graph

Migration `058_researcher_relationship_intelligence_graph.sql` adds a dedicated, tenant-scoped relationship-edge table. It is separate from the patent relationship graph because the latter has a fixed node taxonomy that does not include researchers, publications, departments, laboratories or funding programmes.

Endpoints:
- `POST /v1/technology-intelligence/organisations/{org_id}/researcher-relationships` — propose an evidence-linked relationship.
- `GET /v1/technology-intelligence/organisations/{org_id}/researcher-relationships` — query relationship proposals and recorded relationships.

Supported relationship types include affiliation, employment, education, authorship, inventorship, patent filing, TTO transfer, founding, collaboration, funding and commercialisation. Supported object types include institutions, departments, laboratories, TTOs, patents, publications, companies, funding programmes, research projects and technologies.

Every edge must reference a tenant-owned researcher identity review and use an identifier recorded on that review. Rejected candidates cannot be linked. A confirmed review produces the `tenant_reviewed` status; other candidates remain `review_candidate`. This status records a tenant review decision only and does not independently verify the underlying fact. Institution- and rights-holder-confirmed statuses are reserved for future evidence-governed review operations and are not automatically assigned.

No public graph exposure, cross-tenant traversal or automatic edge generation is enabled. Relationship evidence is stored as submitted and must be checked against authoritative institutional, patent, publication and rights records before operational reliance.

## Researcher-to-commercialisation opportunity matching

A tenant-scoped discovery endpoint is available:

`GET /v1/technology-intelligence/organisations/{org_id}/researcher-commercialisation-matches`

Optional parameters:
- `review_id`: limit matching to one researcher identity review.
- `limit`: maximum returned matches (1–100; default 50).

The engine considers only researcher identity reviews with status `confirmed` and relationship edges with evidence status `tenant_reviewed`, `institution_confirmed` or `rights_holder_confirmed`. It extracts terms from relationship labels and identifiers for technology, research project, publication, patent and laboratory edges, then compares those terms against exact case-insensitive technology keywords on active/candidate corporate demand profiles and open technology opportunities.

The score is a simple discovery indicator: 25 points per shared exact keyword, capped at 75. Each result includes the researcher review, commercial target, shared keyword basis and relationship evidence.

This is tenant-local discovery, not a global marketplace or an assertion of researcher availability, interest, capacity, institutional endorsement, buyer intent or commercial fit. A tenant-confirmed identity review and tenant-reviewed edge are not independent verification. The endpoint does not contact parties, create partnerships, or generate new relationship edges.

## Institution technology capability discovery

The tenant-scoped endpoint

`POST /v1/technology-intelligence/organisations/{org_id}/institution-technology-capability-discovery`

accepts:
- `institution_openalex_id`: OpenAlex institution identifier.
- `topic`: research or technology query.
- `from_year`: optional earliest publication year.
- `limit`: 1–50 returned works.

It queries OpenAlex works filtered to the selected institution and topic, then groups observed publication topics into capability candidates. Each topic reports its publication count, distinct author-record count and sample work identifiers. The source query and result metadata are recorded in the tenant public-data audit table.

These are bibliographic signals only. They do not establish current laboratory capability, researcher employment, institutional endorsement, technology readiness, patent ownership, licensing availability or authority to negotiate. OpenAlex coverage and affiliation metadata may be incomplete or stale. This endpoint does not discover TTO contact details or contact institutions.

## Technology-transfer office discovery and directory reconciliation

The endpoint

`POST /v1/technology-intelligence/organisations/{org_id}/technology-transfer-office-discovery`

accepts a research/technology query, optional two-letter country code and result limit (1–50). It searches OpenAlex institution records, then reconciles candidate institution names against the requesting tenant's existing `oriom7_technology_transfer_offices` directory.

Each result includes the institution's OpenAlex identifier, ROR identifier where supplied, country, institution type, official homepage URL, observed research metrics, any exact-normalised tenant directory match, and suggested search phrases for locating technology-transfer, innovation, enterprise or knowledge-exchange offices. The provider query is recorded in the tenant public-data audit table.

This is an institution discovery and directory reconciliation workflow, not an authoritative global TTO registry. OpenAlex does not supply verified TTO contact details through this endpoint. The implementation deliberately does not infer TTO URLs, email addresses, phone numbers or licensing contacts from the institution homepage. A tenant directory match is not proof of current office status or institutional authority. Confirm the office, contact route, licensing authority and mandate using official institutional sources before outreach or reliance.

## Institution venture and spinout portfolio candidate discovery

The endpoint

`POST /v1/technology-intelligence/organisations/{org_id}/institution-venture-portfolio-discovery`

accepts an institution name, optional country code, a company-candidate inclusion flag and a result limit (1–50). It searches UK Companies House for name-based company candidates when enabled and searches UKRI Gateway to Research outcomes using the institution name. Each successful provider query is recorded in the tenant public-data query audit table. Provider failures are isolated and returned in `limitations`.

The results are deliberately described as institution-association candidates. A Companies House name match or UKRI research outcome does not establish that a company is a university spinout, institution-owned, institution-backed, endorsed, or authorised to commercialise a research result. Company-register matches may be weak or coincidental. Confirm the company–institution relationship directly, then verify legal status, IP ownership, assignments, licence rights and any institutional equity using authoritative documents. The endpoint does not infer investment funds, accelerator membership, spinout status or fundraising intent.

## Institution innovation ecosystem discovery

The tenant-scoped endpoint

`POST /v1/technology-intelligence/organisations/{org_id}/institution-innovation-ecosystem-discovery`

accepts an institution name, optional country code, source inclusion flags and a bounded result limit. It can retrieve UKRI Gateway to Research funding records and outcomes, CORDIS project candidates, optional Companies House company-name candidates, and exact-name matches in the tenant's existing technology-transfer-office directory. Successful public-provider queries are audited in `oriom7_public_data_queries`; provider failures are isolated in the response's `limitations` array.

This endpoint is a public-record discovery aggregator, not a verified university investment or spinout database. Research awards and project participation do not prove investment in a company. Company-name matches do not prove institutional affiliation. A tenant TTO directory entry is not independent confirmation. The endpoint does not claim to discover verified university-affiliated venture funds, institutional investment mandates, accelerator/incubator membership, venture studio participation or spinout equity holdings. Confirm these directly using current official institutional and company records, and verify IP chain of title and licensing authority separately.

## Global institutional venture and investment directory

Migration 059 creates the tenant-scoped `oriom7_institutional_venture_entities` directory. It stores university venture funds, institutional investment programmes, corporate venture relationships, accelerators, incubators, venture studios, endowment investment vehicles and spinout portfolios. Records include institution/entity names, jurisdiction, country, website, investment stages, sector and geography focus, mandate summary, source URL, source-check timestamp, evidence status and notes.

Tenant members with write permission can create records using:

`POST /v1/technology-intelligence/organisations/{org_id}/institutional-venture-entities`

Tenant members can search and filter records using:

`GET /v1/technology-intelligence/organisations/{org_id}/institutional-venture-entities`

Filters include institution name, entity type, country, evidence status and keyword. Results are paginated. Website and source URLs must use HTTP or HTTPS. List and create operations use organisation membership checks.

Evidence statuses are `unverified`, `source_recorded` and `institution_confirmed`. These are tenant-entered classifications. In particular, `institution_confirmed` is not independently authenticated by the API. Source URLs and notes are recorded for human review; the directory does not independently verify fund existence, current mandate, available capital, portfolio holdings, investment authority, eligibility, accelerator admission or institutional endorsement. Confirm details against current official institutional and fund materials before relying on them.

## Institutional investment mandate intelligence

Migration 060 creates `oriom7_institutional_investment_mandates`, linked to a tenant-owned institutional venture entity. A mandate snapshot can record investment instruments, stages, sector and geography restrictions, minimum/maximum ticket and currency, eligibility summary, application URL and status, deadline, funding-window summary, decision-process summary, publicly disclosed portfolio references, source URL, source-check timestamp and evidence status.

Create a mandate snapshot:

`POST /v1/technology-intelligence/organisations/{org_id}/institutional-venture-entities/{entity_id}/mandates`

List snapshots with optional application/evidence status filters:

`GET /v1/technology-intelligence/organisations/{org_id}/institutional-venture-entities/{entity_id}/mandates`

Both operations check organisation membership and verify that the parent entity belongs to the requesting tenant. Ticket bounds are validated and currency uses a three-letter code. Application and source URLs must use HTTP or HTTPS.

Mandates are time-sensitive snapshots, not live fund availability. Application status, eligibility, ticket size, deadlines, decision process and portfolio disclosures are supplied by tenant users and are not independently authenticated. The API does not infer capital availability, investment approval, eligibility, an open funding window or a current portfolio relationship. Recheck official fund/institution materials and record a fresh snapshot before acting.

## Institutional funding opportunity eligibility matching

The tenant-scoped endpoint

`POST /v1/technology-intelligence/organisations/{org_id}/institutional-funding-matches`

compares explicit founder/company criteria with mandate snapshots already recorded in `oriom7_institutional_investment_mandates`. Inputs include founder country, founder nationality country, incorporation country, company stage, sector, technology keywords, requested amount/currency, preferred instruments and programme-commitment wording. Closed mandates can optionally be included.

The response returns a capped indicative fit score, matching reasons, hard mismatches and unknown/unverified criteria. It uses transparent exact-text comparisons for stage, sector, technology terms, instrument and geography. Ticket comparisons require the same currency; no FX conversion is performed. Missing mandate fields are reported as unknown rather than treated as positive matches. Application status and deadlines are checked against recorded values, but are not live-refreshed.

This is a screening aid over tenant-entered data, not a legal or programme eligibility determination, funding offer, investment approval or recommendation. Founder nationality, residence, incorporation, visa/work authorisation and programme eligibility may be separate requirements. The endpoint does not contact funds, submit applications or independently verify mandate details. Confirm all requirements, deadlines, ticket sizes and available funding with the official institution before acting.
