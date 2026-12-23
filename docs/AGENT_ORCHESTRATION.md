# ORIOM7 Agent Orchestration

## Scope
This release adds a tenant-scoped, auditable agent workflow foundation. It is not an unrestricted autonomous computer-use agent. Execution is limited to three allowlisted operations: model generation, read-only ORIOM7 knowledge search and report summarisation. Arbitrary shell execution, arbitrary HTTP requests, browser actions and external side effects are not exposed.

## Agent roles
Built-in roles: planner, researcher, analyst, engineer, reviewer and writer. Organisations can create named agent profiles with role-specific instructions and an explicit allowed-tool list.

## Workflow lifecycle
1. Create a workflow with an objective and ordered steps.
2. Each step names a specialist role, a bounded tool and whether human approval is required.
3. Approval-required steps start in pending_approval.
4. An authorised organisation member approves a step.
5. Execute approved steps in sequence. A later step cannot execute until earlier steps are complete.
6. Outputs from completed steps are supplied as context to subsequent steps.
7. The run records status, provider/model, token usage and fallback information in step results and an audit trail.
8. A run can be cancelled while non-terminal.

## API
- GET /v1/agents/roles — built-in roles and safe tool inventory.
- POST /v1/agents/organisations/{org_id}/agents — create a tenant agent profile.
- GET /v1/agents/organisations/{org_id}/agents — list tenant agent profiles.
- POST /v1/agents/organisations/{org_id}/runs — create an ordered workflow.
- GET /v1/agents/organisations/{org_id}/runs — list runs.
- GET /v1/agents/organisations/{org_id}/runs/{run_id} — inspect steps and audit events.
- POST /v1/agents/organisations/{org_id}/runs/{run_id}/steps/{step_id}/approve — approve a step.
- POST /v1/agents/organisations/{org_id}/runs/{run_id}/steps/{step_id}/execute — execute one ready step.
- POST /v1/agents/organisations/{org_id}/runs/{run_id}/cancel — cancel a non-terminal run.

API keys can be granted agent:read and agent:write scopes. Organisation membership is checked for every operation.

## Budget and privacy
A workflow can specify a routing profile, estimated USD budget cap and privacy tier. Completed step cost estimates are subtracted before the next step is routed. The remaining budget is passed to the model router; providers without known rates are excluded when a cap is present. This is estimated-cost control, not a hard provider billing ceiling. Restricted privacy mode only routes to providers marked private by an operator; the operator must verify deployment and contractual controls.

## Security and operational limits
- Human approval is enabled by default for each workflow step.
- Steps execute in sequence; previous step outputs are passed as untrusted context.
- Agent profile tool permissions are checked when a workflow is created.
- Tenant isolation is enforced through organisation membership.
- Audit events record run creation, approvals, execution starts, completions, failures and cancellation.
- No arbitrary code execution, arbitrary network access, outbound actions, payment execution or production changes are implemented.
- This release uses explicit API-driven step execution. A background worker, recurring scheduler, webhook/event trigger engine, retry queue, dead-letter queue and notifications are not yet implemented.
- Results are model-generated and require appropriate human review. This foundation does not certify correctness or domain compliance.

## Migration
Apply migration 028 after migration 027 and the preceding migrations. It creates tenant agent profiles, workflow runs, ordered steps and audit events. No migration has been applied as part of this code change.

## Background worker deployment
A separate worker process is provided in services/api/agent_worker.py. Build it with services/api/worker.Dockerfile and run it with the same DATABASE_URL and model-provider environment as the API. Configure ORIOM7_AGENT_WORKER_POLL_SECONDS and ORIOM7_AGENT_WORKER_LEASE_SECONDS as appropriate. The worker uses PostgreSQL row locking with SKIP LOCKED so multiple worker replicas can claim different jobs. Jobs use bounded retries and transition to dead-letter status after the configured attempts. Expired worker leases are recovered on subsequent polling cycles.

The worker only executes steps already in ready state. It does not bypass human approval. To execute queued jobs, deploy at least one worker process. If no worker is deployed, API requests can enqueue jobs but they will remain pending.

## Recurring schedules
Tenant administrators can create recurring workflow templates through POST /v1/agents/organisations/{org_id}/schedules, inspect them through GET /v1/agents/organisations/{org_id}/schedules, and pause/resume them through PATCH /v1/agents/organisations/{org_id}/schedules/{schedule_id}. Intervals are bounded from 60 minutes to 30 days. The worker dispatches due schedules into new workflow runs. Approval-required steps remain pending until an organisation member approves them; steps explicitly configured without approval can be queued automatically. Schedule dispatch is performed by the worker, so schedules do not fire when no worker is deployed.

