"""ORIOM7 multi-model intelligence control plane (Milestone 10).

This module describes provider capabilities and routing intent without making
vendor calls. Only configured runtime adapters are executable.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/intelligence", tags=["multi-model-intelligence"])

PROVIDER_CATALOG: tuple[dict[str, Any], ...] = (
    {"id": "openai", "name": "OpenAI", "status": "supported", "strengths": ["general_reasoning", "coding", "multimodal_ecosystem"], "planned_capabilities": ["vision", "audio", "embeddings"]},
    {"id": "anthropic", "name": "Anthropic Claude", "status": "supported", "strengths": ["long_context_reasoning", "analysis", "independent_review"], "planned_capabilities": ["vision"]},
    {"id": "deepseek", "name": "DeepSeek", "status": "supported", "strengths": ["reasoning", "coding", "cost_options"], "planned_capabilities": []},
    {"id": "gemini", "name": "Google Gemini", "status": "planned", "strengths": ["multimodal", "multilingual"], "planned_capabilities": ["vision", "audio", "video"]},
    {"id": "qwen", "name": "Alibaba Qwen", "status": "planned", "strengths": ["chinese_language", "multilingual", "open_weight_options"], "planned_capabilities": ["vision", "audio"]},
    {"id": "mistral", "name": "Mistral", "status": "planned", "strengths": ["multilingual", "deployment_flexibility"], "planned_capabilities": []},
    {"id": "cohere", "name": "Cohere", "status": "planned", "strengths": ["enterprise_search", "reranking", "embeddings"], "planned_capabilities": ["embeddings", "reranking"]},
    {"id": "llama", "name": "Meta Llama", "status": "planned", "strengths": ["open_weight", "self_hosting"], "planned_capabilities": ["vision", "audio"]},
    {"id": "phi", "name": "Microsoft Phi", "status": "planned", "strengths": ["small_model", "edge_deployment"], "planned_capabilities": []},
)

class RoutingPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task: str = Field(pattern="^(chat|research|coding|translation|chinese_market|independent_review|retrieval_reranking)$")
    language: str = Field(default="auto", min_length=2, max_length=35)
    privacy: str = Field(default="standard", pattern="^(standard|sensitive|restricted)$")
    collaboration: bool = False
    allowed_providers: list[str] = Field(default_factory=list, max_length=9)
    max_models: int = Field(default=1, ge=1, le=3)

def _runtime_providers(request: Any) -> dict[str, Any]:
    orchestrator = getattr(request.app.state, "model_orchestrator", None)
    return {provider.name: provider for provider in (orchestrator.providers if orchestrator else [])}

def build_routing_preview(payload: RoutingPreviewRequest, runtime: dict[str, Any]) -> dict[str, Any]:
    allowed = set(payload.allowed_providers) if payload.allowed_providers else set(runtime)
    unknown = allowed - {item["id"] for item in PROVIDER_CATALOG}
    if unknown:
        raise ValueError("Unknown provider identifiers: " + ", ".join(sorted(unknown)))
    eligible = [provider for provider in runtime if provider in allowed]
    # Sensitive/restricted data never crosses to an unapproved provider: callers
    # must explicitly enumerate allowed vendors for those classifications.
    if payload.privacy != "standard" and not payload.allowed_providers:
        raise ValueError("Sensitive or restricted requests require an explicit allowed_providers list.")
    if payload.task == "independent_review":
        preferred = ["anthropic", "openai", "deepseek"]
    elif payload.task == "coding":
        preferred = ["deepseek", "openai", "anthropic"]
    elif payload.task == "translation" or payload.task == "chinese_market":
        preferred = ["qwen", "gemini", "openai", "anthropic", "deepseek"]
    elif payload.task == "retrieval_reranking":
        preferred = ["cohere", "openai"]
    else:
        preferred = ["openai", "anthropic", "deepseek"]
    ordered = [name for name in preferred if name in eligible]
    ordered.extend(name for name in eligible if name not in ordered)
    selected = ordered[:1]
    collaboration_plan = []
    if payload.collaboration:
        if payload.max_models < 2:
            raise ValueError("Opt-in collaboration requires max_models of at least 2.")
        selected = ordered[:payload.max_models]
        if len(selected) < 2:
            raise ValueError("At least two explicitly allowed, configured providers are required for collaboration.")
        collaboration_plan = [
            {"role": "independent_draft_or_review", "provider": name}
            for name in selected
        ]
    return {
        "task": payload.task,
        "language": payload.language,
        "privacy": payload.privacy,
        "selected_providers": selected,
        "collaboration_enabled": payload.collaboration,
        "collaboration_plan": collaboration_plan,
        "execution_performed": False,
        "routing_note": "Preview only. No model was called. Model agreement is not independent factual verification.",
    }

@router.get("/providers")
async def list_provider_catalog(request: Request, subject: str = Depends(authenticated_subject)) -> dict[str, Any]:
    runtime = _runtime_providers(request)
    return {
        "providers": [
            {**item, "configured": item["id"] in runtime,
             "configured_model_ids": [runtime[item["id"]].model] if item["id"] in runtime else []}
            for item in PROVIDER_CATALOG
        ],
        "execution_policy": {
            "multi_model_collaboration": "explicit_opt_in_only",
            "automatic_fanout": False,
            "silent_cross_provider_fallback": False,
            "planned_providers_are_not_connected": True,
        },
    }

@router.post("/routing/preview")
async def preview_routing(payload: RoutingPreviewRequest, request: Request, subject: str = Depends(authenticated_subject)) -> dict[str, Any]:
    try:
        return build_routing_preview(payload, _runtime_providers(request))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "invalid_routing_policy", "message": str(exc)}) from exc
