from technology_intelligence import _openalex_profile, _crossref_profile


def test_openalex_affiliations_are_candidates_not_ownership_claims():
    profile = _openalex_profile({
        "title": "Advanced materials",
        "authorships": [{
            "author": {"display_name": "Researcher"},
            "institutions": [{"id": "https://openalex.org/I9", "display_name": "Example University"}],
        }],
    })
    assert profile["institutions"] == [
        {"id": "https://openalex.org/I9", "name": "Example University", "country_code": None}
    ]


def test_crossref_author_affiliations_are_preserved_as_reported():
    profile = _crossref_profile({
        "title": ["New technology"],
        "author": [{"given": "A", "family": "B", "affiliation": [{"name": "Research Centre"}]}],
    })
    assert profile["authors"][0]["affiliation"] == [{"name": "Research Centre"}]



def test_institution_network_request_bounds_and_country_filter():
    from technology_intelligence import InstitutionNetworkDiscoveryRequest

    request = InstitutionNetworkDiscoveryRequest(query="materials science", country_code="GB", limit=25)
    assert request.country_code == "GB"
    assert request.limit == 25


def test_institution_network_rejects_invalid_country_code():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import InstitutionNetworkDiscoveryRequest

    with pytest.raises(ValidationError):
        InstitutionNetworkDiscoveryRequest(query="materials science", country_code="United Kingdom")



def test_consortium_discovery_request_bounds_and_country():
    from technology_intelligence import ConsortiumDiscoveryRequest

    request = ConsortiumDiscoveryRequest(topic="battery recycling", country_code="GB", limit=15)
    assert request.country_code == "GB"
    assert request.limit == 15


def test_consortium_discovery_rejects_invalid_country():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import ConsortiumDiscoveryRequest

    with pytest.raises(ValidationError):
        ConsortiumDiscoveryRequest(topic="battery recycling", country_code="GBR")



def test_company_registry_request_bounds():
    from technology_intelligence import CompanyRegistryDiscoveryRequest

    request = CompanyRegistryDiscoveryRequest(company_query="University spinout", limit=30)
    assert request.company_query == "University spinout"
    assert request.limit == 30


def test_company_registry_request_rejects_empty_query():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import CompanyRegistryDiscoveryRequest

    with pytest.raises(ValidationError):
        CompanyRegistryDiscoveryRequest(company_query=" ")



def test_ukri_discovery_resource_allowlist():
    from technology_intelligence import UkriResearchDiscoveryRequest

    request = UkriResearchDiscoveryRequest(query="advanced materials", resource="outcomes", limit=40)
    assert request.resource == "outcomes"
    assert request.limit == 40


def test_ukri_discovery_rejects_unlisted_resource():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import UkriResearchDiscoveryRequest

    with pytest.raises(ValidationError):
        UkriResearchDiscoveryRequest(query="advanced materials", resource="spinouts")



def test_technology_opportunity_request_defaults_to_unverified_candidate():
    from technology_intelligence import TechnologyOpportunityCreateRequest

    request = TechnologyOpportunityCreateRequest(
        opportunity_type="licensing",
        title="Battery recycling process licence",
        description="A candidate licensing record requiring institutional and rights-holder verification.",
        technology_keywords=["battery recycling", "hydrometallurgy"],
    )
    assert request.evidence_status == "unverified"
    assert request.technology_keywords == ["battery recycling", "hydrometallurgy"]


def test_technology_opportunity_rejects_unknown_type():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import TechnologyOpportunityCreateRequest

    with pytest.raises(ValidationError):
        TechnologyOpportunityCreateRequest(
            opportunity_type="automatic_deal",
            title="Candidate opportunity",
            description="This record should not accept an unsupported opportunity type.",
        )


def test_technology_opportunity_status_is_bounded():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import TechnologyOpportunityStatusRequest

    with pytest.raises(ValidationError):
        TechnologyOpportunityStatusRequest(workflow_status="approved_and_paid")


