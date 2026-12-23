import pytest
from pydantic import ValidationError

from patent_intelligence import PatentSearchRequest, _result_count


def test_patent_search_bounds_and_required_query():
    with pytest.raises(ValidationError):
        PatentSearchRequest(query="x")
    with pytest.raises(ValidationError):
        PatentSearchRequest(query="battery", limit=101)


def test_patent_search_accepts_bounded_query():
    payload = PatentSearchRequest(query='applicationMetaData.applicationTypeLabelName:Utility', limit=20)
    assert payload.offset == 0
    assert payload.limit == 20


def test_result_count_handles_known_response_shapes():
    assert _result_count({"results": [{"id": 1}, {"id": 2}]}) == 2
    assert _result_count([{"id": 1}]) == 1
    assert _result_count({"meta": {}}) == 0



def test_application_number_rejects_path_and_query_injection():
    from fastapi import HTTPException
    from patent_intelligence import _application_number

    assert _application_number("14104993") == "14104993"
    assert _application_number("PCTUS0719317") == "PCTUS0719317"
    with pytest.raises(HTTPException):
        _application_number("../secrets")
    with pytest.raises(HTTPException):
        _application_number("123?foo=bar")


def test_extract_assignment_bag_only_returns_objects():
    from patent_intelligence import _extract_bag

    data = {"patentFileWrapperDataBag": [
        {"assignmentBag": [{"conveyanceText": "ASSIGNMENT"}, "invalid"]},
        {"assignmentBag": {"conveyanceText": "MERGER"}},
        {"assignmentBag": None},
    ]}
    assert _extract_bag(data, "assignmentBag") == [
        {"conveyanceText": "ASSIGNMENT"},
        {"conveyanceText": "MERGER"},
    ]



def test_family_relationship_extraction_deduplicates_records():
    from patent_intelligence import _walk_named_values, _unique_records

    data = {
        "parentContinuityData": [{"parentApplicationNumber": "11111111"}],
        "childContinuityData": [{"childApplicationNumber": "22222222"}],
    }
    parents = _unique_records(_walk_named_values(data, ("parentcontinuity",)))
    children = _unique_records(_walk_named_values(data, ("childcontinuity",)))
    assert parents == [{"parentApplicationNumber": "11111111"}]
    assert children == [{"childApplicationNumber": "22222222"}]


def test_technology_profile_extracts_cpc_and_ipc_records():
    from patent_intelligence import _classification_profile

    data = {
        "cpcClassificationBag": [{"classificationSymbol": "G06N"}],
        "ipcClassificationBag": [{"classificationSymbol": "G06F"}],
    }
    profile = _classification_profile(data)
    assert profile["cpc"] == [{"classificationSymbol": "G06N"}]
    assert profile["ipc"] == [{"classificationSymbol": "G06F"}]


def test_patent_relationship_request_accepts_evidence_qualified_edge():
    from patent_intelligence import PatentRelationshipCreateRequest

    edge = PatentRelationshipCreateRequest(
        subject_type="patent",
        subject_identifier="US-2024-1234567-A1",
        relationship_type="assigned_to",
        object_type="company",
        object_identifier="company:example-001",
        source_provider="uspto_odp",
        evidence_status="source_recorded",
        source_url="https://example.org/register-record",
    )
    assert edge.evidence_status == "source_recorded"
    assert edge.relationship_type == "assigned_to"


def test_patent_relationship_request_rejects_unknown_relationship():
    from patent_intelligence import PatentRelationshipCreateRequest

    with pytest.raises(ValidationError):
        PatentRelationshipCreateRequest(
            subject_type="patent",
            subject_identifier="US-2024-1234567-A1",
            relationship_type="owns_definitely",
            object_type="company",
            object_identifier="company:example-001",
        )


def test_patent_relationship_request_rejects_invalid_provider():
    from patent_intelligence import PatentRelationshipCreateRequest

    with pytest.raises(ValidationError):
        PatentRelationshipCreateRequest(
            subject_type="patent",
            subject_identifier="US-2024-1234567-A1",
            relationship_type="cites",
            object_type="patent",
            object_identifier="US-2020-7654321-A1",
            source_provider="made_up_registry",
        )
