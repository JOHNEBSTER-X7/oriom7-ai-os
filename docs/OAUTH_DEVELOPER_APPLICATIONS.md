# ORIOM7 OAuth developer applications

## Current supported grant

The current implementation supports confidential OAuth 2.0 **client_credentials** for machine-to-machine integrations. It is not an interactive end-user login, consent, or authorisation-code server. No implicit or password grant is supported.

## Register a client

An authenticated organisation owner or admin creates a client:

`POST /v1/oauth/organisations/{org_id}/clients`

Example body:

```json
{"name":"Warehouse integration","scopes":["prompt:read"],"redirect_uris":[]}
```

The response contains a client ID and client secret. The secret is returned once; only a keyed HMAC digest is stored. Configure `ORIOM7_OAUTH_SECRET_PEPPER` separately from the API-key pepper for production. Store client credentials in a server-side secret manager.

List clients with `GET /v1/oauth/organisations/{org_id}/clients`. Rotate a secret with `POST /v1/oauth/organisations/{org_id}/clients/{client_id}/rotate-secret`; rotation revokes the client's outstanding tokens. Revoke a client with `DELETE /v1/oauth/organisations/{org_id}/clients/{client_id}`.

## Obtain a token

`POST /v1/oauth/token` accepts URL-encoded form data and HTTP Basic client authentication (or client_id/client_secret form fields):

```
grant_type=client_credentials&scope=prompt:read
```

Access tokens are opaque, stored as HMAC digests, and expire after 900 seconds. Requested scopes must be a subset of the client's registered scopes. At present the only OAuth client scope exposed is `prompt:read`. The bearer token can access the approved prompt catalogue and assistant resource routes subject to scope checks. Client-credentials tokens are deliberately blocked from interactive user and organisation-management endpoints.

## Revoke a token

`POST /v1/oauth/revoke` accepts the token and authenticates the confidential client using HTTP Basic or client credential form fields. A client can revoke only its own tokens.

## Security audit

Organisation owners and admins can inspect recent security events:

`GET /v1/oauth/organisations/{org_id}/audit-events?limit=30`

Client creation, secret rotation, client revocation and token issuance are recorded. Never include client secrets or access tokens in audit metadata.

## Important limitations

- OAuth authorisation-code + PKCE, end-user consent, dynamic client registration, discovery metadata, JWKS, OpenID Connect, refresh tokens, and third-party identity federation are not implemented.
- Client credentials are intended for confidential server-side workloads, not browser/mobile public clients.
- The redirect URI list is stored and validated for future authorization-code support; it is not used by the client-credentials grant.
- No token introspection endpoint is exposed; resource servers validate opaque token hashes against PostgreSQL.
- Apply migration 019 before enabling these routes. Configure a high-entropy `ORIOM7_OAUTH_SECRET_PEPPER` and protect database access.
- Production deployment, tests, dependency checks and independent security review remain required.
