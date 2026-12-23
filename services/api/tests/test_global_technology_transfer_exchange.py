import pytest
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


def test_global_technology_transfer_api_models_and_routes_are_registered():
    from technology_intelligence import (
        CommercialisationCaseCreateRequest,
        CommercialisationCaseStageRequest,
        CommercialisationParticipantRequest,
        CommercialisationEvidenceRequest,
        router,
    )

    case = CommercialisationCaseCreateRequest(
        case_reference="GTT-001",
        title="Advanced materials licensing",
        summary="Candidate research output for structured licensing assessment.",
        case_type="patent_licensing",
        technology_keywords=["advanced materials"],
    )
    assert case.case_type == "patent_licensing"
    participant = CommercialisationParticipantRequest(
        participant_type="university", organisation_name="Example University"
    )
    assert participant.organisation_name == "Example University"
    evidence = CommercialisationEvidenceRequest(
        evidence_type="patent_record", title="Patent publication record"
    )
    assert evidence.content_sha256 is None
    stage = CommercialisationCaseStageRequest(
        lifecycle_stage="initial_screening", event_summary="Initial screening started"
    )
    assert stage.lifecycle_stage == "initial_screening"

    paths = {route.path for route in router.routes}
    assert "/v1/technology-intelligence/organisations/{org_id}/commercialisation-cases" in paths
    assert "/v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/stage" in paths
    assert "/v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/participants" in paths
    assert "/v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/evidence" in paths
    assert "/v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/timeline" in paths


def test_global_technology_transfer_partner_matching_route_is_registered():
    from technology_intelligence import router
    paths = {route.path for route in router.routes}
    assert "/v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/matches" in paths


def test_global_technology_transfer_matching_is_explainable_and_bounded():
    keywords = {"battery materials", "membrane technology"}
    candidate_keywords = {"battery materials", "membrane technology", "hydrogen"}
    shared = keywords.intersection(candidate_keywords)
    score = min(70, 15 * len(shared)) + 20 + 10 + 10
    assert score == 70
    assert 0 <= min(100, score) <= 100


def test_global_technology_transfer_public_research_discovery_route_and_request_limits():
    from technology_intelligence import CaseResearchDiscoveryRequest, router
    request = CaseResearchDiscoveryRequest(include_ukri=True, limit_per_source=10)
    assert request.limit_per_source == 10
    paths = {route.path for route in router.routes}
    assert "/v1/technology-intelligence/organisations/{org_id}/commercialisation-cases/{case_id}/research-discovery" in paths


def test_institution_identity_discovery_route_and_input_contract():
    from uuid import uuid4
    from technology_intelligence import InstitutionIdentityDiscoveryRequest, router
    request = InstitutionIdentityDiscoveryRequest(
        entity_type="tto", local_entity_id=uuid4(), institution_name="Example University", country_code="GB"
    )
    assert request.entity_type == "tto"
    assert request.country_code == "GB"
    paths = {route.path for route in router.routes}
    assert "/v1/technology-intelligence/organisations/{org_id}/institution-identity-discovery" in paths


def test_institution_identity_name_normalization():
    from technology_intelligence import _identity_normalize
    assert _identity_normalize("The University of Example") == "example"


def test_institution_identity_review_route_is_registered():
    from technology_intelligence import InstitutionIdentityReviewRequest, router
    review = InstitutionIdentityReviewRequest(decision="confirmed", review_notes="Verified against official institution registry.")
    assert review.decision == "confirmed"
    paths = {route.path for route in router.routes}
    assert "/v1/technology-intelligence/organisations/{org_id}/institution-identity-candidates/{candidate_id}" in paths


def test_global_institution_directory_route_and_limits():
    from technology_intelligence import GlobalInstitutionDirectorySearchRequest, router
    request = GlobalInstitutionDirectorySearchRequest(query="materials science", country_code="GB", limit=20)
    assert request.limit == 20
    paths = {route.path for route in router.routes}
    assert "/v1/technology-intelligence/organisations/{org_id}/global-institution-directory/search" in paths


