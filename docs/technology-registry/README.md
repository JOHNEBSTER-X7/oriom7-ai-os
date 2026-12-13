# ORIOM7 Global Technology Skills & Engineering Registry

**Status:** Foundation specification / implementation baseline  
**Version:** 1.0.0  
**Owner:** ORIOM7  
**Commercial engineering arm:** DRAGO X TECHNOLOGY

## Purpose
Provide a source-attributed, continuously maintainable registry connecting technology domains, disciplines, skills, languages, frameworks, tools, standards, repositories, research, patents, learning resources and career pathways.

## Architecture
- **Taxonomy:** stable domain and discipline identifiers; parent-child relationships; aliases and lifecycle status.
- **Skills catalogue:** competency statements, proficiency levels, prerequisites and evidence.
- **Technology catalogue:** languages, frameworks, libraries, SDKs, APIs, tools and standards.
- **Research intelligence:** publications, institutions, datasets and patents with provenance and rights metadata.
- **Discovery:** keyword, faceted and semantic retrieval; ranking must expose provenance and freshness.
- **Integration:** versioned APIs and ingestion adapters; external sources remain attributed and subject to their terms.
- **Governance:** review queues, duplicate detection, source verification, change history and deprecation notices.

## Initial domains
The initial 24-domain taxonomy is in `data/technology-registry/domains.json`. It is a seed taxonomy, not a claim that every subdiscipline has been exhaustively catalogued. Expand it through reviewed additions while preserving IDs.

## Data quality requirements
Every externally sourced record should include:
- canonical ID and display name;
- record type and taxonomy references;
- source name and canonical source URL;
- source licence / terms assessment;
- retrieval and last-verified timestamps;
- verification status and reviewer or automated provenance;
- lifecycle status (active, emerging, deprecated, archived or under review).

Do not scrape restricted content or republish copyrighted full text. Prefer metadata, abstracts where permitted, open-access full text where licensed, and official documentation.

## Initial implementation sequence
1. Establish and review taxonomy and language seed datasets.
2. Add database models and migrations after checking the host application's existing schema conventions.
3. Implement source adapters with rate limits, retries, caching and attribution.
4. Add search facets and provenance-aware ranking.
5. Add admin review and change-history workflows.
6. Connect the registry API to ORIOM7 discovery surfaces.

## Non-goals for this foundation
This commit does not claim a live crawler, production API, verified exhaustive catalogue, database migration, deployment or external-source authorisation. Those require implementation, credentials, tests and operational review.
