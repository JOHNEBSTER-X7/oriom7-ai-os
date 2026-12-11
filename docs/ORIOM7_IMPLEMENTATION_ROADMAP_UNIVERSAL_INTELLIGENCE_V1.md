# ORIOM7 Universal Intelligence Implementation Roadmap v1

## Phase 0 — Foundation and inventory
- Preserve existing ORIOM7 search, multimodal, research workspace, graph, API and accessibility work.
- Review current schema, migrations, connectors and open PR work before implementation.
- Adopt the 60-domain taxonomy and versioned JSON registry.
- Add canonical resource, source-provider and connector-status models.
- Define access, licensing, provenance and retention policies.

## Phase 1 — Registry and metadata ingestion
- Implement taxonomy validation and domain assignment.
- Build provider registry and connector interface.
- Start with metadata-first sources: OpenAlex, Crossref, arXiv, PubMed, DataCite, ORCID and ROR.
- Add deduplication, canonical identifiers, update tracking and source provenance.
- Import existing research and technology resources without duplicate records.

## Phase 2 — Academic and technology discovery
- Add academic works, journals, researchers, institutions and datasets as typed resources.
- Add programming languages, repositories, APIs, SDKs, documentation, standards, patents and hardware catalogues.
- Implement domain, resource-type, date, language, access and evidence filters.
- Clearly mark source connectors as proposed, implemented, tested or production-enabled.

## Phase 3 — Knowledge graph
- Link technologies to tools, repositories, standards, papers, researchers, institutions, products and patents.
- Preserve evidence on every material relationship.
- Add temporal validity, entity resolution suggestions and human review.
- Avoid inferring causation from graph paths or automatically merging uncertain identities.

## Phase 4 — Stack intelligence
- Implement problem-to-domain mapping.
- Generate evidence-backed candidate stacks and alternatives.
- Add compatibility, maturity, licensing and security checks.
- Produce exportable engineering research dossiers.

## Phase 5 — Research workflows and learning
- Connect papers and technical resources to the academic learning hierarchy.
- Add saved collections, reading lists, citation exports and audio-friendly study workflows.
- Add researcher and institution discovery with privacy-aware public profile data.

## Phase 6 — DRAGO X handoff and commercial services
- Provide authorised research dossier export and API access.
- Define service catalogue and project intake for DRAGO X TECHNOLOGY.
- Establish contracts for confidentiality, IP ownership, licensing and export-control review.
- Pilot with low-risk commercial software and research intelligence projects before regulated or mission-critical work.

## Non-negotiable release gates
- Unit and integration tests.
- Schema migration review and rollback plan.
- Connector terms and rights review.
- Source attribution and provenance checks.
- SSRF, prompt-injection and file-ingestion security tests.
- Accessibility and multilingual retrieval evaluation.
- No claim of live coverage until connectors and search quality are measured.
- No safety-critical or regulated deployment without qualified independent review and applicable approvals.

## Immediate implementation boundary

This PR adds architecture and registry baselines. It does not claim that all 60 domains have been crawled, that all listed sources are integrated, that full-text rights have been secured, or that stack recommendations are certified. Production implementation proceeds in the phases above.
