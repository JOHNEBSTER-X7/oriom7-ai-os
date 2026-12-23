# ORIOM7 Developer Platform and Billing

## API-key authentication

Send an issued key as `Authorization: Bearer oriom7_...`. The middleware verifies the HMAC-SHA256 digest against the enterprise key table, checks revocation and applies route scopes. Configure `ORIOM7_API_KEY_PEPPER` with a strong secret.

Scope map: prompt catalogue/source routes use `prompt:read` or `prompt:write`; evaluation uses `evaluation:run`; marketplace routes use `marketplace:read`; assistant responses use `prompt:read`. Other routes remain session/OIDC-authenticated.

## Usage and quotas

API-key requests are recorded in `oriom7_usage_events` and counted against the current calendar-month allowance. Initial request caps are Free 1,000, Builder 25,000, Pro 150,000, Enterprise unlimited. This records request counts only; token/cost columns remain zero unless future metering adds provider usage. This first version has a count-then-insert race under concurrent requests; production-grade atomic quota reservations and distributed rate limiting are still required.

## Billing

- `POST /v1/billing/checkout` — create organisation subscription checkout.
- `POST /v1/billing/stripe/webhook` — verify Stripe webhook and update organisation subscription state.

Configure `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `ORIOM7_STRIPE_PRICE_BUILDER`, `ORIOM7_STRIPE_PRICE_PRO`, `ORIOM7_STRIPE_PRICE_ENTERPRISE`, `ORIOM7_BILLING_SUCCESS_URL`, and `ORIOM7_BILLING_CANCEL_URL`. Use Stripe test-mode prices first.

## Database

Apply migration `017_developer_platform_billing.sql` after 016.

## Operational caveats

Webhook processing is signature-verified but not yet backed by an event-id deduplication ledger. Subscription events update plan status; invoice payment failures, proration, cancellation scheduling and billing-period reconciliation need further coverage. Do not enable paid production plans before end-to-end test-mode validation and atomic quota enforcement.
