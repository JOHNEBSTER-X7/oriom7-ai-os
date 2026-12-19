import json

import pytest

from evaluation.search_run_adapter import attach_search_runs, load_search_runs


def test_load_search_runs_accepts_api_result_shape(tmp_path):
    path = tmp_path / "runs.jsonl"
    path.write_text(json.dumps({"query_id": "q1", "results": [{"id": "doc-a"}, {"id": "doc-b"}]}), encoding="utf-8")
    assert load_search_runs(path) == {"q1": ["doc-a", "doc-b"]}


def test_attach_search_runs_replaces_fixture_rankings_and_checks_query_coverage():
    cases = [{"query_id": "q1", "ranked": ["old"], "relevant": {"doc-a": 3}}]
    assert attach_search_runs(cases, {"q1": ["doc-a"]})[0]["ranked"] == ["doc-a"]
    with pytest.raises(ValueError, match="do not match"):
        attach_search_runs(cases, {})


def test_load_search_runs_rejects_duplicate_query_ids(tmp_path):
    path = tmp_path / "runs.jsonl"
    row = json.dumps({"query_id": "q1", "ranked": ["doc-a"]})
    path.write_text(row + "\n" + row, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate query_id"):
        load_search_runs(path)
