# Global Technology & Innovation Intelligence

## Implemented discovery API

- `GET /v1/technology-intelligence/providers`
- `POST /v1/technology-intelligence/organisations/{org_id}/discover`
- `POST /v1/technology-intelligence/organisations/{org_id}/commercialisation-discovery`
- `POST /v1/technology-intelligence/organisations/{org_id}/institution-network-discovery`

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
