# ORIOM7 OAuth developer applications

## Supported OAuth 2.0 grants

ORIOM7 supports confidential OAuth clients with:
- `client_credentials` for machine-to-machine access.
- `authorization_code` with mandatory PKCE S256 for signed-in end-user authorisation.
- `refresh_token` with rotation and one-time use.

This is not an OpenID Connect provider. ID tokens, OIDC discovery/JWKS, federation, dynamic registration and implicit/password grants are not supported.

## Register an application

An authenticated organisation owner or admin registers a client at `POST /v1/oauth/organisations/{org_id}/clients`.

Example body:

```json
{
  "name": "Example application",
  "scopes": ["prompt:read"],
  "redirect_uris": ["https://app.example.com/oauth/callback"],
  "grant_types": ["client_credentials", "authorization_code", "refresh_token"]
}
```

Redirect URIs are exact-match validated. HTTPS is required except for localhost loopback development. Client secrets are shown once and stored only as HMAC digests. Configure a high-entropy `ORIOM7_OAUTH_SECRET_PEPPER` in a secret manager.

## Authorisation Code + PKCE

1. The application creates a cryptographically random PKCE `code_verifier` (43–128 permitted characters) and its S256 `code_challenge`.
2. Redirect the signed-in user to `GET /v1/oauth/authorize` with `client_id`, exact `redirect_uri`, `response_type=code`, `scope`, random `state`, `code_challenge` and `code_challenge_method=S256`.
3. ORIOM7 validates the client, redirect URI, grant and scope, and returns consent details. The first-party consent page is `/oauth/consent`.
4. The first-party consent page receives a short-lived, single-use request handle bound to the signed-in subject and exact client, redirect URI, state, scope and PKCE challenge. The user approves or denies at `POST /v1/oauth/authorize/consent`; the handle is consumed atomically to prevent replay or altered consent submissions. Approval records consent and returns a redirect target containing a short-lived, single-use authorisation code and the original state. Denial returns `access_denied` with the original state.
5. The application exchanges the code at `POST /v1/oauth/token` using URL-encoded form data, confidential client authentication, `grant_type=authorization_code`, the same `redirect_uri`, the code and the original `code_verifier`.
6. The code is consumed atomically, expires after five minutes and cannot be reused. The token endpoint verifies the S256 challenge.

Example token exchange fields:

```
grant_type=authorization_code
code=...
redirect_uri=https://app.example.com/oauth/callback
code_verifier=...
```

The client must authenticate using HTTP Basic or client credential form fields. Browser/mobile public-client support without a client secret is not implemented; do not embed confidential secrets in those applications.

## Tokens and refresh rotation

Access tokens are opaque, HMAC-hashed at rest and expire after 15 minutes. Authorisation-code exchanges also return a refresh token, valid for up to 30 days. Each refresh-token use revokes the previous token row and issues a replacement refresh token. Reuse of an old refresh token fails. Refresh tokens are bound to the client and rechecked against current user consent.

`POST /v1/oauth/revoke` authenticates the client and revokes the supplied access or refresh token. Users can revoke their own grant using `DELETE /v1/oauth/organisations/{org_id}/clients/{client_id}/consent`. Revoking consent also revokes that user's active tokens for the application.

## Client administration and audit

- List clients: `GET /v1/oauth/organisations/{org_id}/clients`
- Rotate client secret: `POST /v1/oauth/organisations/{org_id}/clients/{client_id}/rotate-secret`
- Revoke client: `DELETE /v1/oauth/organisations/{org_id}/clients/{client_id}`
- Audit events: `GET /v1/oauth/organisations/{org_id}/audit-events?limit=30`

Client creation, secret rotation, revocation, consent decisions and token issuance are audited. Secrets, authorisation codes and bearer tokens are never written to audit metadata.

## Required migration and production controls

Apply migrations 019–021 after 011–018. Migration 020 adds authorisation-code, consent and refresh-token storage; migration 021 adds single-use, subject-bound consent request handles. Configure `ORIOM7_OAUTH_SECRET_PEPPER` independently from the API-key pepper. Protect the database and all signing/pepper secrets.

The current resource scope is only `prompt:read`. OAuth bearer tokens are accepted by approved prompt catalogue and assistant resource routes; each endpoint still enforces scope mapping. This implementation has not been security-audited, load-tested or deployment-validated. Add CSRF/origin protections appropriate to the deployment's session model, test cookie and proxy behaviour, rate-limit token and consent endpoints, and validate all flows before production.