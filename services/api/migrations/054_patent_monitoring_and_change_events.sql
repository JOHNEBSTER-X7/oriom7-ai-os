-- Tenant-scoped patent monitoring subscriptions and detected evidence changes.
CREATE TABLE IF NOT EXISTS oriom7_patent_monitor_watches (
 watch_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 ip_asset_id UUID NOT NULL REFERENCES oriom7_ip_assets(ip_asset_id) ON DELETE CASCADE,
 created_by TEXT NOT NULL,
 provider TEXT NOT NULL CHECK(provider IN ('uspto_odp','epo_ops')),
 cadence_hours INTEGER NOT NULL DEFAULT 168 CHECK(cadence_hours BETWEEN 24 AND 2160),
 status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused','needs_attention')),
 last_checked_at TIMESTAMPTZ,
 next_check_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 last_snapshot_id UUID REFERENCES oriom7_patent_portfolio_snapshots(snapshot_id) ON DELETE SET NULL,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(org_id,ip_asset_id,provider)
);
CREATE INDEX IF NOT EXISTS idx_patent_watches_due
 ON oriom7_patent_monitor_watches(status,next_check_at) WHERE status='active';
CREATE TABLE IF NOT EXISTS oriom7_patent_monitor_events (
 event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 org_id UUID NOT NULL REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE,
 watch_id UUID NOT NULL REFERENCES oriom7_patent_monitor_watches(watch_id) ON DELETE CASCADE,
 ip_asset_id UUID NOT NULL REFERENCES oriom7_ip_assets(ip_asset_id) ON DELETE CASCADE,
 provider TEXT NOT NULL,
 event_type TEXT NOT NULL CHECK(event_type IN ('baseline_created','family_members_added','family_members_removed','legal_event_added','assignment_records_changed','provider_check_failed')),
 severity TEXT NOT NULL DEFAULT 'info' CHECK(severity IN ('info','low','medium','high','critical')),
 summary TEXT NOT NULL,
 previous_value JSONB NOT NULL DEFAULT 'null'::jsonb,
 current_value JSONB NOT NULL DEFAULT 'null'::jsonb,
 source_url TEXT,
 detected_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 acknowledged_at TIMESTAMPTZ,
 acknowledged_by TEXT
);
CREATE INDEX IF NOT EXISTS idx_patent_monitor_events_org_date
 ON oriom7_patent_monitor_events(org_id,detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_patent_monitor_events_watch
 ON oriom7_patent_monitor_events(watch_id,detected_at DESC);
