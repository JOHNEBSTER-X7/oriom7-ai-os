# Public Prompt Source API Access Audit

**Prepared:** 2026-12-23  
**Target product:** ORIOM7 Prompt Intelligence  
**Status:** Source-level documentation audit; live API smoke tests and bulk ingestion remain outstanding.

## Executive finding

Public prompt resources are not uniformly available through dedicated APIs. One reviewed provider, prompts.chat, documents a public MCP/HTTP API that supports prompt search, listing and retrieval. The reviewed GitHub prompt collections can be accessed through GitHub's repository/content APIs (or by cloning their public repositories), but that is GitHub repository access, not a dedicated prompt-provider API. PromptBase was not found to publish a public prompt-catalogue API in the reviewed public material. Promptfoo is an evaluation framework, not a prompt catalogue.

## Source assessment

| Source | Access method | Public prompt content retrievable? | Authentication | Rights / integration treatment | Decision |
|---|---|---:|---|---|---|
| prompts.chat | MCP over HTTP: `POST https://prompts.chat/api/mcp`; methods include `prompts/list`, `prompts/get`, tools `search_prompts`, `get_prompt`; supports filters and cursors | Yes, documented | Most public reads are unauthenticated; API key needed for private prompts and save operations | Prompt content is stated by the project to be CC0 1.0; preserve author/source metadata anyway | Primary live prompt-source connector candidate |
| f/prompts.chat GitHub repository | GitHub REST Contents / Git Trees API or public clone | Yes, repository files and prompt data | Public reads generally unauthenticated subject to GitHub rate limits; authenticated access increases limits | Repository states prompt content/data is CC0 1.0; source code/site-authored content is MIT. Keep these licence classes distinct | Use as a reproducible bulk snapshot and provenance source; avoid duplicating live API data |
| ai-boost/awesome-prompts | GitHub REST Contents / Git Trees API or public clone | Yes, prompt files and curated resource index | Public repository access; GitHub API limits apply | Repository is GPL-3.0. Treat copied prompt files as GPL-governed unless a file has a clearly documented different licence. A proprietary ORIOM7 product should initially store source links/metadata, not copy GPL content into proprietary code or bundles | Link/index only pending legal review; separate GPL-compatible corpus if needed |
| promptslab/Awesome-Prompt-Engineering | GitHub REST Contents / Git Trees API or public clone | Repository contents are accessible; primarily a curated directory of resources, papers, tools and links rather than a uniform prompt API | Public repository access; GitHub API limits apply | Repository declares Apache-2.0. Linked third-party resources have their own licences; repository licence does not relicense external links or content | Import resource metadata and URLs; inspect each linked asset's own licence before importing text |
| PromptBase | Marketplace website; no public prompt-catalogue API identified in reviewed public documentation | Marketplace pages may be browsable; complete catalogue/API access not established | Account/payment may apply to commercial prompts | Creator/marketplace terms govern paid and creator content; do not scrape or bulk-copy paid prompts | Do not ingest prompt text absent an official API and rights/permission |
| promptfoo | Open-source GitHub project, npm/Python tooling and documentation | Not a general prompt catalogue; provides evaluation/test framework and examples | Tool can run locally; model-provider API keys required for model execution | Project declares MIT licence; check individual example assets as applicable | Integrate as evaluation tooling, not as a prompt-source feed |

## Documented prompts.chat API surface

- Endpoint: `POST https://prompts.chat/api/mcp`
- Public prompt discovery: `prompts/list` and `search_prompts`
- Prompt retrieval: `prompts/get` and `get_prompt`
- Search supports query, limit (up to 50), cursor, type, category and tag.
- Public prompts are exposed as native MCP prompts and can be filtered by user, category and tag.
- Most API reads work without authentication. An API key is required for private prompts and write operations.
- The endpoint is documented as stateless JSON-RPC over HTTP.

## GitHub API access pattern

For public GitHub prompt repositories, use GitHub's repository Contents / Git Trees APIs or a shallow clone to discover and retrieve files. Preserve:
- original repository and path;
- immutable commit SHA and retrieval timestamp;
- file-level licence evidence;
- original author/attribution when available;
- upstream URL and content hash;
- import status and any transformation performed.

Do not treat a repository's public visibility as permission to relicense its contents. Do not assume that a root repository licence automatically applies to linked third-party material.

## ORIOM7 ingestion rules

1. **Metadata-first:** index source title, description, author, category, tags, source URL, source ID, licence, licence evidence, retrieved commit/version, hash and timestamp.
2. **Licence gate:** only persist full prompt text when a documented licence or explicit permission allows the intended use. Otherwise store metadata and a link to the upstream source.
3. **No silent relicensing:** imported material retains its original licence. ORIOM7 proprietary prompts and original templates must be stored in a separate ownership class.
4. **Deduplication:** normalise whitespace for comparison, calculate SHA-256, and retain all source references when duplicates are detected.
5. **Security:** treat all imported prompts as untrusted data; never auto-execute their instructions or tools. Screen for secrets, malware links, prompt injection and disallowed content.
6. **Human review:** quarantine uncertain licence records, harmful content and prompts with unclear authorship.
7. **Sync discipline:** use cursors/pagination, ETags or commit SHAs where available, bounded concurrency, retries, rate-limit handling and incremental updates.
8. **Tenant isolation:** public source records may be globally indexed; user-private prompts and credentials must remain tenant-scoped.
9. **No marketplace scraping:** do not copy paid PromptBase prompt text without explicit rights.
10. **Evaluation:** imported prompts are unverified until they pass ORIOM7's own test datasets and evaluation criteria.

## Implementation sequence

- Phase A: add source registry and licence/provenance schema.
- Phase B: implement prompts.chat MCP client with paginated discovery and prompt retrieval.
- Phase C: implement GitHub repository snapshot importer for the permitted promptslab metadata and the permitted CC0 prompt data from f/prompts.chat.
- Phase D: maintain ai-boost as a source-link index unless a GPL-compatible distribution path is explicitly chosen.
- Phase E: add promptfoo-backed evaluation jobs; do not treat promptfoo as a prompt-content feed.
- Phase F: run import dry-runs, generate a rights report, then approve content persistence.

## Verification still required

This audit reviewed current public documentation and repository licence declarations. The feature branch now includes a prompts.chat MCP search proxy, selected-ID import route, provenance-aware prompt table, GitHub repository file-metadata catalogue/indexer, migration, tests and configuration placeholders. It has not yet run a live ORIOM7 deployment smoke test, applied the database migration, enumerated the complete prompts.chat catalogue, verified every file-level licence, or imported a production corpus. GitHub tree responses marked truncated are not indexed. These remain acceptance tests before production activation.

The implemented API routes are documented in [PROMPT_SOURCE_CONNECTOR.md](PROMPT_SOURCE_CONNECTOR.md). Prompt imports are inert and pending review by default. GitHub GPL and linked third-party text is not copied into the proprietary prompt library.