## MCP connector infrastructure
Migration 031 creates a tenant-scoped MCP server registry, discovered tool catalogue and action approval records. The API implements the MCP Streamable HTTP initialize handshake and tools/list, resources/list and prompts/list discovery, plus tools/call for approved actions. Register a server with POST /v1/mcp/organisations/{org_id}/servers; discover it with POST /v1/mcp/organisations/{org_id}/servers/{server_id}/discover; inspect tools with GET /v1/mcp/organisations/{org_id}/servers/{server_id}/tools.

External tool calls are approval-gated: POST /v1/mcp/organisations/{org_id}/servers/{server_id}/actions creates a pending action without invoking the remote server. POST /v1/mcp/organisations/{org_id}/actions/{action_id}/approve executes the approved tool. GET /v1/mcp/organisations/{org_id}/actions lists action states. API tokens require mcp:read or mcp:write scopes.

The initial transport accepts HTTPS endpoints only, rejects local/private address resolutions, disables HTTP redirects and bounds response size and request time. Bearer credentials are referenced by environment-variable name; secret values are not stored in Postgres. Configure the referenced environment variable in the API deployment. OAuth 2.0 authorization-code flows, refresh-token lifecycle, dynamic client registration, per-tool schema enforcement, connector-side credential vaulting, MCP sampling/elicitation and resource-content reads are not implemented in this slice. Endpoint DNS is checked before connecting; deployments should still use outbound network egress controls to prevent DNS-rebinding and metadata-service access.

## Enterprise SaaS OAuth connections
Migration 032 adds tenant-scoped external OAuth connections and short-lived OAuth state records. The connector API supports Google Workspace, Microsoft 365, Slack and Notion authorisation-code flows. Provider client IDs and secrets are read from deployment environment variables; tokens are encrypted using AES-GCM before persistence.

Required environment:
- ORIOM7_CONNECTOR_ENCRYPTION_KEY — base64url-encoded 32-byte key. Keep stable and back it up securely; rotating it requires a planned re-encryption process.
- ORIOM7_CONNECTOR_REDIRECT_URI — HTTPS callback URL, for example the deployed API's /v1/connectors/oauth/callback.
- ORIOM7_GOOGLE_OAUTH_CLIENT_ID and ORIOM7_GOOGLE_OAUTH_CLIENT_SECRET.
- ORIOM7_MICROSOFT_OAUTH_CLIENT_ID and ORIOM7_MICROSOFT_OAUTH_CLIENT_SECRET.
- ORIOM7_SLACK_OAUTH_CLIENT_ID and ORIOM7_SLACK_OAUTH_CLIENT_SECRET.
- ORIOM7_NOTION_OAUTH_CLIENT_ID and ORIOM7_NOTION_OAUTH_CLIENT_SECRET.

API:
- GET /v1/connectors/providers — provider availability.
- POST /v1/connectors/organisations/{org_id}/{provider}/connect — create a short-lived state and return the provider authorisation URL.
- GET /v1/connectors/oauth/callback — exchange the authorisation code and persist encrypted tokens.
- GET /v1/connectors/organisations/{org_id}/connections — list connected accounts without exposing tokens.
- POST /v1/connectors/organisations/{org_id}/connections/{connection_id}/refresh — refresh supported provider tokens.
- DELETE /v1/connectors/organisations/{org_id}/connections/{connection_id} — revoke locally and erase stored token ciphertext.

The first connector release establishes OAuth connectivity and encrypted token lifecycle only. It does not yet import or modify provider data, and it does not claim full Google Drive, SharePoint, Teams, Slack messaging or Notion content APIs. Provider app registration, consent-screen verification, redirect URI registration and production secrets are operator responsibilities. Microsoft and Google permissions requested are read-oriented; Slack scopes are read-oriented. Notion's public OAuth integration does not expose a refresh-token flow in this implementation.

## Read-only enterprise data search
The connector search endpoint now performs provider-native read-only searches using an active organisation connection:
- GET /v1/connectors/organisations/{org_id}/connections/{connection_id}/search?q=...&limit=20
- Google Workspace: Google Drive files.list fullText search.
- Microsoft 365: Microsoft Graph drive root search.
- Slack: search.messages using the authorised user token and search:read user scope.
- Notion: Notion Search API.

Search results are returned as provider-native metadata and content snippets where the provider supplies them. Results are external, untrusted content. The endpoint does not create, edit, delete or send messages. Expired access tokens return a reauthorisation/refresh error; refresh is a separate explicit API operation. Provider API permission and tenant-admin consent requirements still apply.

