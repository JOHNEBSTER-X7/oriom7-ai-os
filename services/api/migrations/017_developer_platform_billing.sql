-- Subscription state and checkout session ledger for ORIOM7 organisations.
ALTER TABLE oriom7_organisations
 ADD COLUMN IF NOT EXISTS plan_id TEXT NOT NULL DEFAULT 'free',
 ADD COLUMN IF NOT EXISTS stripe_customer_id TEXT,
 ADD COLUMN IF NOT EXISTS stripe_subscription_id TEXT,
 ADD COLUMN IF NOT EXISTS subscription_status TEXT NOT NULL DEFAULT 'inactive',
 ADD COLUMN IF NOT EXISTS billing_period_end TIMESTAMPTZ,
 ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();
CREATE UNIQUE INDEX IF NOT EXISTS oriom7_org_stripe_subscription_idx
 ON oriom7_organisations(stripe_subscription_id) WHERE stripe_subscription_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS oriom7_billing_sessions (
 session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 stripe_session_id TEXT NOT NULL UNIQUE,
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 plan_id TEXT NOT NULL CHECK(plan_id IN ('builder','pro','enterprise')),
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','completed','expired','failed')),
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
