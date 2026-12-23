from technology_intelligence import _openalex_profile, _crossref_profile


def test_openalex_profile_extracts_institutions_and_publication_metadata():
    profile = _openalex_profile({
        "id": "https://openalex.org/W123",
        "title": "Battery materials discovery",
        "doi": "https://doi.org/10.example/test",
        "publication_year": 2025,
        "authorships": [{
            "author": {"id": "https://openalex.org/A1", "display_name": "A Researcher"},
            "institutions": [{"id": "https://openalex.org/I1", "display_name": "Example University", "country_code": "GB"}],
        }],
    })
    assert profile["title"] == "Battery materials discovery"
    assert profile["institutions"][0]["name"] == "Example University"
    assert profile["authors"][0]["name"] == "A Researcher"


def test_crossref_profile_preserves_doi_publisher_and_affiliation():
    profile = _crossref_profile({
        "title": ["Quantum materials"],
        "DOI": "10.1234/example",
        "publisher": "Example Press",
        "author": [{"given": "Ada", "family": "Lovelace", "affiliation": [{"name": "Example Institute"}]}],
    })
    assert profile["doi"] == "10.1234/example"
    assert profile["publisher"] == "Example Press"
    assert profile["authors"][0]["affiliation"][0]["name"] == "Example Institute"

def test_ip_asset_demand_match_route_is_tenant_scoped_and_explainable():
    from technology_intelligence import router

    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/ip-demand-matches"
    )
    assert "GET" in route.methods
    assert {item.name for item in route.dependant.query_params} >= {"ip_asset_id", "demand_id", "limit"}
    assert {item.name for item in route.dependant.path_params} >= {"org_id"}
    # The route contract uses the authenticated subject dependency and explicit tenant path.
    assert route.dependant.dependencies



def test_acquisition_screen_can_link_ip_asset_and_exposes_latest_ip_assessment():
    from pathlib import Path
    from technology_intelligence import TechnologyAcquisitionScreenRequest, router

    payload = TechnologyAcquisitionScreenRequest(
        ip_asset_id="00000000-0000-0000-0000-000000000001",
        target_name="Battery storage patent portfolio",
        target_type="patent_portfolio",
        strategic_fit=4,
        technology_maturity=3,
        ip_position=2,
        market_potential=4,
        commercial_evidence=2,
        team_and_execution=3,
        regulatory_and_compliance=3,
        integration_feasibility=4,
        rationale="Initial analyst screening; ownership and commercial rights remain to be verified.",
    )
    assert payload.ip_asset_id.endswith("0001")

    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/acquisition-screens"
        and "GET" in item.methods
    )
    source = __import__("inspect").getsource(route.endpoint)
    assert "ip_asset_id::text" in source
    assert "oriom7_patent_portfolio_assessments" in source
    assert "linked_ip_risk_score" in source

    migration = (Path(__file__).parents[1] / "migrations" / "056_acquisition_ip_asset_linkage.sql").read_text()
    assert "ADD COLUMN IF NOT EXISTS ip_asset_id UUID" in migration
    assert "REFERENCES oriom7_ip_assets(ip_asset_id)" in migration

def test_consolidated_commercialisation_intelligence_route_contract():
    from technology_intelligence import router

    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/commercialisation-intelligence"
    )
    assert "GET" in route.methods
    assert {item.name for item in route.dependant.query_params} >= {"sector", "keyword", "limit"}
    assert {item.name for item in route.dependant.path_params} >= {"org_id"}
    source = __import__("inspect").getsource(route.endpoint)
    for table in (
        "oriom7_technology_readiness_projects",
        "oriom7_technology_opportunities",
        "oriom7_corporate_demand_profiles",
        "oriom7_ip_assets",
        "oriom7_patent_portfolio_assessments",
        "oriom7_technology_acquisition_screens",
    ):
        assert table in source
    assert "tenant-scoped" in source
    assert "willingness to transact" in source

