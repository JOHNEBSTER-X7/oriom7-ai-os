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
from global_commerce import router as global_commerce_router
from global_commerce_discovery import router as global_commerce_discovery_router
from global_commerce_qualification import router as global_commerce_qualification_router
from global_commerce_matching import router as global_commerce_matching_router
from global_commerce_operations import router as global_commerce_operations_router
from global_commerce_customer_acquisition import router as global_commerce_customer_acquisition_router
from independent_model_review import router as independent_model_review_router
from global_trade_intelligence import router as global_trade_intelligence_router
from global_procurement_network import router as global_procurement_network_router
from global_knowledge_repositories import router as global_knowledge_repositories_router
from multi_model_intelligence import router as multi_model_intelligence_router


@asynccontextmanager
async def lifespan(application: FastAPI):
    database_url = os.getenv("DATABASE_URL")
    environment = os.getenv("ORIOM7_ENV", "development").lower()
    pool = None
    application.state.model_orchestrator = build_orchestrator_from_env()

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
app.include_router(global_commerce_router)
app.include_router(global_commerce_discovery_router)
app.include_router(global_commerce_qualification_router)
app.include_router(global_commerce_matching_router)
app.include_router(global_commerce_operations_router)
app.include_router(global_commerce_customer_acquisition_router)
app.include_router(independent_model_review_router)
app.include_router(global_trade_intelligence_router)
app.include_router(global_procurement_network_router)
app.include_router(global_knowledge_repositories_router)
app.include_router(multi_model_intelligence_router)


@app.get("/v1/status", tags=["system"])
async def status() -> dict[str, str]:
    """Return a minimal liveness response without exposing infrastructure details."""
    return {"status": "ok"}

