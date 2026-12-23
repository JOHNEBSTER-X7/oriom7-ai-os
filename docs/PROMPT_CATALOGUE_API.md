# ORIOM7 Unified Prompt Catalogue

## Search and retrieval

- `GET /v1/prompt-catalogue/search` supports full-text matching across title, description and content, plus category, tag, prompt type, source and review-status filters.
- Search defaults to `status=approved`. Any non-approved status filter (including `all`) requires the operator token in `X-ORIOM7-INGESTION-TOKEN`.
- Search results omit prompt content. Use `GET /v1/prompt-catalogue/{record_id}` to retrieve an approved prompt.
- `GET /v1/prompt-catalogue/{record_id}/versions` lists immutable content snapshots.

## Review workflow

- `POST /v1/prompt-catalogue/{record_id}/review` accepts pending, approved, rejected or quarantined.
- Review is protected by `X-ORIOM7-INGESTION-TOKEN` and the configured operator token.
- Approval means the content passed the configured ORIOM7 human review; it does not make prompt execution automatic.

## Quality signals

The `quality_signals` helper calculates a transparent metadata-completeness heuristic. It is not a safety assessment, prompt-effectiveness score or certification. Integrate it with an evaluation harness before using it for ranking.

## Versioning

Migration `014_prompt_source_versions.sql` creates immutable snapshots keyed by source, external prompt ID and content hash. The prompts.chat importer must snapshot changed content before replacing the current record. This migration must be applied after migration 011.

## Operational boundary

All catalogue routes require authenticated ORIOM7 identity except the operator-token review route. No route executes prompt content. Apply migrations 011–014 and run tests before deployment.
