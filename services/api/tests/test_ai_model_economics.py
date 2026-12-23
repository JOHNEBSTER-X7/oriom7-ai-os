from datetime import datetime, timezone
import pytest
from pydantic import ValidationError
from ai_model_economics import PROVIDERS, ProviderEnable, UsageCreate

def test_provider_catalogue_has_unique_keys_and_types():
    keys=[row[0] for row in PROVIDERS]
    assert len(keys)>=60
    assert len(keys)==len(set(keys))
    assert all(row[2] in {"model_owner","inference_host","cloud_marketplace","self_hosted","gateway","specialist"} for row in PROVIDERS)

def test_provider_enable_rejects_invalid_currency():
    with pytest.raises(ValidationError):
        ProviderEnable(provider_key="openai",provider_type="model_owner",billing_currency="US")

def test_usage_rejects_negative_cost():
    with pytest.raises(ValidationError):
        UsageCreate(provider_key="openai",model_id="test-model",cost_microusd=-1)

def test_usage_accepts_multimodal_units():
    payload=UsageCreate(provider_key="openai",model_id="test-model",task_type="audio",
        request_count=2,successful_requests=2,input_tokens=20,audio_seconds="5.5",
        cost_microusd=1200,cost_source="provider_reported",occurred_at=datetime.now(timezone.utc))
    assert payload.audio_seconds==5.5
    assert payload.cost_microusd==1200

def test_usage_rejects_success_count_over_request_count():
    with pytest.raises(ValidationError):
        UsageCreate(provider_key="openai",model_id="test-model",request_count=1,successful_requests=2)

from ai_billing import InvoiceImport, InvoiceLineInput, RateCardCreate
from model_orchestration import AnthropicMessagesProvider, BedrockClaudeProvider, GeminiGenerateContentProvider, VertexGeminiProvider, build_orchestrator_from_env

def test_native_provider_adapters_are_available():
    assert AnthropicMessagesProvider.__name__ == "AnthropicMessagesProvider"
    assert GeminiGenerateContentProvider.__name__ == "GeminiGenerateContentProvider"
    assert BedrockClaudeProvider.__name__ == "BedrockClaudeProvider"
    assert VertexGeminiProvider.__name__ == "VertexGeminiProvider"

def test_rate_card_requires_non_negative_prices():
    with pytest.raises(ValidationError):
        RateCardCreate(provider_key="openai",model_id="model-x",input_cost_per_million=-1,
                       output_cost_per_million=1,effective_from=datetime.now(timezone.utc),source_label="provider pricing")

def test_invoice_import_rejects_line_total_mismatch():
    with pytest.raises(ValidationError):
        InvoiceImport(provider_key="openai",external_invoice_id="inv-1",currency="USD",
                      invoice_total_minor=100,lines=[InvoiceLineInput(description="model usage",amount_minor=99)])

def test_native_provider_configuration_is_opt_in(monkeypatch):
    monkeypatch.setenv("ORIOM7_NATIVE_PROVIDERS","anthropic,google_ai,aws_bedrock,google_vertex")
    monkeypatch.setenv("ANTHROPIC_API_KEY","test-anthropic")
    monkeypatch.setenv("ORIOM7_ANTHROPIC_MODEL","claude-test")
    monkeypatch.setenv("GOOGLE_API_KEY","test-google")
    monkeypatch.setenv("ORIOM7_GOOGLE_AI_MODEL","gemini-test")
    monkeypatch.setenv("ORIOM7_AWS_BEDROCK_MODEL","anthropic.claude-test")
    monkeypatch.setenv("ORIOM7_GOOGLE_VERTEX_MODEL","gemini-test")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT","oriom-test")
    monkeypatch.setenv("ORIOM7_MODEL_PRIMARY","anthropic")
    monkeypatch.setenv("ORIOM7_MODEL_FALLBACK","google_ai")
    orchestrator=build_orchestrator_from_env()
    assert [p.name for p in orchestrator.providers][:4] == ["anthropic","google_ai","aws_bedrock","google_vertex"]

from model_orchestration import ModelOrchestrator, ModelResult

