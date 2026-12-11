# ORIOM7 Academic Metadata Discovery Connectors v1

## Implemented discovery adapters

### arXiv
- Route: `GET /v1/catalog/discover/arxiv?q=...&limit=...`.
- Uses the official Atom API query interface and parses descriptive metadata only: title, abstract metadata, authors, publication date, arXiv identifier and categories.
- Abstract metadata is descriptive metadata under arXiv's CC0 1.0 metadata terms. Article files are never downloaded or served by this adapter; individual article content remains subject to its own copyright/licence.
- Requests are limited to 20 results per call. A PostgreSQL advisory lock plus `external_api_rate_limits` state enforces at least 3.1 seconds between calls across ORIOM7 instances sharing the same database.
- The arXiv API requires no more than one request every three seconds across all machines controlled by the client. Do not bypass this limit by adding workers or deployments.

### Crossref
- Route: `GET /v1/catalog/discover/crossref?q=...&limit=...`.
- Uses the Crossref REST `/works` endpoint and returns normalised DOI, title, authors, journal/container, publisher, work type, subjects and publication date.
- Requests are capped at 25 results. An optional `ORIOM7_CROSSREF_MAILTO` environment variable adds a contact address to the HTTP User-Agent.
- Crossref abstracts and full-text content are not copied into the response. Bibliographic metadata discovery does not grant rights to reuse publisher full text.

## Discovery and persistence are separate

These routes return normalised candidate metadata; they do not automatically write results into the ORIOM7 resource catalogue. An authorised operator can review a result and submit permitted metadata through `POST /v1/catalog/resources/import`. This prevents a broad search request from silently populating the permanent index.

## Migration and configuration

Apply migrations 019 and 020 after 001–018. Migration 020 creates the shared arXiv rate-limit state. Set `ORIOM7_CROSSREF_MAILTO` where an appropriate project contact address is available. No API secrets are required for these public metadata endpoints.

## Verification and launch gates

- Run `pytest -q` from `services/api` after installing `requirements.txt` and `requirements-dev.txt`.
- Test the arXiv throttle against multiple API instances sharing one PostgreSQL database.
- Confirm Crossref's current REST API terms, User-Agent guidance and any rate-limit response before production traffic.
- Monitor provider errors and respect 429/403 responses; do not retry aggressively.
- Keep connector status at proposed/unverified until integration tests and operational checks pass.
- No bulk harvesting, full-text download, paywall bypass or provider endorsement is implied.

## Official documentation

- arXiv API User's Manual: https://info.arxiv.org/help/api/user-manual.html
- arXiv API Terms of Use: https://info.arxiv.org/help/api/tou.html
- Crossref REST API documentation: https://api.crossref.org/swagger-ui/index.html