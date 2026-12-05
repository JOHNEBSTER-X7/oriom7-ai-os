# ORIOM7 Vibe Coding & Developer API Discovery

## Purpose
A searchable, evidence-backed catalogue of vibe-coding products and the developer interfaces they expose. Indie Hackers is an initial discovery source; official vendor documentation is authoritative for API facts.

## Initial sources
- https://www.indiehackers.com/vibe-coding-tools
- https://www.indiehackers.com/ai-coding-tools
- Snapshot: 2026-12-05
- Seed records: 30

## Data and indexing rules
1. Preserve source listing and retrieval date on every record.
2. Resolve each product to its official vendor website before extracting API details.
3. Treat public API, SDK, CLI, MCP server, IDE extension, webhook and integration as separate interface types.
4. Record official API documentation, OpenAPI/Swagger specs, GraphQL schemas, SDK repositories, auth methods, scopes, rate limits, pricing constraints, versioning and deprecation status where published.
5. Never infer that a public API exists from an MCP server, CLI, IDE plugin, integration marketplace or marketing claim.
6. Every verified fact must retain an official source URL, retrieval timestamp and evidence excerpt/content hash.
7. Respect robots.txt, terms, copyright, rate limits and access controls. Prefer official docs, feeds and permitted pages; do not bypass login or anti-bot controls.
8. Keep discontinued products discoverable but label lifecycle status.
9. Deduplicate by canonical vendor/product identity; retain aliases and source-specific names.
10. Re-crawl on a configurable schedule and track documentation/API changes and deprecations.

## Suggested record model
- identity: id, canonical_name, aliases, vendor, official_website_url
- discovery: source_id, source_url, discovered_at, source_snapshot
- classification: category, tags, supported platforms, deployment model, license
- interfaces: public_api, sdk, cli, mcp, ide_extension, webhook, integrations
- api: docs_url, spec_url, protocol, auth, scopes, rate_limits, pricing, version, lifecycle
- evidence: source_url, source_type, retrieved_at, excerpt, content_hash, confidence, reviewer_status
- operations: last_checked_at, next_check_at, status, change_log

## ORIOM7 integration
- Register Indie Hackers as a discovery source in the existing source registry.
- Normalize products into the catalogue schema.
- Resolve official vendor sources and crawl permitted public documentation.
- Extract structured API facts and attach passage-level evidence.
- Index product descriptions and documentation in the existing PostgreSQL lexical index and optional pgvector semantic index.
- Link vendors, products, APIs, SDKs, models, repositories and protocols in the existing evidence-linked knowledge graph.
- Expose facets for category, interface type, API availability, open source, self-hosted, platform, pricing and lifecycle.
- Return citations and verification labels in search results.

## API status vocabulary
verified_public; verified_partner_or_enterprise; mcp_only; cli_only; sdk_only; integration_only; no_public_api_found; unverified; deprecated; discontinued.

## Acceptance criteria
- All source-listed products are represented, including discontinued products with lifecycle labels.
- Each product has a canonical vendor identity or an explicit unresolved state.
- Every API/SDK/spec claim has an official evidence URL and retrieval timestamp.
- Search supports product, capability, interface, vendor and lifecycle filters.
- No credentials, private endpoints or undocumented internal APIs are stored.
- Ingestion is idempotent and preserves historical versions and evidence.

## Seed status
The JSON seed contains discovery metadata only. API availability is deliberately marked unverified until official vendor documentation is checked.