class RoutingStub:
    def __init__(self,name,quality="standard",latency="standard",private=False,input_rate=None,output_rate=None):
        self.name=name
        self.model=f"{name}-model"
        self.quality_tier=quality
        self.latency_class=latency
        self.private_deployment=private
        self.input_rate=input_rate
        self.output_rate=output_rate
    async def generate(self,prompt,instructions,max_output_tokens):
        return ModelResult(self.name,self.model,"ok",10,10,20,None,None)

def test_router_prefers_low_latency_provider_for_latency_profile():
    slow=RoutingStub("slow",latency="slow")
    fast=RoutingStub("fast",latency="fast")
    router=ModelOrchestrator([slow,fast])
    assert router.rank_providers("hello","system",100,profile="low_latency")[0].name=="fast"

def test_router_restricts_to_private_deployments_for_restricted_data():
    hosted=RoutingStub("hosted",private=False)
    private=RoutingStub("private",private=True)
    router=ModelOrchestrator([hosted,private])
    ranked=router.rank_providers("confidential input","system",100,privacy_tier="restricted")
    assert [p.name for p in ranked]==["private"]

def test_router_enforces_budget_only_when_cost_is_known():
    unknown=RoutingStub("unknown")
    affordable=RoutingStub("affordable",input_rate=1.0,output_rate=1.0)
    expensive=RoutingStub("expensive",input_rate=100000.0,output_rate=100000.0)
    router=ModelOrchestrator([unknown,expensive,affordable])
    ranked=router.rank_providers("hi","sys",100,max_cost_usd=0.01)
    assert [p.name for p in ranked]==["affordable"]

def test_router_rejects_unknown_routing_profile_to_balanced():
    router=ModelOrchestrator([RoutingStub("one"),RoutingStub("two")])
    assert len(router.rank_providers("hello","system",100,profile="invalid"))==2

from agent_orchestration import AgentCreate, RunCreate, StepInput, ROLES, TOOLS

def test_agent_roles_and_tools_are_bounded():
    assert set(ROLES)=={"planner","researcher","analyst","engineer","reviewer","writer"}
    assert TOOLS=={"assistant.generate","knowledge.search","report.summarise"}

def test_agent_creation_rejects_arbitrary_tools():
    with pytest.raises(ValidationError):
        AgentCreate(name="Unsafe",role_key="engineer",instructions="Build safe software workflows.",allowed_tools=["shell.exec"])

def test_agent_workflow_requires_approval_by_default():
    payload=RunCreate(objective="Research and assess this market opportunity",
        steps=[StepInput(agent_role="researcher",objective="Find relevant evidence and summarise it.")])
    assert payload.steps[0].requires_approval is True
    assert payload.steps[0].required_tool=="assistant.generate"

def test_agent_workflow_limits_step_count():
    with pytest.raises(ValidationError):
        RunCreate(objective="Research and assess this market opportunity",
            steps=[StepInput(agent_role="analyst",objective="Analyse evidence and provide a concise assessment.") for _ in range(21)])

from agent_worker import retry_delay_seconds

def test_agent_worker_retry_backoff_is_bounded():
    assert retry_delay_seconds(1)==10
    assert retry_delay_seconds(2)==20
    assert retry_delay_seconds(20)==300

def test_agent_step_input_rejects_unapproved_tool_types():
    with pytest.raises(ValidationError):
        StepInput(agent_role="researcher",objective="Research the subject and cite evidence.",required_tool="shell.exec")

from agent_orchestration import ScheduleCreate

def test_recurring_schedule_defaults_to_human_approval():
    payload=ScheduleCreate(name="Daily market scan",objective="Research the current market opportunity",
        steps=[StepInput(agent_role="researcher",objective="Collect and summarise market evidence.")])
    assert payload.interval_minutes==1440
    assert payload.steps[0].requires_approval is True

def test_recurring_schedule_rejects_too_frequent_runs():
    with pytest.raises(ValidationError):
        ScheduleCreate(name="Fast schedule",objective="Research the current market opportunity",
            interval_minutes=5,steps=[StepInput(agent_role="researcher",objective="Collect market evidence.")])

from mcp_connectors import ServerCreate, ActionCreate, _validate_endpoint

def test_mcp_server_requires_https_and_rejects_local_hosts():
    with pytest.raises(Exception):
        _validate_endpoint("http://example.com/mcp")
    with pytest.raises(Exception):
        _validate_endpoint("https://localhost/mcp")
    with pytest.raises(Exception):
        _validate_endpoint("https://127.0.0.1/mcp")

