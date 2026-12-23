# Global Technology & Innovation Intelligence

## Implemented discovery API

- `GET /v1/technology-intelligence/providers`
- `POST /v1/technology-intelligence/organisations/{org_id}/discover`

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
