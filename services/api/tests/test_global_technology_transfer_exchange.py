from pathlib import Path

def test_global_technology_transfer_migration_defines_unified_tenant_scoped_case_model():
    migration = (Path(__file__).parents[1] / "migrations" / "049_global_technology_transfer_exchange.sql").read_text()
    assert "CREATE TABLE IF NOT EXISTS oriom7_commercialisation_cases" in migration
    assert "REFERENCES oriom7_organisations(org_id) ON DELETE CASCADE" in migration
    assert "REFERENCES oriom7_technology_opportunities(opportunity_id)" in migration
    assert "REFERENCES oriom7_ip_assets(ip_asset_id)" in migration
    assert "REFERENCES oriom7_technology_transfer_offices(tto_id)" in migration
    assert "REFERENCES oriom7_technology_deal_rooms(deal_room_id)" in migration

def test_global_technology_transfer_evidence_and_participant_defaults_are_conservative():
    migration = (Path(__file__).parents[1] / "migrations" / "049_global_technology_transfer_exchange.sql").read_text()
    assert "DEFAULT 'unverified'" in migration
    assert "DEFAULT 'not_recorded'" in migration
    assert "rights_holder_confirmed" in migration
    assert "consent_recorded" in migration

def test_global_technology_transfer_case_event_log_is_append_only_by_contract():
    migration = (Path(__file__).parents[1] / "migrations" / "049_global_technology_transfer_exchange.sql").read_text()
    assert "oriom7_commercialisation_case_events" in migration
    assert "event_type TEXT NOT NULL" in migration
    assert "actor_subject TEXT NOT NULL" in migration
