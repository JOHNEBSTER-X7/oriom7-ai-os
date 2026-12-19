import asyncio
import json

import httpx
import pytest

from evaluation.search_benchmark import load_queries, run_benchmark


def test_load_queries_validates_and_reads_jsonl(tmp_path):
    path = tmp_path / "queries.jsonl"
    path.write_text(json.dumps({"query_id": "q1", "query": "battery storage", "language": "en"}) + "\n", encoding="utf-8")
    assert load_queries(path)[0]["query_id"] == "q1"


def test_load_queries_rejects_duplicate_ids(tmp_path):
    path = tmp_path / "queries.jsonl"
    row = json.dumps({"query_id": "q1", "query": "battery"})
    path.write_text(row + "\n" + row, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate query_id"):
        load_queries(path)


def test_run_benchmark_captures_rankings_latency_and_partial_status():
    def handler(request):
        return httpx.Response(200, json={
            "status": "partial",
            "failed_sources": ["external-demo"],
            "unavailable_sources": [],
            "results": [{"id": "doc-a"}, {"id": "doc-b"}],
        })
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await run_benchmark(
                client,
                [{"query_id": "q1", "query": "battery", "language": "en", "sources": ["oriom7_index"]}],
                "https://oriom7.test/v1/search",
            )
    records, summary = asyncio.run(run())
    assert records[0]["ranked"] == ["doc-a", "doc-b"]
    assert records[0]["status"] == "partial"
    assert summary["successful_requests"] == 1
    assert summary["partial_searches"] == 1
    assert records[0]["latency_ms"] >= 0


def test_run_benchmark_records_http_failures_without_stopping_batch():
    def handler(request):
        return httpx.Response(503, json={"detail": "unavailable"})
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await run_benchmark(
                client,
                [{"query_id": "q1", "query": "battery", "sources": ["oriom7_index"]}],
                "https://oriom7.test/v1/search",
            )
    records, summary = asyncio.run(run())
    assert records[0]["status"] == "request_failed"
    assert records[0]["ranked"] == []
    assert summary["failed_requests"] == 1