def test_commercialisation_discovery_exposes_uk_eu_and_company_sources():
    from technology_intelligence import CommercialisationDiscoveryRequest, router

    payload = CommercialisationDiscoveryRequest(
        topic="battery storage",
        include_ukri_awards=True,
        include_cordis_projects=True,
        include_uk_company_candidates=True,
        country_code="GB",
    )
    assert payload.include_ukri_awards is True
    assert payload.include_cordis_projects is True
    assert payload.include_uk_company_candidates is True
    assert payload.country_code == "GB"

    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/commercialisation-discovery"
    )
    source = __import__("inspect").getsource(route.endpoint)
    for provider in ("_ukri_gtr_search", "_cordis_consortia", "_companies_house_search"):
        assert provider in source
    for category in ("ukri_research_awards", "eu_research_projects", "uk_company_candidates"):
        assert category in source
    assert "not verified spinouts" in source

def test_institution_spinout_discovery_contract_and_guardrails():
    from technology_intelligence import InstitutionSpinoutDiscoveryRequest, router

    payload = InstitutionSpinoutDiscoveryRequest(
        topic="quantum computing",
        country_code="GB",
        include_company_candidates=True,
        limit=15,
    )
    assert payload.topic == "quantum computing"
    assert payload.country_code == "GB"
    assert payload.include_company_candidates is True
    assert payload.limit == 15

    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/institution-spinout-discovery"
    )
    assert "POST" in route.methods
    assert {item.name for item in route.dependant.path_params} >= {"org_id"}
    source = __import__("inspect").getsource(route.endpoint)
    for provider in ("_ukri_gtr_search", "_cordis_consortia", "_companies_house_search"):
        assert provider in source
    for guardrail in ("spinout status", "IP ownership", "licensing authority"):
        assert guardrail in source

def test_researcher_inventor_discovery_contract_and_identity_guardrails():
    from technology_intelligence import ResearcherInventorDiscoveryRequest, router

    payload = ResearcherInventorDiscoveryRequest(
        topic="solid state batteries",
        institution_openalex_id="https://openalex.org/I123456789",
        from_year=2020,
        limit=25,
    )
    assert payload.institution_openalex_id.endswith("I123456789")
    assert payload.from_year == 2020
    assert payload.limit == 25

    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/researcher-inventor-discovery"
    )
    assert "POST" in route.methods
    source = __import__("inspect").getsource(route.endpoint)
    assert "api.openalex.org/works" in source
    assert "provider_author_record_unverified" in source
    assert "inventorship" in source
    assert "chain of title" in source

def test_orcid_checksum_and_public_profile_extraction():
    from technology_intelligence import _valid_orcid_checksum, _orcid_public_profile

    assert _valid_orcid_checksum("0000-0002-1825-0097") is True
    assert _valid_orcid_checksum("0000-0002-1825-0098") is False

    profile = _orcid_public_profile({
        "orcid-identifier": {"path": "0000-0002-1825-0097"},
        "person": {
            "name": {
                "given-names": {"value": "Ada"},
                "family-name": {"value": "Lovelace"},
            },
            "other-names": {"other-name": [{"content": "Augusta Ada King"}]},
        },
        "activities-summary": {
            "employments": {"employment-summary": [{
                "role-title": "Research Fellow",
                "organization": {"name": "Example University",
                                 "address": {"city": "London", "country": "GB"}},
                "start-date": {"year": {"value": "2022"}},
            }]},
            "educations": {"education-summary": [{
                "role-title": "Doctoral Researcher",
                "organization": {"name": "Example Institute"},
            }]},
            "works": {"group": [{
                "work-summary": [{
                    "title": {"title": {"value": "Analytical Engines"}},
                    "type": "journal-article",
                    "put-code": 123,
                }]
            }]},
        },
    })
    assert profile["name"] == "Ada Lovelace"
    assert profile["employments"][0]["organization_name"] == "Example University"
    assert profile["educations"][0]["organization_name"] == "Example Institute"
    assert profile["works"][0]["title"] == "Analytical Engines"


def test_orcid_profile_route_contract_and_token_guardrail():
    from technology_intelligence import ORCIDProfileRequest, router

    payload = ORCIDProfileRequest(orcid="0000-0002-1825-0097")
    assert payload.orcid == "0000-0002-1825-0097"
    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/orcid-public-profile"
    )
    assert "POST" in route.methods
    source = __import__("inspect").getsource(route.endpoint)
    assert "_valid_orcid_checksum" in source
    assert "_fetch_orcid_public_record" in source
    assert "identity_status" in source

