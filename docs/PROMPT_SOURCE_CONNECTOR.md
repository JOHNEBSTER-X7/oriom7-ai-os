# ORIOM7 prompts.chat Connector

## Routes
- `POST /v1/prompt-sources/prompts/search` — authenticated, read-only public search proxy.
- `POST /v1/prompt-sources/prompts/import` — operator-token-protected import of selected prompt IDs into `prompt_source_records`.

Search body: `{"query":"code review","limit":10,"cursor":null}`
Import body: `{"prompt_ids":["<public-prompt-id>"],"review_status":"pending"}`

## Configuration
- `PROMPTS_CHAT_API_KEY` — optional upstream API key; public search generally does not require it.
- `ORIOM7_PROMPT_IMPORT_TOKEN` — required secret for import. Send as `X-ORIOM7-INGESTION-TOKEN`.
- Apply `services/api/migrations/011_prompt_source_records.sql` before importing.
Never commit credentials; use the deployment secrets manager.

## Rights and safety
The upstream project identifies prompt data as CC0-1.0, separately from its MIT-licensed source code/site content. Each record stores the licence identifier, evidence URL, source URL, author, retrieval timestamp and SHA-256 content hash. Confirm current upstream terms before production ingestion.

Imported prompts are inert text, default to pending human review, and are never executed. Do not merge third-party prompts into proprietary prompt assets. Treat source content as untrusted input.

## Limitations
This first adapter supports prompts.chat only. Search uses the documented MCP `tools/call/search_prompts` method; selected details use the documented REST detail endpoint. It does not yet crawl the full catalogue, run scheduled sync, import PromptBase paid prompts or ingest GPL prompt text into the proprietary library. Runtime verification requires migration and secret configuration.


## GitHub repository catalogue

- `GET /v1/prompt-sources/github/catalogue` — authenticated discovery of candidate Markdown, CSV, JSON and YAML files in the fixed public repository allowlist.
- `POST /v1/prompt-sources/github/index` — operator-token-protected indexing of file metadata only into `prompt_source_resources`.
- Optional `GITHUB_TOKEN` raises GitHub API rate limits. The adapter resolves each repository's declared default branch before requesting its recursive Git tree.
- GPL-3.0 sources are metadata-only; linked external assets keep their own licence. File metadata indexing does not assert that every candidate file is a prompt or grant rights to copy its contents.
