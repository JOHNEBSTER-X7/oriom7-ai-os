"""Deterministic multilingual retrieval benchmark smoke tests.

These fixtures validate ranking metrics and cross-language retrieval plumbing.
They are not a substitute for a human-labelled production relevance corpus.
"""
from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import datetime, timezone
from math import log2

from retrieval import RetrievalService, SearchResult


LANGUAGE_CASES = (
    ("en", "grid battery storage", "en-relevant"),
    ("es", "almacenamiento de baterías", "es-relevant"),
    ("fr", "stockage par batterie", "fr-relevant"),
    ("ar", "تخزين البطاريات", "ar-relevant"),
    ("hi", "बैटरी ऊर्जा भंडारण", "hi-relevant"),
    ("sw", "uhifadhi wa betri", "sw-relevant"),
    ("zh", "电池储能", "zh-relevant"),
)


def recall_at_k(ranked_ids: list[str], relevant_ids: set[str], k: int) -> float:
    if not relevant_ids:
        return 0.0
    return len(set(ranked_ids[:k]) & relevant_ids) / len(relevant_ids)


def reciprocal_rank(ranked_ids: list[str], relevant_ids: set[str]) -> float:
    for rank, result_id in enumerate(ranked_ids, start=1):
        if result_id in relevant_ids:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(ranked_ids: list[str], relevant_ids: set[str], k: int) -> float:
    gains = [1.0 if result_id in relevant_ids else 0.0 for result_id in ranked_ids[:k]]
    dcg = sum(gain / log2(rank + 1) for rank, gain in enumerate(gains, start=1))
    ideal_count = min(len(relevant_ids), k)
    ideal = sum(1.0 / log2(rank + 1) for rank in range(1, ideal_count + 1))
    return dcg / ideal if ideal else 0.0


def make_result(result_id: str, language: str, score: float) -> SearchResult:
    return SearchResult(
        source_id=result_id, title=f"Benchmark document {result_id}",
        canonical_url=f"https://benchmark.oriom7.invalid/{result_id}",
        snippet="Synthetic labelled retrieval benchmark fixture.",
        provider="benchmark", source_type="oriom7_index",
        fetched_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
        published_at=None, language=language, score=score,
    )


class BenchmarkIndex:
    def __init__(self, results: list[SearchResult]):
        self.results = results

    async def search(self, query: str, limit: int, language: str | None = None):
        return self.results[:limit]


def test_ranking_metrics_have_expected_values():
    ranked = ["irrelevant", "relevant-a", "relevant-b"]
    relevant = {"relevant-a", "relevant-b"}
    assert recall_at_k(ranked, relevant, 2) == 0.5
    assert reciprocal_rank(ranked, relevant) == 0.5
    assert 0.0 < ndcg_at_k(ranked, relevant, 3) < 1.0


def test_multilingual_fixture_queries_retrieve_relevant_documents():
    """Smoke-test seven language-tagged cases without network/model dependencies."""
    per_language = []
    for language, query, relevant_id in LANGUAGE_CASES:
        results = [
            make_result(f"{language}-distractor", language, 2.0),
            make_result(relevant_id, language, 1.0),
            make_result(f"{language}-cross-language", "en" if language != "en" else "fr", 0.8),
        ]
        service = RetrievalService(BenchmarkIndex(results))
        ranked = asyncio.run(service.search(query, 3, language=language))
        ranked_ids = [result.source_id for result in ranked]
        relevant = {relevant_id}
        per_language.append({
            "language": language,
            "recall_at_3": recall_at_k(ranked_ids, relevant, 3),
            "mrr": reciprocal_rank(ranked_ids, relevant),
            "ndcg_at_3": ndcg_at_k(ranked_ids, relevant, 3),
        })
        assert relevant_id in ranked_ids
        assert any(result.language != language for result in ranked)

    assert len(per_language) == 7
    assert sum(row["recall_at_3"] for row in per_language) / 7 == 1.0
    assert all(row["mrr"] > 0 for row in per_language)


def test_language_preference_is_not_a_cross_language_exclusion_rule():
    results = [
        make_result("english-hit", "en", 3.0),
        make_result("arabic-hit", "ar", 1.0),
    ]
    service = RetrievalService(BenchmarkIndex(results))
    ranked = asyncio.run(service.search("تخزين البطاريات", 2, language="ar"))
    assert {result.source_id for result in ranked} == {"english-hit", "arabic-hit"}