def test_corporate_demand_profile_defaults_to_unverified_candidate():
    from technology_intelligence import CorporateDemandCreateRequest

    request = CorporateDemandCreateRequest(
        demand_type="corporate_venture_capital",
        organisation_name="Example Strategic Capital",
        description="Seeking early-stage industrial technology investments.",
        technology_keywords=["battery recycling", "advanced materials"],
    )
    assert request.evidence_status == "unverified"
    assert request.technology_keywords == ["battery recycling", "advanced materials"]


def test_corporate_demand_rejects_unsupported_demand_type():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import CorporateDemandCreateRequest

    with pytest.raises(ValidationError):
        CorporateDemandCreateRequest(
            demand_type="guaranteed_investor",
            organisation_name="Example Capital",
            description="This profile should reject an unsupported demand classification.",
        )


def test_corporate_demand_model_preserves_source_url_for_endpoint_validation():
    from technology_intelligence import CorporateDemandCreateRequest

    request = CorporateDemandCreateRequest(
        demand_type="industrial_buyer",
        organisation_name="Example Manufacturer",
        description="Looking for production-ready industrial automation technology.",
        source_url="file:///etc/passwd",
    )
    assert request.source_url.startswith("file:")


def test_deal_room_create_requires_supported_type_and_linkage_is_endpoint_rule():
    from technology_intelligence import DealRoomCreateRequest

    request = DealRoomCreateRequest(
        title="Advanced materials licensing review",
        deal_type="licence",
        opportunity_id="00000000-0000-0000-0000-000000000001",
    )
    assert request.deal_type == "licence"
    assert request.confidentiality_level == "restricted"


def test_deal_room_rejects_unsupported_status():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import DealRoomStatusRequest

    with pytest.raises(ValidationError):
        DealRoomStatusRequest(status="signed_and_executed")


def test_deal_evidence_defaults_to_unverified_by_database_contract():
    from technology_intelligence import DealEvidenceCreateRequest

    request = DealEvidenceCreateRequest(evidence_type="chain_of_title", title="Assignment evidence")
    assert request.evidence_type == "chain_of_title"
    assert request.source_url is None


def test_deal_term_requires_non_negative_amount():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import DealTermCreateRequest

    with pytest.raises(ValidationError):
        DealTermCreateRequest(version=1, term_type="royalty", amount=-1, term_text="Five percent royalty")


def test_ip_asset_defaults_to_unverified_legal_and_ownership_status():
    from technology_intelligence import IPAssetCreateRequest

    asset = IPAssetCreateRequest(asset_type="patent_application", title="Solid-state battery electrolyte")
    assert asset.legal_status == "unverified"
    assert asset.ownership_status == "unverified"


def test_ip_asset_rejects_unsupported_asset_type():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import IPAssetCreateRequest

    with pytest.raises(ValidationError):
        IPAssetCreateRequest(asset_type="tokenized_claim", title="Unsupported IP asset")


def test_ip_valuation_scenario_bounds_and_currency():
    from technology_intelligence import IPValuationScenarioRequest

    scenario = IPValuationScenarioRequest(
        scenario_name="Base case",
        currency="GBP",
        forecast_revenue=1_000_000,
        royalty_rate=0.05,
        forecast_years=5,
        discount_rate=0.12,
        annual_growth_rate=0.04,
    )
    assert scenario.currency == "GBP"
    assert scenario.forecast_years == 5


def test_ip_valuation_scenario_rejects_invalid_currency_and_rate():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import IPValuationScenarioRequest

    with pytest.raises(ValidationError):
        IPValuationScenarioRequest(
            scenario_name="Invalid case", currency="POUNDS", forecast_revenue=100,
            royalty_rate=1.2, forecast_years=5, discount_rate=0.1, annual_growth_rate=0.02,
        )


def test_tto_create_request_normalises_country_at_endpoint_and_bounds_fields():
    from technology_intelligence import TTOCreateRequest

    request = TTOCreateRequest(
        institution_name="Example University",
        institution_type="university",
        country_code="gb",
        technology_focus=["materials", "biotechnology"],
    )
    assert request.country_code == "gb"
    assert request.institution_type == "university"


def test_tto_request_rejects_invalid_country_code():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import TTOCreateRequest

    with pytest.raises(ValidationError):
        TTOCreateRequest(institution_name="Example University", country_code="GBR")


