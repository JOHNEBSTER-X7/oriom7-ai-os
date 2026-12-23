# ORIOM7 Developer Console API

This milestone adds organisation-level console APIs. It is a backend API foundation, not a completed graphical dashboard.

## Endpoints
- `GET /v1/developer/organisations/{org_id}/overview` — organisation plan, current-month usage, active keys and enabled webhook counts.
- `GET /v1/developer/organisations/{org_id}/usage/daily?days=30` — daily request and token series (1–90 days).
- `GET /v1/developer/organisations/{org_id}/billing` — subscription state and recent checkout sessions. Invoice history is not yet integrated.
- `POST /v1/developer/organisations/{org_id}/webhooks` — create endpoint, event subscriptions and one-time signing secret.
- `GET /v1/developer/organisations/{org_id}/webhooks` — list endpoints without secret material.
- `PATCH /v1/developer/organisations/{org_id}/webhooks/{webhook_id}` — enable/disable.
- `DELETE /v1/developer/organisations/{org_id}/webhooks/{webhook_id}` — delete endpoint and cascading delivery history.

## Security
All routes require an authenticated ORIOM7 subject and active organisation membership. Webhook create/update/delete require owner or admin. Endpoints must use HTTPS; event names are allow-listed. Signing secrets are returned once and only an HMAC digest is stored. Configure `ORIOM7_WEBHOOK_SECRET_PEPPER` to a high-entropy independent secret (fallback to API-key pepper exists for compatibility).

## Important deployment boundary
Migration 018 must be applied before enabling these routes. The migration creates the delivery ledger, but this milestone does not implement the outbox dispatcher, HTTP delivery, retry worker, SSRF-resistant egress proxy, webhook test-send UI or delivery log endpoints. Do not advertise webhook delivery as active until those controls and worker are implemented. The URL validation currently requires HTTPS but production must additionally enforce DNS/IP checks at connection time and block private, loopback, link-local and metadata-service destinations to prevent DNS-rebinding SSRF.

## Remaining console work
A graphical Next.js console, registration/invitation flows, API explorer, invoice retrieval, SDK publication, event delivery worker and end-to-end billing verification remain separate milestones.
