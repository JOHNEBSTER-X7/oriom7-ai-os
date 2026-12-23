-- Developer console webhook endpoint configuration and delivery audit ledger.
CREATE TABLE IF NOT EXISTS oriom7_webhook_endpoints (
 webhook_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 name TEXT NOT NULL CHECK(length(name) BETWEEN 2 AND 100),
 url TEXT NOT NULL,
 events JSONB NOT NULL,
 secret_hash TEXT NOT NULL,
 enabled BOOLEAN NOT NULL DEFAULT TRUE,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 CHECK(jsonb_typeof(events)='array')
);
CREATE INDEX IF NOT EXISTS oriom7_webhook_org_created_idx
 ON oriom7_webhook_endpoints(org_id,created_at DESC);
CREATE TABLE IF NOT EXISTS oriom7_webhook_deliveries (
 delivery_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 webhook_id UUID NOT NULL REFERENCES oriom7_webhook_endpoints(webhook_id) ON DELETE CASCADE,
 event_type TEXT NOT NULL,
 event_id TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('pending','delivered','failed','retrying')),
 attempt_count INTEGER NOT NULL DEFAULT 0 CHECK(attempt_count>=0),
 response_status INTEGER,
 next_attempt_at TIMESTAMPTZ,
 last_error_code TEXT,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 delivered_at TIMESTAMPTZ,
 UNIQUE(webhook_id,event_id)
);
CREATE INDEX IF NOT EXISTS oriom7_webhook_delivery_due_idx
 ON oriom7_webhook_deliveries(status,next_attempt_at) WHERE status IN ('pending','retrying');
