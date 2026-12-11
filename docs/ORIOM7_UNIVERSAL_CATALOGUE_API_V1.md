# ORIOM7 Universal Catalogue API

Apply `services/api/migrations/019_universal_technology_catalogue.sql` after migrations 001–018. It seeds 60 technology domains and 36 academic/research provider records.

## Routes

Authenticated read routes:
- `GET /v1/catalog/domains`
- `GET /v1/catalog/providers` (optional `status` filter)
- `GET /v1/catalog/resources` (filters: `q`, `resource_type`, `domain_id`, `provider_id`, `access_status`, `limit`, `offset`)
- `GET /v1/catalog/resources/{resource_id}`

Operator-only import route:
- `POST /v1/catalog/resources/import` with `X-ORIOM7-INGESTION-TOKEN`; accepts 1–100 metadata records.

## Rights and security

The importer is metadata-only. It rejects full-text payload keys, requires HTTPS canonical URLs, validates provider and taxonomy IDs, and records explicit access/rights metadata. Provider records in the seed migration are proposed catalogue entries, not active API connectors. Each connector requires separate review of official API documentation, commercial terms, rate limits, attribution, retention and reuse rights.

## Limitations

No provider connector is activated by this migration. No full-text crawler or PDF downloader is added. No automatic claim verification, researcher identity merge or journal quality ranking is performed. Search is title/summary PostgreSQL full-text search, not semantic ranking. Apply and test the migration in staging before deployment.