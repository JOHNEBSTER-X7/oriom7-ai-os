# Anna's Archive (.mx) — Source Assessment and Integration Gate

## Decision

Register `https://annas-archive.mx/` as an **untrusted, unverified discovery-source candidate only**. It is not an active ORIOM7 connector, approved provider, trusted source, or authorised content repository.

This is a source-registry placeholder and policy assessment. It does not crawl the site, download files, scrape search results, ingest book or paper contents, bypass access controls, or claim that the domain is operated by the original Anna's Archive project.

## Why integration is gated

Before any technical connection, ORIOM7 must independently establish:

1. **Domain authenticity:** evidence that the domain is controlled by the organisation or operators it claims to represent. Similar branding or a homepage claim is insufficient.
2. **Operator and service status:** identifiable operator, stable service status, security contact and a verifiable operational history.
3. **Permitted access method:** documented API or other expressly permitted access route; current terms, robots policy, rate limits and restrictions reviewed.
4. **Item-level rights:** lawful basis for every field and any content proposed for retention, indexing, display, redistribution, commercial use or model processing.
5. **Security:** HTTPS and certificate checks, redirect validation, SSRF protection, malware-safe handling, bounded responses, no executable downloads, and prompt-injection isolation.
6. **Privacy and compliance:** assessment of personal data, takedown/correction procedures, jurisdictional exposure and retention obligations.

A source's availability on the public internet, or a metadata record's presence in a catalogue, does not establish copyright permission or a right to redistribute a file.

## Current ORIOM7 treatment

- Registry ID: `annas_archive_mx`
- Canonical candidate URL: `https://annas-archive.mx/`
- Connector status: `proposed`
- Trust level: `untrusted_unverified`
- Enabled: `false`
- Access method: `unverified_external_site_no_connector`
- Permitted activity now: retain the source assessment and allow human review of the candidate's identity and legal status.
- Prohibited activity now: automated crawling, scraping, bulk metadata harvesting, downloading, full-text indexing, mirroring, paywall/access-control circumvention, and treating its records as verified or licensed.

## Preferred ORIOM7 research workflow

For books and scholarly literature, prioritise established metadata and openly licensed sources already represented in ORIOM7's academic-source architecture. Use Crossref, OpenAlex, Semantic Scholar, PubMed and arXiv discovery adapters where applicable. Expand through sources such as CORE, DOAJ, Open Library, Google Books, Internet Archive, OpenStax and institutional repositories only after reviewing each provider's current API terms, access conditions and item-level rights.

For every returned candidate, preserve provider identity, canonical URL, persistent identifiers (ISBN/DOI where available), author, publication date, language, access status, licence/rights basis, retrieval timestamp and verification status. Keep metadata discovery distinct from acquisition of full text.

## Activation checklist

No implementation may move beyond `proposed` until an authorised reviewer records evidence for domain authenticity, operator identity, permitted access, commercial-use terms, item-level rights, security and privacy review. If any of these cannot be established, keep the source disabled or retire the candidate.

## Acceptance criteria for a future connector

- Uses a documented, permitted API or access method.
- Has explicit provider-specific rate limits and bounded timeouts.
- Validates URLs and blocks private-network/loopback destinations and unsafe redirects.
- Normalises metadata into ORIOM7's canonical resource envelope.
- Deduplicates by ISBN, DOI and canonical URL without conflating editions.
- Stores only metadata and content permitted by the applicable rights basis.
- Displays source attribution, access status and uncertainty to users.
- Supports provider pause, takedown, correction and audit logging.
- Includes mocked tests, staging verification and a documented operator approval before production enablement.

## Status

**Not connected. Not crawled. Not enabled.** This document records the integration decision and the evidence required before reconsideration.