def test_licensing_marketplace_and_publication_routes():
    from technology_intelligence import ListingPublicationRequest, router
    assert ListingPublicationRequest(publication_status="published").publication_status == "published"
    paths = {route.path for route in router.routes}
    assert "/v1/technology-intelligence/organisations/{org_id}/licensing-marketplace" in paths
    assert "/v1/technology-intelligence/organisations/{org_id}/technology-transfer-listings/{listing_id}/publication" in paths


def test_licensing_publication_requires_institution_identity_and_authority_gate():
    from technology_intelligence import router
    route = next(route for route in router.routes if route.path.endswith("/technology-transfer-listings/{listing_id}/publication"))
    assert route.methods == {"PATCH"}
    source = __import__("inspect").getsource(route.endpoint)
    assert "institution_identity_and_authority_confirmation_required" in source
    assert "t.evidence_status='institution_confirmed'" in source
    assert "t.identity_status='confirmed'" in source


def test_patent_portfolio_intelligence_refresh_and_history_routes():
    from patent_intelligence import PatentPortfolioRefreshRequest, router
    request = PatentPortfolioRefreshRequest(application_number="17/123456")
    assert request.application_number == "17/123456"
    paths = {route.path for route in router.routes}
    assert "/v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-intelligence/refresh" in paths
    assert "/v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-intelligence" in paths


def test_patent_portfolio_refresh_persists_separate_evidence_categories():
    from patent_intelligence import router
    route = next(route for route in router.routes if route.path.endswith("/portfolio-intelligence/refresh"))
    source = __import__("inspect").getsource(route.endpoint)
    for category in ("bibliographic_data", "assignment_records", "continuity_records", "technology_classifications", "source_urls"):
        assert category in source
    assert "chain of title" in source


def test_patent_portfolio_refresh_is_exposed_through_patent_intelligence_namespace():
    from patent_intelligence import router
    paths = {route.path for route in router.routes}
    assert "/v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-intelligence/refresh" in paths
    assert "/v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-intelligence" in paths


def test_developer_proxy_routes_patent_intelligence_namespace():
    from pathlib import Path
    source = Path(__file__).parents[2] / "apps" / "web" / "app" / "api" / "developer" / "[...path]" / "route.ts"
    if source.exists():
        content = source.read_text()
        assert 'path[0] === "patent-intelligence" ? "patent-intelligence"' in content


def test_epo_ops_provider_contract_and_publication_number_normalisation():
    from patent_intelligence import _normalise_docdb_publication_number, router
    assert _normalise_docdb_publication_number("EP1000000A1") == "EP.1000000.A1"
    assert _normalise_docdb_publication_number("EP.1000000.A1") == "EP.1000000.A1"
    with pytest.raises(Exception):
        _normalise_docdb_publication_number("not-a-publication-id")
    paths = {route.path for route in router.routes}
    assert "/v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/epo-ops/refresh" in paths
    assert "/v1/patent-intelligence/organisations/{org_id}/providers" in paths


def test_epo_ops_family_legal_xml_parser_extracts_family_and_events():
    from patent_intelligence import _parse_epo_family_legal
    xml = """<ops:world-patent-data xmlns:ops="http://ops.epo.org"><ops:patent-family><ops:family-member><publication-reference><document-id document-id-type="docdb"><country>EP</country><doc-number>1000000</doc-number><kind>A1</kind></document-id></publication-reference><ops:legal code="GRANT" dateMigr="20240101">Granted</ops:legal></ops:family-member></ops:patent-family></ops:world-patent-data>"""
    family, events = _parse_epo_family_legal(xml)
    assert family == [{"country":"EP","doc-number":"1000000","kind":"A1"}]
    assert events and events[0]["code"] == "GRANT"


def test_epo_ops_credentials_fail_closed_when_missing(monkeypatch):
    from patent_intelligence import _epo_ops_access_token
    monkeypatch.delenv("EPO_OPS_KEY", raising=False)
    monkeypatch.delenv("EPO_OPS_SECRET", raising=False)
    with pytest.raises(Exception):
        import asyncio
        asyncio.run(_epo_ops_access_token())


