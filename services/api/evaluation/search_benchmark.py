"""Run a repeatable query set against an ORIOM7 HTTP search endpoint."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import time
from pathlib import Path
from typing import Any

import httpx


def load_queries(path: str | Path) -> list[dict[str, Any]]:
    queries = []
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
                raise ValueError(f"line {line_number}: each query must be an object")
            query_id, query = row.get("query_id"), row.get("query")
            if not isinstance(query_id, str) or not query_id.strip() or not isinstance(query, str) or not query.strip():
                raise ValueError(f"line {line_number}: query_id and query must be non-empty strings")
            if query_id in seen:
                raise ValueError(f"line {line_number}: duplicate query_id {query_id}")
            seen.add(query_id)
            language = row.get("language")
            if language is not None and (not isinstance(language, str) or not language.strip()):
                raise ValueError(f"line {line_number}: language must be a non-empty string")
            sources = row.get("sources", ["oriom7_index"])
            if not isinstance(sources, list) or not sources or any(not isinstance(item, str) or item not in {"oriom7_index", "external"} for item in sources):
                raise ValueError(f"line {line_number}: sources must contain oriom7_index and/or external")
            queries.append({"query_id": query_id, "query": query, "language": language, "sources": sources})
    if not queries:
        raise ValueError("query dataset is empty")
    return queries


async def run_benchmark(
    client: httpx.AsyncClient,
    queries: list[dict[str, Any]],
    endpoint: str,
    limit: int = 10,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if limit < 1 or limit > 50:
        raise ValueError("limit must be between 1 and 50")
    records = []
    latencies = []
    for row in queries:
        payload = {"query": row["query"], "limit": limit, "sources": row["sources"]}
        if row.get("language"):
            payload["language"] = row["language"]
        started = time.perf_counter()
        try:
            response = await client.post(endpoint, json=payload)
            elapsed_ms = (time.perf_counter() - started) * 1000
            latencies.append(elapsed_ms)
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or not isinstance(data.get("results"), list):
                raise ValueError("search response must contain a results array")
            ranked = []
            for result in data["results"]:
                if not isinstance(result, dict) or not isinstance(result.get("id"), str) or not result["id"]:
                    raise ValueError("each search result must contain a non-empty id")
                ranked.append(result["id"])
            if len(ranked) != len(set(ranked)):
                raise ValueError("search response contains duplicate document IDs")
            records.append({
                "query_id": row["query_id"],
                "ranked": ranked,
                "status": data.get("status", "completed"),
                "failed_sources": data.get("failed_sources", []),
                "unavailable_sources": data.get("unavailable_sources", []),
                "latency_ms": round(elapsed_ms, 3),
            })
        except (httpx.HTTPError, ValueError) as exc:
            elapsed_ms = (time.perf_counter() - started) * 1000
            records.append({
                "query_id": row["query_id"],
                "ranked": [],
                "status": "request_failed",
                "error_type": type(exc).__name__,
                "latency_ms": round(elapsed_ms, 3),
            })
    ordered = sorted(latencies)
    p95_index = max(0, min(len(ordered) - 1, int(0.95 * len(ordered) + 0.999) - 1)) if ordered else 0
    summary = {
        "queries": len(queries),
        "successful_requests": sum(item["status"] != "request_failed" for item in records),
        "failed_requests": sum(item["status"] == "request_failed" for item in records),
        "partial_searches": sum(item["status"] == "partial" for item in records),
        "latency_ms": {
            "mean": round(statistics.mean(latencies), 3) if latencies else None,
            "median": round(statistics.median(latencies), 3) if latencies else None,
            "p95": round(ordered[p95_index], 3) if ordered else None,
        },
    }
    return records, summary


async def _main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queries", help="JSONL query dataset with query_id and query fields")
    parser.add_argument("--base-url", default=os.getenv("ORIOM7_API_BASE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--output", default="search-runs.jsonl")
    parser.add_argument("--summary", default="search-benchmark-summary.json")
    args = parser.parse_args()
    headers = {}
    token = os.getenv("ORIOM7_BENCHMARK_BEARER_TOKEN")
    dev_user = os.getenv("ORIOM7_BENCHMARK_DEV_USER")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if dev_user:
        headers["X-ORIOM7-DEV-USER"] = dev_user
    endpoint = args.base_url.rstrip("/") + "/v1/search"
    async with httpx.AsyncClient(headers=headers, timeout=args.timeout) as client:
        records, summary = await run_benchmark(client, load_queries(args.queries), endpoint, args.limit)
    Path(args.output).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
    Path(args.summary).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


def main() -> None:
    asyncio.run(_main())


if __name__ == "__main__":
    main()