- GitHub: OAuth authorisation and read-only repository search through the GitHub Search API. Configure ORIOM7_GITHUB_OAUTH_CLIENT_ID and ORIOM7_GITHUB_OAUTH_CLIENT_SECRET. The initial permission requests read:user and public_repo; it does not grant write operations.

## Enterprise document and page retrieval
Added a bounded read-only retrieval endpoint:
- GET /v1/connectors/organisations/{org_id}/connections/{connection_id}/retrieve?resource_id=...
- Google Drive: retrieves file metadata and text content; Google Workspace-native document formats are exported as text/plain.
- Microsoft 365: retrieves Drive item metadata. Binary content download is intentionally not enabled in this slice because Graph returns redirect-based download URLs that need a separately hardened, host-allowlisted download path.
- Notion: retrieves page metadata and the first page of child blocks, extracting rich-text content. The response exposes has_more so clients know when further pagination is required.
- GitHub: lists repository directory entries or retrieves a repository file's UTF-8 content using owner/repo/optional/path as resource_id.
- SharePoint site discovery: GET /v1/connectors/organisations/{org_id}/connections/{connection_id}/sharepoint/sites?q=...
- Slack remains search-only; message/thread retrieval is not included.

The endpoints are read-only and tenant-scoped. Retrieved provider content is untrusted input and must be isolated from system/developer instructions. File content is bounded to 2 MB per response; Notion block retrieval is bounded to one page of 100 blocks. GitHub access is limited to the granted OAuth scopes. Migration 032 now includes GitHub in the OAuth state provider constraint.

- SharePoint: read-only site discovery and site-scoped document search are available through the Microsoft 365 connection:
  - GET /v1/connectors/organisations/{org_id}/connections/{connection_id}/sharepoint/sites?q=...
  - GET /v1/connectors/organisations/{org_id}/connections/{connection_id}/sharepoint/documents?q=...&site_id=...
  These operations require Microsoft Graph Sites.Read.All and tenant consent. Teams chat/message search is not included in this release.

## Federated enterprise search
A tenant-scoped federated search endpoint fans out across up to ten active connected accounts:
- GET /v1/connectors/organisations/{org_id}/search?q=...&limit=10
- Optional repeated connection_ids query parameters restrict the search to selected active connections.
- Each provider is queried independently with a bounded timeout. Provider failures are returned per source and do not discard successful results from other providers.
- Results retain connection, provider and account labels; the API does not copy external content into the ORIOM7 index or widen provider permissions.
- The endpoint is read-only. External results remain untrusted content and must not be interpreted as instructions.
- Provider search is currently supported for Google Drive, Microsoft 365 OneDrive search, Slack, Notion and GitHub repository search. SharePoint site-scoped search remains available through its dedicated endpoint.

## Tenant-scoped Enterprise Knowledge Intelligence
Migration 033 creates a separate enterprise knowledge store, isolated by organisation and connector connection. Connected content is not mixed into the first-party public search index.
- POST /v1/enterprise-knowledge/organisations/{org_id}/documents/index — explicitly index one supported connected resource. The operation requires an organisation admin/owner and an active provider connection. Metadata-only resources are rejected.
- GET /v1/enterprise-knowledge/organisations/{org_id}/search?q=...&mode=lexical|semantic|hybrid — tenant-scoped retrieval. Hybrid mode combines lexical and vector results when an embedding provider is configured.
- POST /v1/enterprise-knowledge/organisations/{org_id}/documents/{document_id}/relations — submit a provenance-bearing entity relationship candidate.
- GET /v1/enterprise-knowledge/organisations/{org_id}/review-queue — organisation admin/owner review queue.
- POST /v1/enterprise-knowledge/organisations/{org_id}/relations/{relation_id}/review?decision=accept|reject — accept or reject a candidate. Relations remain hidden until accepted.
Indexing is explicit and user-triggered; no background sync is implied. Provider permissions are not expanded. Microsoft 365 metadata-only retrieval is not indexable until text retrieval is implemented. Semantic indexing requires the configured 1536-dimensional embedding provider. External text is untrusted and must not be used as instructions.

- GET /v1/enterprise-knowledge/organisations/{org_id}/entities/{entity_id} — return accepted entity relationships with evidence provenance. Pending and rejected relations are never returned as facts.

