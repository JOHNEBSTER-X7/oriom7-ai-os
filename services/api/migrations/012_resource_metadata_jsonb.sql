-- Add a JSONB metadata envelope for structured provider-specific public metadata.
-- Existing rows remain valid and default to an empty object.
ALTER TABLE public_resource_catalog
    ADD COLUMN IF NOT EXISTS metadata JSONB NOT NULL DEFAULT '{}'::jsonb;

CREATE INDEX IF NOT EXISTS public_resource_catalog_metadata_gin_idx
    ON public_resource_catalog USING GIN(metadata);