def test_researcher_identity_reconciliation_contract_and_guardrails():
    from technology_intelligence import ResearcherIdentityReconciliationRequest, router

    payload = ResearcherIdentityReconciliationRequest(
        openalex_author_id="https://openalex.org/A123456789",
        orcid="0000-0002-1825-0097",
        works_limit=75,
    )
    assert payload.works_limit == 75
    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/researcher-identity-reconciliation"
    )
    assert "POST" in route.methods
    source = __import__("inspect").getsource(route.endpoint)
    for marker in ("openalex_orcid_identifier_exact_match", "shared_dois",
                   "candidate_reconciliation_not_independent_identity_verification",
                   "no researcher-to-inventor or graph relationship is created"):
        assert marker in source


def test_orcid_doi_overlap_normalisation_logic():
    from technology_intelligence import _orcid_public_profile

    profile = _orcid_public_profile({
        "orcid-identifier": {"path": "0000-0002-1825-0097"},
        "person": {},
        "activities-summary": {
            "works": {"group": [{
                "work-summary": [{
                    "title": {"title": {"value": "Battery research"}},
                    "external-ids": {"external-id": [{
                        "external-id-type": "doi",
                        "external-id-value": "https://doi.org/10.1234/EXAMPLE",
                    }]},
                }]
            }]}
        },
    })
    external = profile["works"][0]["external_ids"]["external-id"][0]
    assert external["external-id-value"] == "https://doi.org/10.1234/EXAMPLE"

def test_researcher_identity_review_workflow_contract_and_tenant_guards():
    from technology_intelligence import (
        ResearcherIdentityReviewCreateRequest,
        ResearcherIdentityReviewDecisionRequest,
        router,
    )

    candidate = ResearcherIdentityReviewCreateRequest(
        openalex_author_id="https://openalex.org/A123456789",
        orcid="0000-0002-1825-0097",
        display_name="Ada Researcher",
        candidate_classification="provider_identifier_link_match",
        evidence={"doi_overlap_count": 2},
        evidence_urls=["https://example.org/evidence"],
    )
    assert candidate.display_name == "Ada Researcher"
    decision = ResearcherIdentityReviewDecisionRequest(
        review_status="needs_more_evidence",
        reviewer_notes="Confirm institutional affiliation.",
    )
    assert decision.review_status == "needs_more_evidence"

    expected = {
        "/v1/technology-intelligence/organisations/{org_id}/researcher-identity-reviews": {"POST", "GET"},
        "/v1/technology-intelligence/organisations/{org_id}/researcher-identity-reviews/{review_id}/decision": {"POST"},
        "/v1/technology-intelligence/organisations/{org_id}/researcher-identity-reviews/{review_id}/events": {"GET"},
    }
    for path, methods in expected.items():
        route = next(item for item in router.routes if getattr(item, "path", "") == path)
        assert methods.issubset(route.methods)
        source = __import__("inspect").getsource(route.endpoint)
        assert "_member(request, org_id, subject" in source


def test_researcher_identity_review_decision_is_audited_transactionally():
    from technology_intelligence import router

    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/researcher-identity-reviews/{review_id}/decision"
    )
    source = __import__("inspect").getsource(route.endpoint)
    assert "conn.transaction()" in source
    assert "FOR UPDATE" in source
    assert "oriom7_researcher_identity_review_events" in source
    assert "reviewer_subject" in source