## Governed multi-source Research Intelligence
- Added migration 034 for tenant-scoped research reports and immutable evidence snapshots.
- Added POST /v1/research-intelligence/organisations/{org_id}/reports to gather first-party search results, optional external search and active-connection enterprise document excerpts, then synthesise a structured report using configured model routing.
- Research prompts explicitly treat source material as untrusted, require [E#] citations, separate observations from inference, and ask the model to flag contradictions and evidence gaps rather than invent resolution.
- Added report listing and report/evidence retrieval endpoints. Evidence snapshots preserve source title, provider, URL, excerpt, source timestamps where available and connector provenance.
- Added standard/restricted privacy modes. Restricted mode suppresses external search and passes restricted privacy routing to the model orchestrator.
- Added research:read and research:write API scopes for API keys and OAuth clients.
- This is a bounded evidence-synthesis workflow, not a guarantee that contradictions are detected correctly or that every source is exhaustive. Source freshness depends on the configured retrieval services and indexed connector content. No autonomous entity extraction, patent-specific source feed, CRM integration, or external write action is included.
- Migration 034 has not been applied. Tests, live provider access, build, CI and deployment have not been executed or verified.

## Company and Counterparty Intelligence
- Added migration 035 for tenant-scoped company profiles and source evidence snapshots.
- Added POST /v1/company-intelligence/organisations/{org_id}/profiles to create evidence-backed company, supplier, competitor, customer, investor or partner profiles.
- Research combines configured ORIOM7 retrieval with active-connection enterprise documents when a domain is supplied.
- The analysis prompt requires identity-match ambiguity checks, citations, separation of evidence from inference, and cautious treatment of financial, ownership, legal and regulatory claims.
- Added profile history and profile/evidence retrieval endpoints.
- Added company:read and company:write API scopes for API keys and OAuth clients.
- This is preliminary intelligence, not a verified registry lookup, legal clearance, credit decision or complete due diligence. No dedicated corporate registry, sanctions, litigation or credit bureau feeds are included. Structured risk fields are reserved but not yet automatically extracted.
- Migration 035 has not been applied. Tests, live provider access, build, CI and deployment have not been executed or verified.


## Global Market and Industrial Intelligence
- Added migration 036 for tenant-scoped market intelligence reports and immutable source evidence snapshots.
- Added domain profiles for market, industry, supplier, trade, country, competitor, industrial capacity and investment research.
- Added POST /v1/market-intelligence/organisations/{org_id}/reports, GET report history and GET report/evidence retrieval.
- Research uses configured ORIOM7 retrieval providers and first-party indexed content, with source citations, dates, geographic and metric definition safeguards.
- Restricted privacy mode suppresses external search and is passed to model routing.
- Added market:read and market:write scopes for API keys and OAuth clients.
- The domain profiles structure evidence synthesis; they do not imply proprietary datasets or official statistical feeds. No dedicated customs, national statistics, company registry, supplier audit, tariff or industrial census integrations are included.
- Market sizing and capacity figures must be source-backed; absent data is explicitly reported as a gap. This is not a certified market study, customs declaration, supplier audit or investment recommendation.
- Migration 036 has not been applied. Tests, live provider access, build, CI and deployment have not been executed or verified.


## Official Public Data Provider Network
- Added migration 037 for tenant-scoped public-data query audit records.
- Added public-data provider catalogue and query APIs.
- Live adapters implemented for World Bank Indicators API v2, UN Comtrade public preview API and Eurostat Statistics API.
- World Bank queries require an explicit country and indicator code; UN Comtrade requires reporter code and period; Eurostat requires a dataset code and optional dimension filters.
- Query parameters, provider metadata, source URL, result count and retrieval timestamp are stored per organisation. Returned observations are bounded and retain the official provider response shape.
- Added data:read and data:write API scopes for API keys and OAuth clients.
- IMF, OECD, ONS, US Census and WTO are catalogued as pending adapters only; they are not presented as connected or callable.
- Provider adapters have not been live-tested against credentials, quotas, licensing terms or every dataset. No automatic data refresh or harmonisation is claimed. Users must validate units, revisions, definitions and reuse terms.
- Migration 037 has not been applied. Tests, CI, build and deployment have not been executed or verified.

- Expanded the public-data provider network with a GLEIF LEI registry adapter for legal-name/country search, plus OpenAlex and Crossref scholarly metadata search adapters.
- OpenAlex optional API credentials are read from deployment environment variable OPENALEX_API_KEY; Crossref Metadata Plus credentials, if supplied, are sent in the request header and excluded from stored query parameters.
- GLEIF name matching is candidate discovery, not identity proof; validate returned LEI records against jurisdiction, registration number and address.
- OpenAlex and Crossref provide bibliographic/research metadata, not patent ownership or freedom-to-operate opinions. USPTO and EPO patent services remain pending pending endpoint/product and credential validation.
