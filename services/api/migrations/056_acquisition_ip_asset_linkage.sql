-- Link acquisition screening records to registered IP assets within the same tenant.
ALTER TABLE oriom7_technology_acquisition_screens
    ADD COLUMN IF NOT EXISTS ip_asset_id UUID
    REFERENCES oriom7_ip_assets(ip_asset_id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_acquisition_screens_org_ip_asset
    ON oriom7_technology_acquisition_screens(org_id, ip_asset_id)
    WHERE ip_asset_id IS NOT NULL;