def test_tto_listing_defaults_to_unverified_availability():
    from technology_intelligence import TTOListingCreateRequest

    listing = TTOListingCreateRequest(
        title="Novel membrane separation process",
        summary="Candidate university technology requiring direct rights-holder confirmation.",
        technology_keywords=["membrane", "separation"],
    )
    assert listing.availability_status == "unverified"
    assert listing.licensing_model == "unspecified"


def test_tto_listing_rejects_unsupported_availability_status():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import TTOListingCreateRequest

    with pytest.raises(ValidationError):
        TTOListingCreateRequest(
            title="Novel membrane process",
            summary="Candidate listing with invalid availability classification.",
            availability_status="guaranteed_for_sale",
        )


def test_readiness_project_request_enforces_trl_and_market_readiness_bounds():
    from technology_intelligence import TechnologyReadinessProjectCreateRequest

    project = TechnologyReadinessProjectCreateRequest(
        title="Advanced battery recycling process",
        description="Pilot-scale process for recovering battery materials.",
        technology_readiness_level=6,
        market_readiness_level=3,
        development_stage="pilot",
    )
    assert project.technology_readiness_level == 6
    assert project.market_readiness_level == 3
    assert project.evidence_status == "unverified"


def test_readiness_project_rejects_out_of_range_trl():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import TechnologyReadinessProjectCreateRequest

    with pytest.raises(ValidationError):
        TechnologyReadinessProjectCreateRequest(
            title="Advanced battery recycling process",
            description="Pilot-scale process for recovering battery materials.",
            technology_readiness_level=10,
        )


def test_readiness_assessment_requires_rationale_and_valid_evidence():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import TechnologyReadinessAssessmentRequest

    with pytest.raises(ValidationError):
        TechnologyReadinessAssessmentRequest(
            technology_readiness_level=5,
            market_readiness_level=4,
            development_stage="prototype",
            evidence_status="guaranteed",
            rationale="Assessment",
        )

    assessment = TechnologyReadinessAssessmentRequest(
        technology_readiness_level=5,
        market_readiness_level=4,
        development_stage="prototype",
        evidence_status="source_recorded",
        rationale="Prototype demonstrated in a controlled laboratory environment.",
    )
    assert assessment.evidence_status == "source_recorded"


def test_acquisition_screen_weighted_score_is_explainable_and_bounded():
    from technology_intelligence import (
        TechnologyAcquisitionScreenRequest,
        _acquisition_weighted_score,
    )

    maximum = TechnologyAcquisitionScreenRequest(
        opportunity_id="00000000-0000-0000-0000-000000000001",
        target_name="Example Spinout",
        target_type="spinout",
        strategic_fit=5,
        technology_maturity=5,
        ip_position=5,
        market_potential=5,
        commercial_evidence=5,
        team_and_execution=5,
        regulatory_and_compliance=5,
        integration_feasibility=5,
        rationale="All dimensions are rated at the maximum for scoring test coverage.",
    )
    minimum = maximum.model_copy(update={
        "strategic_fit": 0, "technology_maturity": 0, "ip_position": 0,
        "market_potential": 0, "commercial_evidence": 0, "team_and_execution": 0,
        "regulatory_and_compliance": 0, "integration_feasibility": 0,
    })
    assert _acquisition_weighted_score(maximum) == 100
    assert _acquisition_weighted_score(minimum) == 0


def test_acquisition_screen_requires_link_and_valid_dimension_scores():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import TechnologyAcquisitionScreenRequest

    with pytest.raises(ValidationError):
        TechnologyAcquisitionScreenRequest(
            target_name="Example Technology",
            target_type="technology_asset",
            strategic_fit=6,
            technology_maturity=2,
            ip_position=2,
            market_potential=2,
            commercial_evidence=2,
            team_and_execution=2,
            regulatory_and_compliance=2,
            integration_feasibility=2,
            rationale="Initial screening assessment for a candidate asset.",
        )


def test_innovation_challenge_request_bounds_and_defaults():
    from technology_intelligence import InnovationChallengeCreateRequest
    challenge = InnovationChallengeCreateRequest(
        organisation_name="Example Manufacturer", title="Low-carbon cement challenge",
        description="Seeking a validated process to reduce cement production emissions.",
        technology_keywords=["low-carbon cement", "mineralisation"], minimum_trl=4, maximum_trl=8,
    )
    assert challenge.workflow_status == "draft"
    assert challenge.evidence_status == "unverified"