def test_researcher_relationship_graph_api_contract_and_review_gate():
    from technology_intelligence import ResearcherRelationshipCreateRequest, router

    payload = ResearcherRelationshipCreateRequest(
        researcher_review_id="00000000-0000-0000-0000-000000000001",
        subject_identifier="https://openalex.org/A123456789",
        relationship_type="affiliated_with",
        object_type="institution",
        object_identifier="https://ror.org/03yrm5c26",
        source_provider="openalex",
        source_url="https://openalex.org/A123456789",
    )
    assert payload.relationship_type == "affiliated_with"
    expected = {
        "/v1/technology-intelligence/organisations/{org_id}/researcher-relationships": {"POST", "GET"},
    }
    for path, methods in expected.items():
        route = next(item for item in router.routes if getattr(item, "path", "") == path)
        assert methods.issubset(route.methods)
    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/researcher-relationships"
        and "POST" in item.methods
    )
    source = __import__("inspect").getsource(route.endpoint)
    assert "researcher_identifier_not_linked_to_review" in source
    assert "rejected_researcher_candidate_cannot_be_linked" in source
    assert 'status = "tenant_reviewed" if review["review_status"] == "confirmed" else "review_candidate"' in source

def test_researcher_commercialisation_match_route_contract_and_evidence_gates():
    from technology_intelligence import router

    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/researcher-commercialisation-matches"
    )
    assert "GET" in route.methods
    assert {item.name for item in route.dependant.query_params} >= {"review_id", "limit"}
    source = __import__("inspect").getsource(route.endpoint)
    assert "review_status='confirmed'" in source
    assert "evidence_status IN ('tenant_reviewed','institution_confirmed','rights_holder_confirmed')" in source
    assert "oriom7_corporate_demand_profiles" in source
    assert "oriom7_technology_opportunities" in source
    assert "shared_exact_keywords" in source
    assert "does not contact researchers" in source

def test_institution_technology_capability_discovery_contract():
    from technology_intelligence import InstitutionTechnologyCapabilityRequest, router

    payload = InstitutionTechnologyCapabilityRequest(
        institution_openalex_id="https://openalex.org/I123456789",
        topic="battery storage",
        from_year=2021,
        limit=30,
    )
    assert payload.institution_openalex_id.endswith("I123456789")
    assert payload.from_year == 2021
    assert payload.limit == 30
    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/institution-technology-capability-discovery"
    )
    assert "POST" in route.methods
    source = __import__("inspect").getsource(route.endpoint)
    assert "api.openalex.org/works" in source
    assert "institution_technology_capability_discovery" in source
    assert "research_capability_candidates" in source
    assert "not a verified current laboratory capability inventory" in source

def test_tto_discovery_contract_reconciles_tenant_directory_without_inventing_contacts():
    from technology_intelligence import TTODiscoveryRequest, router

    payload = TTODiscoveryRequest(query="quantum computing", country_code="GB", limit=20)
    assert payload.query == "quantum computing"
    assert payload.country_code == "GB"
    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/technology-transfer-office-discovery"
    )
    assert "POST" in route.methods
    source = __import__("inspect").getsource(route.endpoint)
    assert "api.openalex.org/institutions" in source
    assert "oriom7_technology_transfer_offices" in source
    assert "tenant_directory_match" in source
    assert "No TTO website, email address, phone number or licensing contact is inferred" in source
    assert "technology_transfer_office_discovery" in source

def test_institution_venture_portfolio_discovery_contract_and_spinout_caveats():
    from technology_intelligence import InstitutionVenturePortfolioRequest, router

    payload = InstitutionVenturePortfolioRequest(
        institution_name="Example University",
        country_code="GB",
        include_company_candidates=True,
        limit=20,
    )
    assert payload.institution_name == "Example University"
    assert payload.include_company_candidates is True
    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/institution-venture-portfolio-discovery"
    )
    assert "POST" in route.methods
    source = __import__("inspect").getsource(route.endpoint)
    assert "_companies_house_search" in source
    assert "_ukri_gtr_search" in source
    assert "institution_venture_portfolio_candidate_search" in source
    assert "do not establish that a company is a university spinout" in source

def test_institution_innovation_ecosystem_discovery_contract_and_evidence_boundaries():
    from technology_intelligence import InstitutionInnovationEcosystemRequest, router

    payload = InstitutionInnovationEcosystemRequest(
        institution_name="Example University",
        country_code="GB",
        include_research_funding=True,
        include_research_outcomes=True,
        include_eu_projects=True,
        include_company_candidates=False,
        limit=20,
    )
    assert payload.include_research_funding is True
    assert payload.include_company_candidates is False
    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/institution-innovation-ecosystem-discovery"
    )
    assert "POST" in route.methods
    source = __import__("inspect").getsource(route.endpoint)
    assert "_ukri_gtr_search" in source
    assert "_cordis_consortia" in source
    assert "oriom7_technology_transfer_offices" in source
    assert "university-affiliated venture capital funds" in source
    assert "do not prove" in source

