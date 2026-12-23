# ORIOM7 Enterprise Workspace API

## Routes

- `GET /v1/enterprise/plans` — illustrative plan catalogue.
- `POST /v1/enterprise/organisations` and `GET /v1/enterprise/organisations` — create/list workspaces.
- `GET /v1/enterprise/organisations/{org_id}/members` — list workspace members.
- `POST /v1/enterprise/organisations/{org_id}/members` — add or reactivate a member by trusted ORIOM7 subject ID.
- `POST /v1/enterprise/organisations/{org_id}/api-keys` — issue scoped API key (secret returned once).
- `GET /v1/enterprise/organisations/{org_id}/api-keys` — list key metadata.
- `DELETE /v1/enterprise/organisations/{org_id}/api-keys/{key_id}` — revoke key.
- `GET /v1/enterprise/organisations/{org_id}/usage` — read recorded usage totals.

## Security

All routes require the existing trusted ORIOM7 authenticated subject. Workspace operations check active membership and owner/admin role where appropriate. API keys are stored as HMAC-SHA256 digests using `ORIOM7_API_KEY_PEPPER`; plaintext is returned only once. Configure a long, random pepper in the secret manager and never commit it. The issued keys are not yet accepted by the public API authentication middleware; this phase provisions and manages credentials only.

## Plans and metering

The plan catalogue is descriptive, not connected to billing. Usage reporting aggregates rows in `oriom7_usage_events`; model/API routes are not yet automatically writing those events and quota enforcement is not enabled. Add billing provider integration, metering middleware, idempotency and quota checks before selling request allowances.

## Database

Apply migration `016_enterprise_workspaces.sql` after migrations 011–015.

## Limitations

Member addition currently requires an existing trusted subject ID; email invitations and acceptance are not implemented. Team roles are workspace-level. Subscription billing, invoices, plan changes, overage billing and automated usage collection are not included.