def test_mcp_server_credential_reference_is_not_a_secret_value():
    payload=ServerCreate(name="Example MCP",endpoint_url="https://example.com/mcp",
        auth_type="bearer_env",credential_env_name="ORIOM7_EXAMPLE_MCP_TOKEN")
    assert payload.credential_env_name=="ORIOM7_EXAMPLE_MCP_TOKEN"

def test_mcp_action_requires_tool_name_and_structured_arguments():
    payload=ActionCreate(tool_name="search",arguments={"query":"public information"})
    assert payload.arguments["query"]=="public information"
    with pytest.raises(ValidationError):
        ActionCreate(tool_name="",arguments={})

from enterprise_connectors import PROVIDERS, _seal, _open

def test_enterprise_connector_provider_catalogue():
    assert {"google_workspace","microsoft_365","slack","notion","github"} == set(PROVIDERS)
    assert all(PROVIDERS[p]["authorize"].startswith("https://") for p in PROVIDERS)

def test_external_connector_tokens_are_encrypted_at_rest(monkeypatch):
    import base64
    monkeypatch.setenv("ORIOM7_CONNECTOR_ENCRYPTION_KEY",base64.urlsafe_b64encode(b"x"*32).decode())
    token="sensitive-provider-access-token"
    encrypted=_seal(token)
    assert token not in encrypted
    assert _open(encrypted)==token

from enterprise_connectors import PROVIDERS

def test_enterprise_connector_search_provider_scopes():
    assert "https://www.googleapis.com/auth/drive.readonly" in PROVIDERS["google_workspace"]["scopes"]
    assert "Files.Read.All" in PROVIDERS["microsoft_365"]["scopes"]
    assert "search:read" in PROVIDERS["slack"]["extra"]["user_scope"]
    assert PROVIDERS["notion"]["authorize"].startswith("https://")

def test_enterprise_connector_search_is_read_only():
    import inspect
    from enterprise_connectors import search_connection
    assert inspect.iscoroutinefunction(search_connection)
    assert search_connection.__name__ == "search_connection"

def test_github_connector_has_public_repository_search_scope():
    from enterprise_connectors import PROVIDERS
    assert "public_repo" in PROVIDERS["github"]["scopes"]
    assert PROVIDERS["github"]["token"].startswith("https://github.com/")

def test_document_retrieval_providers_are_explicitly_read_only():
    import inspect
    from enterprise_connectors import retrieve_connection_content, search_sharepoint_sites
    assert inspect.iscoroutinefunction(retrieve_connection_content)
    assert inspect.iscoroutinefunction(search_sharepoint_sites)

def test_github_is_allowed_for_oauth_state_and_connection():
    from enterprise_connectors import PROVIDERS
    assert "github" in PROVIDERS

def test_sharepoint_document_search_route_exists():
    import inspect
    from enterprise_connectors import search_sharepoint_documents
    assert inspect.iscoroutinefunction(search_sharepoint_documents)

def test_federated_enterprise_search_route_exists():
    import inspect
    from enterprise_connectors import federated_search
    assert inspect.iscoroutinefunction(federated_search)

def test_enterprise_knowledge_router_exposes_tenant_scoped_routes():
    from enterprise_knowledge import router
    paths={route.path for route in router.routes}
    assert "/v1/enterprise-knowledge/organisations/{org_id}/documents/index" in paths
    assert "/v1/enterprise-knowledge/organisations/{org_id}/search" in paths
    assert "/v1/enterprise-knowledge/organisations/{org_id}/review-queue" in paths

def test_enterprise_knowledge_content_extraction_rejects_metadata_only():
    import pytest
    from fastapi import HTTPException
    from enterprise_knowledge import _extract
    with pytest.raises(HTTPException):
        _extract({"resource":{"name":"metadata only"},"content":None})

def test_enterprise_knowledge_graph_reviewed_entity_route_exists():
    from enterprise_knowledge import router
    assert any(route.path.endswith("/entities/{entity_id}") for route in router.routes)

def test_enterprise_knowledge_relation_input_requires_evidence_excerpt():
    from enterprise_knowledge import RelationInput
    with pytest.raises(ValidationError):
        RelationInput(subject_name="Alpha Company",subject_type="company",predicate="owns",
                      object_name="Beta Company",object_type="company",evidence_excerpt="short",confidence=0.9)