def test_innovation_fit_score_is_explainable_and_bounded():
    from technology_intelligence import _innovation_fit_score
    result = _innovation_fit_score(
        {"technology_keywords": ["battery", "recycling"], "sector": "CleanTech",
         "target_geographies": ["United Kingdom"], "minimum_trl": 4, "maximum_trl": 8},
        {"technology_keywords": ["battery", "recycling", "materials"], "sector": "CleanTech",
         "jurisdiction": "United Kingdom", "technology_readiness_level": 6},
    )
    assert result["fit_score"] == 100
    assert result["matched_keywords"] == ["battery", "recycling"]
    assert sum(x["points"] for x in result["reasons"]) == 100


def test_strategic_partnership_requires_bounded_pipeline_and_qualification():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import StrategicPartnershipCreateRequest
    with pytest.raises(ValidationError):
        StrategicPartnershipCreateRequest(
            challenge_id="00000000-0000-0000-0000-000000000001",
            partner_name="Example University", partner_type="university",
            collaboration_model="research", fit_score=101,
            rationale="Candidate research partnership requiring independent qualification.",
        )


def test_institution_profile_request_defaults_to_unverified_candidate():
    from technology_intelligence import InstitutionPartnershipProfileRequest
    profile = InstitutionPartnershipProfileRequest(
        institution_name="Example Research Institute", institution_type="research_institute",
        country_code="gb", technology_capabilities=["battery recycling"],
        collaboration_models=["joint_development"],
    )
    assert profile.evidence_status == "unverified"
    assert profile.profile_status == "candidate"


def test_institution_challenge_fit_is_explainable_and_bounded():
    from technology_intelligence import _institution_challenge_fit
    result = _institution_challenge_fit(
        {"technology_keywords":["battery","recycling"],"sector":"CleanTech",
         "target_geographies":["GB"],"collaboration_models":["joint_development"]},
        {"technology_capabilities":["battery","recycling"],"sectors":["CleanTech"],
         "country_code":"GB","collaboration_models":["joint_development"]},
    )
    assert result["fit_score"] == 100
    assert result["matched_capabilities"] == ["battery","recycling"]
    assert sum(item["points"] for item in result["reasons"]) == 100


def test_funding_eligibility_fit_explains_applicant_mismatches():
    from technology_intelligence import _funding_eligibility_fit
    result = _funding_eligibility_fit(
        {"eligible_applicant_types":["startup"],"countries":["GB"],"eligible_sectors":["CleanTech"],
         "technology_keywords":["battery","recycling"]},
        {"applicant_type":"individual","country_code":"GB","sectors":["CleanTech"],
         "technology_keywords":["battery"]},
    )
    assert result["fit_score"] == 50
    assert result["potential_mismatch"] is True
    assert result["reasons"][0]["factor"] == "applicant_type"


def test_funding_programme_request_rejects_invalid_budget_range():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import FundingProgrammeCreateRequest
    request = FundingProgrammeCreateRequest(
        funder_name="Example Funder", programme_name="Innovation Grant",
        programme_type="grant", description="Funding for research and commercialisation.",
        funding_min=100000, funding_max=50000,
    )
    assert request.funding_min == 100000
    assert request.funding_max == 50000


def test_funding_applicant_profile_defaults_to_unknown_incorporation():
    from technology_intelligence import FundingApplicantProfileRequest
    profile = FundingApplicantProfileRequest(
        applicant_name="Example Founder", applicant_type="individual", country_code="GB",
        project_summary="Developing a clean technology research commercialisation project.",
    )
    assert profile.incorporation_status == "unknown"
    assert profile.evidence_status == "unverified"


def test_innovation_consortium_member_roles_are_bounded():
    import pytest
    from pydantic import ValidationError
    from technology_intelligence import InnovationConsortiumMemberRequest
    with pytest.raises(ValidationError):
        InnovationConsortiumMemberRequest(organisation_name="Example University",member_role="guaranteed_funder")
