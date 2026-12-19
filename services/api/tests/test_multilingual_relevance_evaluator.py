import json

import pytest

from evaluation.multilingual_relevance import evaluate, load_cases


def case(query_id="q1", language="en", split="test", relevant=None, ranked=None):
    return {
        "query_id": query_id,
        "language": language,
        "split": split,
        "relevant": relevant if relevant is not None else {"doc-a": 3, "doc-b": 1},
        "ranked": ranked if ranked is not None else ["noise", "doc-a", "doc-b"],
    }


def test_evaluator_reports_per_language_and_macro_metrics():
    result = evaluate([
        case(language="en"),
        case(query_id="q2", language="es", ranked=["doc-a", "noise", "doc-b"]),
    ], k=3)
    assert result["queries"] == 2
    assert result["languages"] == 2
    assert result["per_language"]["en"]["mrr"] == 0.5
    assert result["per_language"]["es"]["mrr"] == 1.0
    assert result["macro_average"]["mrr"] == 0.75


def test_load_cases_selects_split_and_rejects_duplicate_query_ids(tmp_path):
    dataset = tmp_path / "labels.jsonl"
    dataset.write_text(
        json.dumps(case(split="train")) + "\n" + json.dumps(case(query_id="q2")) + "\n",
        encoding="utf-8",
    )
    assert len(load_cases(dataset, "test")) == 1
    dataset.write_text(json.dumps(case()) + "\n" + json.dumps(case()) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate query_id"):
        load_cases(dataset)


@pytest.mark.parametrize("bad_grade", [-1, 4, True, "3"])
def test_load_cases_rejects_invalid_relevance_grades(tmp_path, bad_grade):
    dataset = tmp_path / "bad.jsonl"
    dataset.write_text(json.dumps(case(relevant={"doc-a": bad_grade})), encoding="utf-8")
    with pytest.raises(ValueError, match="relevance grades"):
        load_cases(dataset)


def test_evaluator_requires_non_empty_cases_and_positive_k():
    with pytest.raises(ValueError, match="no cases"):
        evaluate([])
    with pytest.raises(ValueError, match="at least 1"):
        evaluate([case()], k=0)
