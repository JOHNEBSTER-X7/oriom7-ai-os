from agent_orchestration import (
    INTELLIGENCE_DOMAIN_STEPS,
    IntelligenceOrchestrationRequest,
    router,
)


def test_intelligence_orchestration_domain_catalog_and_request_contract():
    payload = IntelligenceOrchestrationRequest(
        objective="Assess global opportunities for AI-enabled industrial technology.",
        domains=["technology", "investment_funding", "commercialisation", "technology"],
        routing_profile="balanced",
        privacy_tier="restricted",
    )
    assert payload.domains == ["technology", "investment_funding", "commercialisation", "technology"]
    assert set(INTELLIGENCE_DOMAIN_STEPS) >= set(payload.domains)
    route = next(
        item for item in router.routes
        if getattr(item, "path", "") == "/v1/agents/organisations/{org_id}/intelligence/orchestrate"
    )
    assert "POST" in route.methods


def test_intelligence_orchestration_catalog_covers_all_supported_domains():
    expected = {
        "global_research", "technology", "patent_ip", "researcher",
        "investment_funding", "commercialisation", "corporate", "market",
        "financial", "supply_chain", "regulatory",
    }
    assert set(INTELLIGENCE_DOMAIN_STEPS) == expected
    assert all(tool in {"knowledge.search", "assistant.generate", "report.summarise"}
               for _, tool, _ in INTELLIGENCE_DOMAIN_STEPS.values())
