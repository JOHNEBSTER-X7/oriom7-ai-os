from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from retrieval import RetrievalService, SearchResult
from wearable import router


def result():
    return SearchResult(
        source_id="doc-1",
        title="Supplier payment guide",
        canonical_url="https://example.org/guide",
        snippet="A source-backed guide for supplier payments.",
        provider="oriom7_index",
        source_type="oriom7_index",
        fetched_at=datetime(2026, 12, 18, tzinfo=timezone.utc),
        published_at=None,
        language="en",
        score=0.9,
    )


class FakeIndex:
    async def search(self, query, limit, language=None):
        return [result()]


def app_with_identity(identity="user-1"):
    app = FastAPI()
    app.include_router(router)
    app.state.retrieval_service = RetrievalService(FakeIndex())

    @app.middleware("http")
    async def auth(request, call_next):
        request.state.user_id = identity
        return await call_next(request)

    return app


def test_wearable_search_returns_compact_source_grounded_results():
    response = TestClient(app_with_identity()).post(
        "/v1/wearable/search", json={"query": "supplier payment"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["experience"] == "wearable_search"
    assert body["result_count"] == 1
    assert body["results"][0]["source"]["url"] == "https://example.org/guide"
    assert body["actions_enabled"] is False
    assert response.headers["cache-control"] == "no-store, private"


def test_wearable_search_requires_identity():
    response = TestClient(app_with_identity(None)).post(
        "/v1/wearable/search", json={"query": "supplier payment"}
    )
    assert response.status_code == 401


def test_wearable_search_rejects_external_sources_and_extra_fields():
    client = TestClient(app_with_identity())
    response = client.post(
        "/v1/wearable/search",
        json={"query": "supplier payment", "sources": ["external"]},
    )
    assert response.status_code == 422
    response = client.post(
        "/v1/wearable/search",
        json={"query": "supplier payment", "execute_payment": True},
    )
    assert response.status_code == 422


class FakeModelResult:
    provider = "test-provider"
    model = "test-model"
    text = "A concise general answer."
    input_tokens = 12
    output_tokens = 8
    total_tokens = 20
    estimated_cost_usd = 0.0
    provider_request_id = "test-request"


class FakeOrchestrator:
    providers = [object()]

    async def generate(self, prompt, instructions, max_output_tokens):
        assert "no access to personal memory" in instructions
        assert "Never initiate" in instructions
        return FakeModelResult(), False


def test_wearable_assistant_is_non_grounded_and_has_no_actions():
    app = app_with_identity()
    app.state.model_orchestrator = FakeOrchestrator()
    response = TestClient(app).post(
        "/v1/wearable/assistant",
        json={"prompt": "Explain what an FX spread means."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["experience"] == "wearable_assistant"
    assert body["grounding"] == "not_requested"
    assert body["memory_used"] is False
    assert body["tools_enabled"] is False
    assert body["actions_enabled"] is False
    assert response.headers["cache-control"] == "no-store, private"


def test_wearable_assistant_rejects_extra_action_fields():
    app = app_with_identity()
    app.state.model_orchestrator = FakeOrchestrator()
    response = TestClient(app).post(
        "/v1/wearable/assistant",
        json={"prompt": "Pay supplier invoice", "execute_payment": True},
    )
    assert response.status_code == 422


def test_wearable_assistant_requires_identity():
    app = app_with_identity(None)
    app.state.model_orchestrator = FakeOrchestrator()
    response = TestClient(app).post(
        "/v1/wearable/assistant",
        json={"prompt": "Explain escrow."},
    )
    assert response.status_code == 401
