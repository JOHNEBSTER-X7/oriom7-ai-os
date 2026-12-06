# ORIOM7 Global Knowledge Repositories and Universal Accessibility — Milestone 9

## Objective
Build a country-aware, language-aware knowledge repository framework for ORIOM7 and GCAOS. It is designed for worldwide coverage and use by people with different literacy levels, languages, devices, bandwidth and interaction preferences. The catalog is an extensible framework: records must not be confused with populated or verified national datasets.

## Repository dimensions
- Country repositories: ISO 3166-1 alpha-2 country key, local region, primary languages, coverage status, source counts and review dates.
- Language catalog: BCP 47 language tag, native name, script, left-to-right/right-to-left direction, evaluated text and speech capability.
- Knowledge repository catalog: domain, optional country and language scope, lifecycle status and rights policy.
- Source candidates: repository, country, language, publisher, source type, URL, documented rights basis and human review status.

Initial repository domains should include:
1. Government and corporate registries.
2. Manufacturers, suppliers, distributors and service providers.
3. Products, catalogues, specifications and standards.
4. Buyers, tenders, procurement and public contracts.
5. Trade, customs, tariffs, export controls and sanctions.
6. Ports, airports, logistics, freight and warehousing.
7. Agriculture, energy, mining, healthcare, education and other sector knowledge.
8. Local-language public information and community knowledge where rights permit.

## Accessibility by design
The product contract includes selectable language, plain-language mode, voice input/output, audio alternatives, visual and picture-supported navigation, keyboard/screen-reader support and low-bandwidth progressive enhancement. Do not infer literacy, disability, or preferred interaction mode. Important actions must retain clear text labels; icons must not be the only instruction. Preserve original source text and label machine translations until reviewed.

The existing accessibility profile already supports speech output preference, voice input/navigation, plain language, step-by-step content and preferred language. This milestone connects those existing concepts to the global knowledge model rather than duplicating profiles.

## APIs
- GET/POST /v1/global-knowledge/countries
- GET/POST /v1/global-knowledge/languages
- GET/POST /v1/global-knowledge/repositories
- GET/POST /v1/global-knowledge/sources
- POST /v1/global-knowledge/sources/{source_id}/review
- GET /v1/global-knowledge/accessibility-contract

Catalog and source candidate routes require authenticated identity and PostgreSQL. Source candidates are owner-scoped. A source is not ingested merely because it is recorded or accepted; existing controlled ingestion policy and source-host approval remain required.

## Data and safety boundaries
- A country catalog row is not proof of complete country coverage.
- A language entry is not proof of translation quality or speech recognition/synthesis capability.
- Speech and translation execution providers are not connected by this milestone.
- Human review is required for source acceptance; accepted source candidates do not bypass host-level ingestion approval, robots checks, licensing or terms.
- No unrestricted scraping, paywall/authentication bypass, data resale without rights, or automatic republication.
- Do not infer literacy or disability. Accessibility preferences are user-controlled.
- Keep original language, translation provenance, source timestamps and review state.
- No external API calls, paid data acquisition, production migration or deployment is performed.

## Rollout sequence
1. Populate country and language catalogs from a verified ISO/BCP-47 reference dataset.
2. Add authoritative source registers country by country and record data rights.
3. Evaluate search, translation, speech recognition and speech synthesis separately for each language and dialect.
4. Implement UI language switching, voice interaction and picture-supported workflows.
5. Benchmark multilingual retrieval, transliteration, entity resolution and translated answer fidelity.
6. Expand repository ingestion only after source rights and quality review.
7. Publish coverage dashboards showing populated, reviewed, stale and unavailable areas.

## Honest coverage reporting
Expose counts and status, not blanket claims. Coverage should be measured per country × language × repository domain, with source freshness, rights state, language evaluation and reviewed-record counts.
