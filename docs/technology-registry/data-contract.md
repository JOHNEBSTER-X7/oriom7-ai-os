# Registry data contract (v1)

## Canonical record envelope
```json
{
  "id": "stable-kebab-case-id",
  "type": "skill|language|framework|tool|api|standard|repository|publication|patent|learning_resource",
  "name": "Display name",
  "summary": "Short factual description",
  "domain_ids": ["software-engineering"],
  "discipline_ids": [],
  "aliases": [],
  "source": {
    "name": "Official source",
    "url": "https://example.org/resource",
    "licence_or_terms": "To be assessed",
    "retrieved_at": "ISO-8601 timestamp"
  },
  "verification": {
    "status": "unverified|machine_checked|human_verified|disputed",
    "last_verified_at": null
  },
  "lifecycle": "active|emerging|deprecated|archived|under_review",
  "created_at": "ISO-8601 timestamp",
  "updated_at": "ISO-8601 timestamp"
}
```

## Rules
- IDs are immutable; renames update display names and aliases.
- Never infer a licence from public availability.
- Store metadata and permitted excerpts, not unauthorised full-text copies.
- Keep source URL, retrieval time and verification state with every imported record.
- Separate machine-discovered records from human-verified records.
- Preserve raw source payloads only where retention is permitted and operationally justified.
- Record deprecations rather than deleting records that have historical value.
- Apply rate limits, caching, retries with backoff and provider-specific terms.

## Proficiency model
Use a consistent optional scale: awareness, foundational, working, advanced, expert. A proficiency label must describe expected demonstrable capability, not certify a person.
