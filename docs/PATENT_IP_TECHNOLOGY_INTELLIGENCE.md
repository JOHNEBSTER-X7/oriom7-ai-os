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