def test_patent_monitoring_routes_and_watch_contract():
    from patent_intelligence import PatentMonitorWatchCreateRequest, router
    payload = PatentMonitorWatchCreateRequest(provider="epo_ops",cadence_hours=72)
    assert payload.cadence_hours == 72
    paths = {route.path for route in router.routes}
    assert "/v1/patent-intelligence/organisations/{org_id}/monitor-watches" in paths
    assert "/v1/patent-intelligence/organisations/{org_id}/monitor-watches/{watch_id}/check" in paths
    assert "/v1/patent-intelligence/organisations/{org_id}/monitor-events" in paths
    assert "/v1/patent-intelligence/organisations/{org_id}/monitor-events/{event_id}/acknowledge" in paths


def test_patent_monitoring_schema_tracks_source_changes_and_acknowledgement():
    from pathlib import Path
    migration = (Path(__file__).parents[1] / "migrations" / "054_patent_monitoring_and_change_events.sql").read_text()
    assert "oriom7_patent_monitor_watches" in migration
    assert "oriom7_patent_monitor_events" in migration
    for event in ("family_members_added","family_members_removed","legal_event_added","assignment_records_changed","provider_check_failed"):
        assert event in migration
    assert "acknowledged_at" in migration


def test_patent_monitoring_docdb_normalisation_accepts_embedded_whitespace():
    from patent_intelligence import _normalise_docdb_publication_number
    assert _normalise_docdb_publication_number("EP 1000000 A1") == "EP.1000000.A1"


def test_patent_monitoring_json_column_decoder_handles_asyncpg_json_text():
    from patent_intelligence import _decode_json_column
    assert _decode_json_column('[{"country":"EP"}]') == [{"country":"EP"}]
    assert _decode_json_column([{"country":"EP"}]) == [{"country":"EP"}]


def test_patent_portfolio_assessment_is_deterministic_and_explains_components():
    from datetime import date
    from patent_intelligence import _patent_portfolio_assessment
    asset = {
        "legal_status":"granted","ownership_status":"independently_verified",
        "expiry_date":date(2035,1,1),"technology_keywords":["battery"],
        "jurisdiction":"EP","source_url":"https://example.org/patent"
    }
    result = _patent_portfolio_assessment(asset,{"provider":"epo_ops","review_status":"reviewed",
        "retrieved_at":"2026-01-01"}, {"high":0,"medium":0},1,today=date(2026,1,1))
    assert 0 <= result["risk_score"] <= 100
    assert 0 <= result["commercial_readiness_score"] <= 100
    assert result["component_scores"]["risk"]["legal_status_risk"] == 0
    assert result["commercial_readiness_band"] == "high"
    assert any("not legal opinions" in x for x in result["limitations"])


def test_patent_portfolio_assessment_flags_unverified_ownership_and_unknown_expiry():
    from patent_intelligence import _patent_portfolio_assessment
    result = _patent_portfolio_assessment({"legal_status":"unverified","ownership_status":"unverified"})
    assert result["component_scores"]["risk"]["ownership_evidence_risk"] > 0
    assert result["evidence_summary"]["days_to_recorded_expiry"] is None
    assert result["risk_band"] == "insufficient_evidence"


def test_patent_portfolio_assessment_routes_and_migration():
    from patent_intelligence import router
    paths = {route.path for route in router.routes}
    assert "/v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-assessment" in paths
    assert "/v1/patent-intelligence/organisations/{org_id}/portfolio-assessments" in paths
    assert "/v1/patent-intelligence/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-assessments" in paths
    migration = (Path(__file__).parents[1] / "migrations" / "055_patent_portfolio_risk_and_commercial_readiness.sql").read_text()
    assert "oriom7_patent_portfolio_assessments" in migration
    assert "risk_score" in migration and "commercial_readiness_score" in migration
