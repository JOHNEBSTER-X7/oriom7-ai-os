# ORIOM7 Intelligence Orchestration Engine

## Purpose

The Intelligence Orchestration Engine coordinates multi-domain intelligence workflows across the ORIOM7 platform. It builds on the existing tenant-scoped agent orchestration, capability registry, retrieval, knowledge graph and domain intelligence APIs.

## API

`POST /v1/agents/organisations/{org_id}/intelligence/orchestrate`

Example request:

```json
{
  "objective": "Assess global opportunities for AI-enabled industrial technology.",
  "domains": ["technology", "investment_funding", "commercialisation", "market"],
  "routing_profile": "balanced",
  "privacy_tier": "restricted"
}
```

Supported domains: `global_research`, `technology`, `patent_ip`, `researcher`, `investment_funding`, `commercialisation`, `corporate`, `market`, `financial`, `supply_chain`, and `regulatory`.

## Workflow

The endpoint creates an ordered workflow comprising:
1. Planning and evidence requirements.
2. Domain-specific intelligence steps.
3. Cross-domain synthesis and contradiction/unknown identification.
4. Evidence, privacy and risk review.

Each step is approval-gated. The endpoint delegates workflow persistence to the existing organisation-scoped agent run implementation, retaining its run, step, job and audit records. The organisation member must explicitly approve each step before it is queued for execution.

## Execution boundaries

- A running background worker is required to execute approved jobs.
- Existing agent tool permissions remain in force; this endpoint does not grant new tool permissions.
- The current domain catalogue maps steps to the existing `knowledge.search`, `assistant.generate` and `report.summarise` tools. It does not claim every specialist domain API is automatically invoked by the worker.
- No external side effects or application submissions are authorised.
- Provider credentials, connector permissions, database migrations and runtime configuration remain deployment dependencies.
- Outputs must preserve source provenance and distinguish verified evidence, inference and unknowns.
- Legal, regulatory, funding, identity, ownership and investment conclusions require appropriate source verification and human review.

## Status

This endpoint creates auditable, approval-gated multi-domain workflows. It is an orchestration foundation, not a claim that all ORIOM7 domains, agents, connectors or background workers are fully deployed or operational.
