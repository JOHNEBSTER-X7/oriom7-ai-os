import asyncio
import json

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from accessibility import authenticated_subject
from independent_model_review import router
from model_orchestration import (AnthropicMessagesProvider, ModelOrchestrator, ModelResult, ProviderUnavailable, build_orchestrator_from_env)


class FakeProvider:
    def __init__(self, name="anthropic", fail=False):
        self.name, self.model, self.fail = name, "claude-test-model", fail
        self.calls = 0
        self.prompt = None
        self.instructions = None

    async def generate(self, prompt, instructions, max_output_tokens):
        self.calls += 1
        self.prompt, self.instructions = prompt, instructions
        if self.fail:
            raise ProviderUnavailable(self.name)
        return ModelResult(self.name, self.model, "Independent review: further evidence is required.",
                           30, 20, 50, 0.001, "req_review")


def client_for(provider):
    app = FastAPI()
    app.include_router(router)
    app.state.model_orchestrator = ModelOrchestrator([provider])

    @app.middleware("http")
    async def identity(request, call_next):
        request.state.user_id = request.headers.get("X-Test-User")
        return await call_next(request)

    return TestClient(app)


def payload(**overrides):
    data = {"workflow": "evidence_qualification",
            "material": "Supplier claims to manufacture GPU servers and lists three product models.",
            "initial_assessment": "The supplier appears qualified.",
            "initial_provider": "openai"}
    data.update(overrides)
    return data


def test_independent_review_requires_authentication():
    provider = FakeProvider()
    response = client_for(provider).post("/v1/assistant/independent-review", json=payload())
    assert response.status_code == 401
    assert provider.calls == 0


def test_independent_review_calls_selected_provider_and_does_not_mutate():
    provider = FakeProvider()
    response = client_for(provider).post("/v1/assistant/independent-review",
        headers={"X-Test-User": "alice"}, json=payload())
    assert response.status_code == 200
    data = response.json()
    assert data["review_provider"]["provider"] == "anthropic"
    assert data["usage"]["total_tokens"] == 50
    assert data["limitations"]
    assert "untrusted data" in provider.instructions
    assert "Supplier claims" in provider.prompt
    assert provider.calls == 1


def test_independent_review_rejects_same_provider_as_initial_assessment():
    provider = FakeProvider("openai")
    response = client_for(provider).post("/v1/assistant/independent-review",
        headers={"X-Test-User": "alice"},
        json=payload(review_provider="openai", initial_provider="openai"))
    assert response.status_code == 422
    assert provider.calls == 0


def test_independent_review_does_not_fallback_to_another_provider():
    provider = FakeProvider(fail=True)
    backup = FakeProvider("openai")
    app = FastAPI()
    app.include_router(router)
    app.state.model_orchestrator = ModelOrchestrator([provider, backup])

    @app.middleware("http")
    async def identity(request, call_next):
        request.state.user_id = "alice"
        return await call_next(request)

    response = TestClient(app).post("/v1/assistant/independent-review", json=payload())
    assert response.status_code == 503
    assert provider.calls == 1
    assert backup.calls == 0


def test_anthropic_messages_adapter_normalises_response(monkeypatch):
    response = httpx.Response(200, headers={"request-id": "req_anthropic"},
        json={"id": "msg_123", "model": "claude-test-model", "stop_reason": "end_turn",
              "content": [{"type": "text", "text": "Reviewed."}],
              "usage": {"input_tokens": 11, "output_tokens": 7}})
    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            self.request = None
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            return False
        async def post(self, url, headers, json):
            self.request = (url, headers, json)
            response.request = httpx.Request("POST", url)
            return response

    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)
    provider = AnthropicMessagesProvider("test-secret", "claude-test-model", 1.0, 2.0)
    result = asyncio.run(provider.generate("Question", "System rules", 300))
    assert result.provider == "anthropic"
    assert result.text == "Reviewed."
    assert result.total_tokens == 18
    assert result.estimated_cost_usd == (11 + 14) / 1_000_000
    assert result.provider_request_id == "req_anthropic"



def test_anthropic_provider_is_optional_and_requires_key_and_model(monkeypatch):
    for name in ("OPENAI_API_KEY", "ORIOM7_OPENAI_MODEL", "DEEPSEEK_API_KEY",
                 "ORIOM7_DEEPSEEK_MODEL", "ANTHROPIC_API_KEY", "ORIOM7_ANTHROPIC_MODEL"):
        monkeypatch.delenv(name, raising=False)
    assert build_orchestrator_from_env().providers == []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-secret")
    assert build_orchestrator_from_env().providers == []
    monkeypatch.setenv("ORIOM7_ANTHROPIC_MODEL", "claude-test-model")
    providers = build_orchestrator_from_env().providers
    assert len(providers) == 1
    assert providers[0].name == "anthropic"
    assert providers[0].model == "claude-test-model"


def test_procurement_independent_review_workflow_is_supported():
    from independent_model_review import IndependentReviewRequest, build_review_prompt
    request = IndependentReviewRequest(
        workflow="procurement_intelligence",
        material="A public tender listing claims to invite bids for enterprise server hardware.",
        source_notes="Operator supplied a tender page URL and publication date.")
    prompt, instructions = build_review_prompt(request)
    assert "procurement_intelligence" in prompt
    assert "deadline" in instructions
    assert "tender submissions" in instructions
