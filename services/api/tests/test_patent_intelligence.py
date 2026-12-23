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
