# ORIOM7 Prompt Discovery Connectors

## Hugging Face dataset discovery

- `POST /v1/prompt-discovery/huggingface/datasets/search` searches public Hub dataset metadata.
- `POST /v1/prompt-discovery/huggingface/datasets/inspect` fetches a dataset's metadata and README frontmatter, pins the current commit SHA, and saves metadata to `prompt_source_datasets`.
- Optional `HF_TOKEN` may be supplied for permitted gated/private dataset metadata access. Do not use it to bypass dataset access controls.
- Dataset rows and parquet shards are not downloaded by these routes.

Dataset card licence metadata is not a universal grant of rights. Review the dataset card, repository terms, underlying data rights, intended use, attribution requirements and any additional restrictions before any row-level ingestion.

## Agent Skills discovery

- `GET /v1/prompt-discovery/agent-skills/catalogue` scans allow-listed repositories: `anthropics/skills`, `openai/skills`, and `github/awesome-copilot`.
- It resolves the default branch to an immutable commit SHA, walks the Git tree, and reads only the `name` and `description` fields from each `SKILL.md` frontmatter.
- Skill instruction bodies are not persisted, executed or made available as trusted instructions.
- Repository and per-file licensing still requires review before any content reuse.

## Security and operational notes

- All routes require ORIOM7 authenticated identity.
- Requests are read-only upstream; the inspect route writes only dataset metadata to PostgreSQL.
- Apply migration `012_prompt_source_datasets.sql` before calling the inspect route.
- Configure `HF_TOKEN` only if needed and retain the existing `GITHUB_TOKEN` for GitHub API rate limits.
- The connectors use bounded timeouts, redirect restrictions and result caps. Large/truncated Git trees are not treated as complete catalogues.
- No imported dataset rows or skill instructions are executed.

## Validation

Run the API test suite and live smoke tests in the deployment environment. This change does not apply the SQL migration, configure secrets, or deploy automatically.
