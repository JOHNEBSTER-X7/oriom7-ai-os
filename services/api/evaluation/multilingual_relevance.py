"""Evaluate ranked retrieval against a human-labelled JSONL relevance set.

Each JSONL row contains query_id, language, split, relevant (document_id -> grade),
and ranked (document IDs in retrieval order). Grades are integers from 0 to 3.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from math import log2
from pathlib import Path
from typing import Any


def _validate_row(row: dict[str, Any], line_number: int) -> None:
    required = {"query_id", "language", "split", "relevant", "ranked"}
    missing = required - row.keys()
    if missing:
        raise ValueError(f"line {line_number}: missing fields: {sorted(missing)}")
    if not all(isinstance(row[key], str) and row[key].strip() for key in ("query_id", "language", "split")):
        raise ValueError(f"line {line_number}: query_id, language and split must be non-empty strings")
    if row["split"] not in {"train", "validation", "test"}:
        raise ValueError(f"line {line_number}: split must be train, validation or test")
    if not isinstance(row["relevant"], dict) or not row["relevant"]:
        raise ValueError(f"line {line_number}: relevant must be a non-empty document-to-grade object")
    if any(not isinstance(doc, str) or not doc.strip() or isinstance(grade, bool)
           or not isinstance(grade, int) or grade < 0 or grade > 3
           for doc, grade in row["relevant"].items()):
        raise ValueError(f"line {line_number}: relevance grades must be integers from 0 to 3")
    if not isinstance(row["ranked"], list) or any(not isinstance(doc, str) or not doc.strip() for doc in row["ranked"]):
        raise ValueError(f"line {line_number}: ranked must be a list of non-empty document IDs")
    if len(row["ranked"]) != len(set(row["ranked"])):
        raise ValueError(f"line {line_number}: ranked document IDs must be unique")


def load_cases(path: str | Path, split: str = "test") -> list[dict[str, Any]]:
    cases = []
    seen = set()
    with Path(path).open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {line_number}: invalid JSON") from exc
            if not isinstance(row, dict):
                raise ValueError(f"line {line_number}: each JSONL record must be an object")
            _validate_row(row, line_number)
            if row["query_id"] in seen:
                raise ValueError(f"line {line_number}: duplicate query_id {row['query_id']}")
            seen.add(row["query_id"])
            if row["split"] == split:
                cases.append(row)
    return cases


def _metrics(row: dict[str, Any], k: int) -> dict[str, float]:
    relevant = row["relevant"]
    ranked = row["ranked"][:k]
    relevant_ids = {doc for doc, grade in relevant.items() if grade > 0}
    hits = [doc for doc in ranked if doc in relevant_ids]
    recall = len(hits) / len(relevant_ids) if relevant_ids else 0.0
    rr = next((1.0 / rank for rank, doc in enumerate(row["ranked"], start=1)
               if doc in relevant_ids), 0.0)
    dcg = sum((2 ** relevant.get(doc, 0) - 1) / log2(rank + 1)
              for rank, doc in enumerate(ranked, start=1))
    ideal_grades = sorted((grade for grade in relevant.values() if grade > 0), reverse=True)[:k]
    idcg = sum((2 ** grade - 1) / log2(rank + 1)
               for rank, grade in enumerate(ideal_grades, start=1))
    return {"recall_at_k": recall, "mrr": rr, "ndcg_at_k": dcg / idcg if idcg else 0.0}


def evaluate(cases: list[dict[str, Any]], k: int = 10) -> dict[str, Any]:
    if k < 1:
        raise ValueError("k must be at least 1")
    if not cases:
        raise ValueError("no cases found for the selected split")
    grouped: dict[str, list[dict[str, float]]] = defaultdict(list)
    for row in cases:
        grouped[row["language"]].append(_metrics(row, k))
    metric_names = ("recall_at_k", "mrr", "ndcg_at_k")
    per_language = {}
    for language, values in sorted(grouped.items()):
        per_language[language] = {
            name: round(sum(value[name] for value in values) / len(values), 6)
            for name in metric_names
        }
        per_language[language]["queries"] = len(values)
    macro = {
        name: round(sum(values[name] for values in per_language.values()) / len(per_language), 6)
        for name in metric_names
    }
    return {"queries": len(cases), "languages": len(per_language), "k": k,
            "macro_average": macro, "per_language": per_language}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", help="Human-labelled JSONL dataset")
    parser.add_argument("--split", choices=("train", "validation", "test"), default="test")
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--runs-file", help="JSONL export of ORIOM7 search results keyed by query_id")
    args = parser.parse_args()
    cases = load_cases(args.dataset, args.split)
    if args.runs_file:
        from evaluation.search_run_adapter import attach_search_runs, load_search_runs
        cases = attach_search_runs(cases, load_search_runs(args.runs_file))
    print(json.dumps(evaluate(cases, args.k), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
