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
    assert _application_number("PCT/US07/19317") == "PCT/US07/19317"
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
