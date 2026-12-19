"""Join exported ORIOM7 search runs to human-labelled relevance cases.

Run JSONL records use {"query_id":"q-001","ranked":["document-id", ...]}.
An alternative "results" array is accepted and reads each result's "id".
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_search_runs(path: str | Path) -> dict[str, list[str]]:
    runs: dict[str, list[str]] = {}
    with Path(path).open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {line_number}: invalid JSON") from exc
            if not isinstance(row, dict) or not isinstance(row.get("query_id"), str) or not row["query_id"].strip():
                raise ValueError(f"line {line_number}: query_id must be a non-empty string")
            if row["query_id"] in runs:
                raise ValueError(f"line {line_number}: duplicate query_id {row['query_id']}")
            if "ranked" in row:
                ranked = row["ranked"]
            elif isinstance(row.get("results"), list):
                ranked = [item.get("id") for item in row["results"] if isinstance(item, dict)]
            else:
                raise ValueError(f"line {line_number}: expected ranked or results")
            if not isinstance(ranked, list) or any(not isinstance(doc, str) or not doc.strip() for doc in ranked):
                raise ValueError(f"line {line_number}: ranked IDs must be non-empty strings")
            if len(ranked) != len(set(ranked)):
                raise ValueError(f"line {line_number}: ranked IDs must be unique")
            runs[row["query_id"]] = ranked
    return runs


def attach_search_runs(cases: list[dict[str, Any]], runs: dict[str, list[str]]) -> list[dict[str, Any]]:
    case_ids = {row["query_id"] for row in cases}
    missing = sorted(case_ids - runs.keys())
    unknown = sorted(runs.keys() - case_ids)
    if missing or unknown:
        raise ValueError(f"search-run query IDs do not match selected labelled cases; missing={missing}, unknown={unknown}")
    return [{**row, "ranked": runs[row["query_id"]]} for row in cases]
