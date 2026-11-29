-- ORIOM7 public technical resource catalogue.
-- Metadata only by default: no permission to download or redistribute source content is implied.

CREATE TABLE IF NOT EXISTS public_resource_catalog (
    resource_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider TEXT NOT NULL,
    canonical_url TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    resource_type TEXT NOT NULL DEFAULT 'resource',
    products TEXT[] NOT NULL DEFAULT '{}',
    learning_levels TEXT[] NOT NULL DEFAULT '{}',
    featured BOOLEAN NOT NULL DEFAULT FALSE,
    link_label TEXT NOT NULL DEFAULT 'Resource',
    published_at TIMESTAMPTZ,
    rights_status TEXT NOT NULL DEFAULT 'unknown'
        CHECK (rights_status IN ('unknown', 'metadata_only', 'review_required',
          'permitted_download', 'permitted_internal_use', 'redistribution_permitted',
          'restricted', 'rejected')),
    source_feed_url TEXT NOT NULL,
    source_record_hash TEXT NOT NULL,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (provider, canonical_url)
);

CREATE INDEX IF NOT EXISTS public_resource_provider_type_idx
    ON public_resource_catalog(provider, resource_type);
CREATE INDEX IF NOT EXISTS public_resource_products_gin_idx
    ON public_resource_catalog USING GIN(products);
CREATE INDEX IF NOT EXISTS public_resource_catalog_featured_idx
    ON public_resource_catalog(provider, featured DESC, published_at DESC NULLS LAST);

CREATE TABLE IF NOT EXISTS public_resource_scan_runs (
    scan_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider TEXT NOT NULL,
    source_url TEXT NOT NULL,
    feed_hash TEXT NOT NULL,
    discovered_count INTEGER NOT NULL DEFAULT 0,
    inserted_count INTEGER NOT NULL DEFAULT 0,
    updated_count INTEGER NOT NULL DEFAULT 0,
    unchanged_count INTEGER NOT NULL DEFAULT 0,
    completed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS public_resource_scan_runs_provider_time_idx
    ON public_resource_scan_runs(provider, created_at DESC);
