from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from retrieval import RetrievalService, SearchRequest, SearchResult, router


def item(source_id, url, score=1.0, provider="oriom7_index"):
    return SearchResult(
        source_id=source_id,
        title="Grid battery research",
        canonical_url=url,
        snippet="A retrieved passage about grid batteries.",
        provider=provider,
        source_type="oriom7_index",
        fetched_at=datetime(2026, 11, 3, tzinfo=timezone.utc),
        published_at=None,
        language="en",
        score=score,
    )


class FakeIndex:
    def __init__(self, results):
        self.results = results
        self.calls = []

    async def search(self, query, limit, language=None):
        self.calls.append((query, limit, language))
        return sorted(self.results, key=lambda result: result.score, reverse=True)[:limit]


class FakeExternal:
    name = "external-test"

    async def search(self, query, limit, language=None):
        return [item("ext-1", "https://example.org/external", 2.0, self.name)]


def test_retrieval_deduplicates_canonical_urls_and_keeps_best_score():
    index = FakeIndex([
        item("doc-1", "https://example.org/article", 0.4),
        item("doc-2", "https://example.org/article", 0.9),
        item("doc-3", "https://example.org/other", 0.7),
    ])
    results = __import__("asyncio").run(RetrievalService(index).search("battery", 10))
    assert len(results) == 2
    assert results[0].source_id == "doc-2"


def test_retrieval_can_include_external_adapter_results():
    index = FakeIndex([item("doc-1", "https://example.org/owned")])
    service = RetrievalService(index, [FakeExternal()])
    results = __import__("asyncio").run(
        service.search("battery", 10, include_owned=True, include_external=True)
    )
    assert {result.provider for result in results} == {"oriom7_index", "external-test"}


def test_search_request_rejects_unknown_source():
    try:
        SearchRequest(query="battery", sources=["untrusted"])
        assert False, "invalid source should be rejected"
    except ValueError:
        pass


def test_search_endpoint_requires_authenticated_identity():
    app = FastAPI()
    app.include_router(router)
    app.state.retrieval_service = RetrievalService(FakeIndex([item("doc-1", "https://example.org/a")]))

    @app.middleware("http")
    async def test_identity(request, call_next):
        request.state.user_id = None
        return await call_next(request)

    response = TestClient(app).post("/v1/search", json={"query": "battery"})
    assert response.status_code == 401


def test_search_endpoint_returns_normalised_provenance():
    app = FastAPI()
    app.include_router(router)
    app.state.retrieval_service = RetrievalService(FakeIndex([item("doc-1", "https://example.org/a")]))

    @app.middleware("http")
    async def test_identity(request, call_next):
        request.state.user_id = "alice"
        return await call_next(request)

    response = TestClient(app).post("/v1/search", json={"query": "battery"})
    assert response.status_code == 200
    data = response.json()
    assert data["results"][0]["id"] == "doc-1"
    assert data["results"][0]["url"] == "https://example.org/a"
    assert data["results"][0]["source_type"] == "oriom7_index"
    assert data["language_profile"]["detected_script"] == "Latin"
    assert data["language_profile"]["language_identified"] is False


class FailingExternal:
    name = "external-failing"

    async def search(self, query, limit, language=None):
        raise RuntimeError("provider unavailable")


class SlowExternal:
    name = "external-slow"

    async def search(self, query, limit, language=None):
        await __import__("asyncio").sleep(0.05)
        return []


def test_retrieval_keeps_healthy_results_when_one_provider_fails():
    index = FakeIndex([item("doc-1", "https://example.org/healthy")])
    service = RetrievalService(index, [FailingExternal()], provider_timeout_seconds=0.2)
    async def run_search():
        results = await service.search("battery", 10, include_owned=True, include_external=True)
        return results, service.last_failures

    results, failures = __import__("asyncio").run(run_search())
    assert [result.source_id for result in results] == ["doc-1"]
    assert failures == ["external-failing"]


def test_retrieval_times_out_slow_provider_without_losing_other_results():
    index = FakeIndex([item("doc-1", "https://example.org/healthy")])
    service = RetrievalService(index, [SlowExternal()], provider_timeout_seconds=0.001)
    async def run_search():
        results = await service.search("battery", 10, include_owned=True, include_external=True)
        return results, service.last_failures

    results, failures = __import__("asyncio").run(run_search())
    assert [result.source_id for result in results] == ["doc-1"]
    assert failures == ["external-slow"]


class FakeSearchLanguageDetector:
    def detect(self, text):
        return ("sw", 0.91)


def test_search_endpoint_reports_optional_language_prediction():
    app = FastAPI()
    app.include_router(router)
    app.state.retrieval_service = RetrievalService(FakeIndex([]))
    app.state.language_detector = FakeSearchLanguageDetector()

    @app.middleware("http")
    async def test_identity(request, call_next):
        request.state.user_id = "alice"
        return await call_next(request)

    response = TestClient(app).post("/v1/search", json={"query": "Habari za asubuhi"})
    assert response.status_code == 200
    profile = response.json()["language_profile"]
    assert profile["detected_language"] == "sw"
    assert profile["language_confidence"] == 0.91


def test_language_preference_boosts_matching_language_without_excluding_other_languages():
    english = item("en", "https://example.org/en")
    english = __import__("dataclasses").replace(english, language="en")
    swahili = item("sw", "https://example.org/sw")
    swahili = __import__("dataclasses").replace(swahili, language="sw")
    service = RetrievalService(FakeIndex([english, swahili]))
    results = __import__("asyncio").run(service.search("habari", 10, language="sw"))
    assert {result.source_id for result in results} == {"en", "sw"}
    assert results[0].source_id == "sw"


def test_language_preference_does_not_filter_different_languages_when_scores_differ():
    english = item("en", "https://example.org/en", score=3.0)
    english = __import__("dataclasses").replace(english, language="en")
    swahili = item("sw", "https://example.org/sw", score=1.0)
    swahili = __import__("dataclasses").replace(swahili, language="sw")
    service = RetrievalService(FakeIndex([english, swahili]))
    results = __import__("asyncio").run(service.search("habari", 10, language="sw"))
    assert {result.source_id for result in results} == {"en", "sw"}
