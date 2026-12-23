# ORIOM7 Prompt Marketplace API

## Routes

- `GET /v1/marketplace/listings` — browse published listings (authenticated).
- `GET /v1/marketplace/listings/{listing_id}` — listing metadata; prompt body is withheld.
- `POST /v1/marketplace/listings` — creator submits a draft listing.
- `POST /v1/marketplace/listings/{listing_id}/review` — operator publishes, rejects or returns a draft.
- `POST /v1/marketplace/listings/{listing_id}/checkout` — create Stripe-hosted one-time or subscription checkout.
- `POST /v1/marketplace/stripe/webhook` — verify Stripe signature and mark completed purchases paid.
- `GET /v1/marketplace/purchases` — buyer's paid purchases and prompt content.

All marketplace routes except Stripe webhook require authenticated ORIOM7 identity. Listing review requires `ORIOM7_PROMPT_IMPORT_TOKEN`. The webhook uses `STRIPE_WEBHOOK_SECRET`.

## Environment

Configure `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `ORIOM7_MARKETPLACE_SUCCESS_URL`, and `ORIOM7_MARKETPLACE_CANCEL_URL`. Never commit secrets. Subscription listings must reference a Stripe Price ID already configured in Stripe. One-time listing prices are passed to Checkout as inline price data.

## Database

Apply migration `015_prompt_marketplace.sql` after migrations 011–014.

## Important limitations

This is an initial marketplace foundation, not a complete subscription-management system. It currently handles Checkout completion and purchase access; refunds, subscription renewal/cancellation state, creator payouts, tax/VAT, dispute handling, moderation workflows and rate/abuse controls require additional work. Creator earnings are not paid out by this implementation. Do not advertise creator revenue sharing until Stripe Connect onboarding, KYC, payout ledger, tax handling and reconciliation are implemented and independently reviewed.
