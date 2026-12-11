# ORIOM7 Academic Metadata Discovery Connectors v2

## New discovery adapters

### OpenAlex
- Route: `GET /v1/catalog/discover/openalex?q=...&limit=...`.
- Searches scholarly works and normalises OpenAlex work ID, DOI, title, publication date, type, author names, citation count, primary source and open-access status.
- Configure `ORIOM7_OPENALEX_API_KEY` in the backend secret manager. Current OpenAlex documentation recommends/uses API keys for meaningful use and cursor paging; never put the key in browser code.
- API list requests are capped at 25 results. ORIOM7 serialises calls across instances sharing PostgreSQL.
- Open-access status is metadata only; it does not by itself establish redistribution rights for article files.

### Semantic Scholar
- Route: `GET /v1/catalog/discover/semantic-scholar?q=...&limit=...`.
- Normalises paper ID, title, publication date/year, DOI, arXiv and PubMed identifiers, authors, venue, citation count and reference count.
- Configure `ORIOM7_SEMANTIC_SCHOLAR_API_KEY` when available. Without a key, requests remain conservatively throttled; with a key, the connector uses a one-request-per-second interval consistent with the introductory authenticated rate limit.
- Results are capped at 20 and no abstracts or article files are copied.

### PubMed / NCBI E-utilities
- Route: `GET /v1/catalog/discover/pubmed?q=...&limit=...`.
- Uses ESearch followed by ESummary to retrieve PubMed IDs and bibliographic metadata, including DOI, title, authors, journal and display publication date.
- Optional secrets: `ORIOM7_NCBI_API_KEY` and `ORIOM7_NCBI_EMAIL`.
- The shared PostgreSQL throttle uses a conservative interval of 0.36 seconds without an API key and 0.12 seconds with a key, below the documented 3 requests/second and 10 requests/second ceilings respectively.
- Results are capped at 25. Abstracts and article text are not copied.

## Shared operational controls

All three providers use the shared `external_api_rate_limits` table created by migration 020 and PostgreSQL advisory locks. This coordinates the request interval across API processes that share the same database. HTTP 429 responses are surfaced with provider and Retry-After information; the API does not retry aggressively or silently bypass provider limits.

## ORCID: intentionally gated

ORCID public API credentials are restricted to non-commercial use. ORIOM7 is intended to become a commercial technology platform, so the public API must not be used as a production commercial integration. A future ORCID integration requires an appropriate ORCID Member API/organisational agreement and user-authorised OAuth flows. The ORCID provider remains a catalogue entry only; no ORCID API calls are made by this release.

## Routes summary

- `GET /v1/catalog/discover/arxiv`
- `GET /v1/catalog/discover/crossref`
- `GET /v1/catalog/discover/openalex`
- `GET /v1/catalog/discover/semantic-scholar`
- `GET /v1/catalog/discover/pubmed`

Discovery endpoints return candidate metadata only and do not automatically persist records. An operator reviews results and uses the metadata import endpoint to persist records. Full-text ingestion, PDF downloading, paywall bypass and automated article redistribution are outside this connector scope.

## Configuration and verification

Store API keys in the deployment secret manager. Never expose them in frontend bundles, logs or query strings outside the provider's required API contract. Run `pytest -q` from `services/api`; test provider responses with mocked fixtures; then verify throttling and migration 020 in a staging PostgreSQL environment. Live-provider checks must observe each provider's current terms, limits and 429 responses.

## Official provider documentation

- OpenAlex API: https://help.openalex.org/api/
- OpenAlex authentication and rate limits: https://help.openalex.org/api/authentication/
- Semantic Scholar API: https://api.semanticscholar.org/api-docs
- NCBI E-utilities usage: https://eutilities.github.io/site/API_Key/usageandkey/
- ORCID Public API terms and scope: https://info.orcid.org/what-is-orcid/services/public-api/