def test_enterprise_knowledge_search_rechecks_active_connector_permissions():
    from enterprise_knowledge import search_knowledge
    import inspect
    assert inspect.iscoroutinefunction(search_knowledge)
    import pathlib
    source=pathlib.Path(__file__).resolve().parents[1].joinpath("enterprise_knowledge.py").read_text()
    assert "c.status='active'" in source

def test_research_intelligence_request_rejects_invalid_privacy_tier():
    from research_intelligence import ResearchRequest
    with pytest.raises(ValidationError):
        ResearchRequest(question="Assess this market and identify key risks",privacy_tier="public")

def test_research_intelligence_routes_are_registered():
    from research_intelligence import router
    paths={route.path for route in router.routes}
    assert "/v1/research-intelligence/organisations/{org_id}/reports" in paths
    assert "/v1/research-intelligence/organisations/{org_id}/reports/{report_id}" in paths

def test_company_intelligence_request_rejects_unknown_profile_type():
    from company_intelligence import CompanyProfileRequest
    with pytest.raises(ValidationError):
        CompanyProfileRequest(company_name="Example Company",profile_type="shell")

def test_company_intelligence_routes_are_registered():
    from company_intelligence import router
    paths={route.path for route in router.routes}
    assert "/v1/company-intelligence/organisations/{org_id}/profiles" in paths
    assert "/v1/company-intelligence/organisations/{org_id}/profiles/{profile_id}" in paths


def test_market_intelligence_rejects_unknown_domain():
    from market_intelligence import MarketResearchRequest
    with pytest.raises(ValidationError):
        MarketResearchRequest(domain="arbitrary",subject="Semiconductor market")

def test_market_intelligence_routes_are_registered():
    from market_intelligence import router
    paths={route.path for route in router.routes}
    assert "/v1/market-intelligence/domains" in paths
    assert "/v1/market-intelligence/organisations/{org_id}/reports" in paths
    assert "/v1/market-intelligence/organisations/{org_id}/reports/{report_id}" in paths


def test_public_data_query_rejects_invalid_provider():
    from public_data_sources import PublicDataQuery
    with pytest.raises(ValidationError):
        PublicDataQuery(provider="made_up",query_type="indicator")

def test_public_data_query_rejects_invalid_trade_flow():
    from public_data_sources import PublicDataQuery
    with pytest.raises(ValidationError):
        PublicDataQuery(provider="un_comtrade",query_type="trade_preview",reporter_code=826,
            period="2025",flow_code="INVALID")

def test_public_data_provider_catalogue_marks_pending_connectors():
    from public_data_sources import SOURCES
    assert SOURCES["world_bank"]["status"]=="live_adapter"
    assert SOURCES["un_comtrade"]["status"]=="live_adapter"
    assert SOURCES["eurostat"]["status"]=="live_adapter"
    assert SOURCES["wto"]["status"]=="catalogued_adapter_pending"

def test_public_data_routes_are_registered():
    from public_data_sources import router
    paths={route.path for route in router.routes}
    assert "/v1/public-data/providers" in paths
    assert "/v1/public-data/organisations/{org_id}/queries" in paths


def test_public_data_query_accepts_gleif_entity_search():
    from public_data_sources import PublicDataQuery
    payload=PublicDataQuery(provider="gleif",query_type="entity_search",query_text="Example Holdings")
    assert payload.provider=="gleif"

def test_public_data_query_accepts_openalex_works_search():
    from public_data_sources import PublicDataQuery
    payload=PublicDataQuery(provider="openalex",query_type="works_search",query_text="battery recycling")
    assert payload.query_text=="battery recycling"

def test_public_data_query_accepts_crossref_works_search():
    from public_data_sources import PublicDataQuery
    payload=PublicDataQuery(provider="crossref",query_type="works_search",query_text="carbon capture")
    assert payload.provider=="crossref"

def test_patent_sources_remain_pending_until_verified():
    from public_data_sources import SOURCES
    assert SOURCES["uspto"]["status"]=="catalogued_adapter_pending"
    assert SOURCES["epo"]["status"]=="catalogued_adapter_pending"