def test_institutional_venture_entity_directory_contract_and_tenant_scope():
    from technology_intelligence import InstitutionalVentureEntityCreateRequest, router

    payload = InstitutionalVentureEntityCreateRequest(
        institution_name="Example University",
        entity_name="Example University Ventures",
        entity_type="university_venture_fund",
        country_code="GB",
        investment_stage=["pre-seed", "seed"],
        sector_focus=["deep tech", "AI"],
        source_url="https://example.edu/ventures",
        evidence_status="source_recorded",
    )
    assert payload.entity_type == "university_venture_fund"
    assert payload.evidence_status == "source_recorded"
    post = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/institutional-venture-entities"
        and "POST" in item.methods
    )
    get = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/institutional-venture-entities"
        and "GET" in item.methods
    )
    assert "POST" in post.methods and "GET" in get.methods
    post_source = __import__("inspect").getsource(post.endpoint)
    get_source = __import__("inspect").getsource(get.endpoint)
    assert "_member(request, org_id, subject, True)" in post_source
    assert "_member(request, org_id, subject, False)" in get_source
    assert "oriom7_institutional_venture_entities" in post_source
    assert "oriom7_institutional_venture_entities" in get_source
    assert "not independently authenticated" in get_source

def test_institutional_investment_mandate_contract_and_entity_tenant_gate():
    from technology_intelligence import InstitutionalInvestmentMandateCreateRequest, router

    payload = InstitutionalInvestmentMandateCreateRequest(
        mandate_name="Early-stage deep-tech mandate",
        investment_instruments=["equity", "convertible note"],
        investment_stages=["pre-seed", "seed"],
        sector_restrictions=["AI", "robotics"],
        geography_restrictions=["United Kingdom"],
        ticket_min=25000,
        ticket_max=500000,
        ticket_currency="GBP",
        application_status="rolling",
        source_url="https://example.edu/fund/mandate",
        evidence_status="source_recorded",
    )
    assert payload.ticket_max >= payload.ticket_min
    assert payload.application_status == "rolling"
    path = "/v1/technology-intelligence/organisations/{org_id}/institutional-venture-entities/{entity_id}/mandates"
    post = next(item for item in router.routes if getattr(item, "path", "") == path and "POST" in item.methods)
    get = next(item for item in router.routes if getattr(item, "path", "") == path and "GET" in item.methods)
    post_source = __import__("inspect").getsource(post.endpoint)
    get_source = __import__("inspect").getsource(get.endpoint)
    assert "ticket_max_must_be_greater_than_or_equal_to_ticket_min" in post_source
    assert "institutional_venture_entity_not_found" in post_source
    assert "institutional_venture_entity_not_found" in get_source
    assert "oriom7_institutional_investment_mandates" in post_source
    assert "oriom7_institutional_investment_mandates" in get_source

def test_institutional_funding_match_contract_and_transparent_unknowns():
    from technology_intelligence import InstitutionalFundingMatchRequest, router

    payload = InstitutionalFundingMatchRequest(
        founder_country_code="GB",
        founder_nationality_country_code="GB",
        incorporation_country_code="GB",
        company_stage="pre-seed",
        sector="deep tech",
        technology_keywords=["AI", "robotics"],
        funding_amount=150000,
        funding_currency="GBP",
        preferred_instruments=["equity"],
        programme_commitment="full-time",
        limit=25,
    )
    assert payload.company_stage == "pre-seed"
    assert payload.funding_currency == "GBP"
    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/technology-intelligence/organisations/{org_id}/institutional-funding-matches"
    )
    assert "POST" in route.methods
    source = __import__("inspect").getsource(route.endpoint)
    assert "hard_mismatches" in source
    assert "unknown_or_unverified_criteria" in source
    assert "No foreign-exchange conversion is performed" in source
    assert "does not contact" in source
    assert "_member(request, org_id, subject, False)" in source
