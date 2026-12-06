from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from multi_model_intelligence import (
    PROVIDER_CATALOG, RoutingPreviewRequest, build_routing_preview, router,
)

class Provider:
    def __init__(self, name):
        self.name, self.model = name, name + "-test"

def test_catalog_separates_supported_and_planned_providers():
    by_id = {item["id"]: item for item in PROVIDER_CATALOG}
    assert by_id["openai"]["status"] == "supported"
    assert by_id["anthropic"]["status"] == "supported"
    assert by_id["deepseek"]["status"] == "supported"
    assert by_id["gemini"]["status"] == "planned"
    assert by_id["qwen"]["status"] == "planned"

def test_translation_routing_prefers_configured_qwen_then_falls_back_to_available():
    result = build_routing_preview(
        RoutingPreviewRequest(task="translation", language="zh-CN"),
        {"openai": Provider("openai"), "deepseek": Provider("deepseek")},
    )
    assert result["selected_providers"] == ["openai"]
    assert result["execution_performed"] is False

def test_sensitive_routing_requires_explicit_provider_allowlist():
    with pytest.raises(ValueError, match="explicit allowed_providers"):
        build_routing_preview(
            RoutingPreviewRequest(task="research", privacy="sensitive"),
            {"openai": Provider("openai")},
        )

def test_collaboration_is_opt_in_and_requires_two_configured_providers():
    payload = RoutingPreviewRequest(task="independent_review", collaboration=True, max_models=2)
    result = build_routing_preview(payload, {"openai": Provider("openai"), "anthropic": Provider("anthropic")})
    assert result["selected_providers"] == ["anthropic", "openai"]
    assert result["collaboration_enabled"] is True
    assert len(result["collaboration_plan"]) == 2

def test_collaboration_does_not_run_when_only_one_provider_is_configured():
    payload = RoutingPreviewRequest(task="research", collaboration=True, max_models=2)
    with pytest.raises(ValueError, match="two explicitly allowed"):
        build_routing_preview(payload, {"openai": Provider("openai")})

def test_routing_rejects_unknown_provider():
    with pytest.raises(ValueError, match="Unknown provider"):
        build_routing_preview(
            RoutingPreviewRequest(task="chat", allowed_providers=["madeup"]),
            {"openai": Provider("openai")},
        )

def test_provider_routes_are_authenticated_and_preview_only():
    app = FastAPI()
    app.include_router(router)
    app.state.model_orchestrator = SimpleNamespace(providers=[Provider("openai")])
    @app.middleware("http")
    async def identity(request, call_next):
        request.state.user_id = request.headers.get("X-Test-User")
        return await call_next(request)
    client = TestClient(app)
    assert client.get("/v1/intelligence/providers").status_code == 401
    response = client.post("/v1/intelligence/routing/preview",
        headers={"X-Test-User": "alice"},
        json={"task": "research"})
    assert response.status_code == 200
    assert response.json()["execution_performed"] is False
