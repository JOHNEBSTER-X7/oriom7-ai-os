from fastapi import FastAPI
from fastapi.testclient import TestClient

from capability_registry import router


def test_capability_catalog_discloses_implementation_boundaries():
    app = FastAPI()
    app.include_router(router)
    response = TestClient(app).get("/v1/capabilities")
    assert response.status_code == 200
    data = response.json()
    providers = {item["id"]: item["status"] for item in data["llm_providers"]}
    assert providers["openai"] == "implemented_configurable"
    assert providers["anthropic"] == "planned"
    assert "finance_banking_insurance" in data["industry_specialists"]
    assert "mcp_client" in data["capability_groups"]["connector_protocols"]
    assert "scheduled_jobs" in data["capability_groups"]["automation_tools"]
    assert "search" in data["capability_groups"]["non_automation_tools"]
    assert "not a claim of a live connection" in data["important_note"]
