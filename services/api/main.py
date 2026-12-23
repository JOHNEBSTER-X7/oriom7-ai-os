from contextlib import asynccontextmanager
import os

from fastapi import FastAPI

from accessibility import MemoryProfileStore, PostgresProfileStore, router as accessibility_router
from response_adaptation import router as assistant_accessibility_router
from assistant_generation import router as generation_router, catalog_router as model_catalog_router
from model_orchestration import build_orchestrator_from_env
from retrieval import (PostgresLexicalIndex, RetrievalService, build_external_search_providers_from_env, router as search_router)
from ingestion import router as ingestion_router
from semantic_index import PostgresVectorIndex, build_embedding_provider_from_env
from knowledge_graph import router as knowledge_graph_router
from research_agents import router as research_agents_router
from capability_registry import router as capability_registry_router
from language_intelligence import build_language_detector_from_env
from prompt_sources import router as prompt_sources_router
from prompt_discovery import router as prompt_discovery_router
from prompt_catalogue import router as prompt_catalogue_router
from prompt_evaluation import router as prompt_evaluation_router
from marketplace import router as marketplace_router
from enterprise import router as enterprise_router
from billing import router as billing_router
from developer_console import router as developer_console_router
from oauth import router as oauth_router
from growth_engine import router as growth_engine_router
from global_scale_engine import router as global_scale_engine_router
from global_portfolio_engine import router as global_portfolio_engine_router
from ai_model_economics import router as ai_model_economics_router
from ai_billing import router as ai_billing_router
from agent_orchestration import router as agent_orchestration_router
from mcp_connectors import router as mcp_connectors_router
from enterprise_connectors import router as enterprise_connectors_router
from enterprise_knowledge import router as enterprise_knowledge_router
from research_intelligence import router as research_intelligence_router
from company_intelligence import router as company_intelligence_router
from market_intelligence import router as market_intelligence_router
from public_data_sources import router as public_data_sources_router
from patent_intelligence import router as patent_intelligence_router
from technology_intelligence import router as technology_intelligence_router
from api_platform import api_platform_middleware


@asynccontextmanager
async def lifespan(application: FastAPI):
    database_url = os.getenv("DATABASE_URL")
    environment = os.getenv("ORIOM7_ENV", "development").lower()
    pool = None
    application.state.model_orchestrator = build_orchestrator_from_env()
    application.state.language_detector = build_language_detector_from_env()

    if database_url:
        try:
            import asyncpg
        except ImportError as exc:
            raise RuntimeError("Install asyncpg to use DATABASE_URL-backed profile storage.") from exc
        pool = await asyncpg.create_pool(database_url, min_size=1, max_size=10)
        application.state.database_pool = pool
        application.state.accessibility_profile_store = PostgresProfileStore(pool)
        embedding_provider = build_embedding_provider_from_env() if os.getenv("ORIOM7_SEMANTIC_SEARCH_ENABLED", "false").lower() == "true" else None
        semantic_index = PostgresVectorIndex(pool, embedding_provider) if embedding_provider else None
        application.state.embedding_provider = embedding_provider
        application.state.retrieval_service = RetrievalService(
            PostgresLexicalIndex(pool), build_external_search_providers_from_env(), semantic_index
        )
    else:
        if environment == "production":
            raise RuntimeError("DATABASE_URL is required in production; refusing ephemeral profile storage.")
        application.state.accessibility_profile_store = MemoryProfileStore()
        application.state.embedding_provider = None
        application.state.retrieval_service = RetrievalService(None, build_external_search_providers_from_env())

    try:
        yield
    finally:
        if pool is not None:
            await pool.close()


app = FastAPI(title="ORIOM7 API", version="1.1.0", lifespan=lifespan)
app.include_router(accessibility_router)
app.include_router(assistant_accessibility_router)
app.include_router(generation_router)
app.include_router(model_catalog_router)
app.include_router(search_router)
app.include_router(ingestion_router)
app.include_router(knowledge_graph_router)
app.include_router(research_agents_router)
app.include_router(capability_registry_router)
app.include_router(prompt_sources_router)
app.include_router(prompt_discovery_router)
app.include_router(prompt_catalogue_router)
app.include_router(prompt_evaluation_router)
app.include_router(marketplace_router)
app.include_router(enterprise_router)
app.include_router(billing_router)
app.include_router(developer_console_router)
app.include_router(oauth_router)
app.include_router(growth_engine_router)
app.include_router(global_scale_engine_router)
app.include_router(global_portfolio_engine_router)
app.include_router(ai_model_economics_router)
app.include_router(ai_billing_router)
app.include_router(agent_orchestration_router)
app.include_router(mcp_connectors_router)
app.include_router(enterprise_connectors_router)
app.include_router(enterprise_knowledge_router)
app.include_router(research_intelligence_router)
app.include_router(company_intelligence_router)
app.include_router(market_intelligence_router)
app.include_router(public_data_sources_router)
app.include_router(patent_intelligence_router)
app.include_router(technology_intelligence_router)
app.middleware('http')(api_platform_middleware)


@app.get("/v1/status", tags=["system"])
async def status() -> dict[str, str]:
    """Return a minimal liveness response without exposing infrastructure details."""
    return {"status": "ok"}
