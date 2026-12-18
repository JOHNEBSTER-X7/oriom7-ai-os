"""Compact, authenticated search adapter for DRAGO X wearable clients.

This endpoint reuses ORIOM7's existing retrieval service. It does not execute
financial actions or claim to provide live account/transaction state.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/wearable", tags=["wearable"])


class WearableSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=500)
    language: str | None = Field(default=None, min_length=2, max_length=35)
    limit: int = Field(default=5, ge=1, le=5)
    sources: list[str] = Field(default_factory=lambda: ["oriom7_index"], min_length=1, max_length=1)

    @classmethod
    def model_validate(cls, obj, *args, **kwargs):
        return super().model_validate(obj, *args, **kwargs)

    @classmethod
    def validate_sources(cls, value):
        if value != ["oriom7_index"]:
            raise ValueError("Wearable search currently supports the owned ORIOM7 index only.")
        return value


@router.post("/search")
async def wearable_search(
    payload: WearableSearchRequest,
    request: Request,
    response: Response,
    subject: str = Depends(authenticated_subject),
) -> dict:
    # Explicitly prevent shared/proxy caching of potentially user-contextual requests.
    response.headers["Cache-Control"] = "no-store, private"
    response.headers["Vary"] = "Authorization, Cookie"
    service = getattr(request.app.state, "retrieval_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail={
            "code": "search_unavailable",
            "message": "ORIOM7 search is temporarily unavailable.",
        })
    try:
        results = await service.search(
            payload.query.strip(), payload.limit, payload.language,
            include_owned=True, include_external=False,
        )
    except Exception as exc:
        # Do not expose provider, database, or infrastructure details to a wearable client.
        raise HTTPException(status_code=503, detail={
            "code": "search_temporarily_unavailable",
            "message": "Search could not be completed. Please try again.",
        }) from exc

    items = []
    for result in results[:payload.limit]:
        items.append({
            "id": result.source_id,
            "title": result.title[:160],
            "snippet": (result.snippet or "")[:320],
            "source": {
                "type": result.source_type,
                "provider": result.provider,
                "url": result.canonical_url,
            },
            "retrieved_at": result.fetched_at.isoformat(),
            "published_at": result.published_at.isoformat() if result.published_at else None,
            "language": result.language,
        })
    return {
        "product": "ORIOM7",
        "experience": "wearable_search",
        "status": "completed",
        "query": payload.query.strip(),
        "result_count": len(items),
        "results": items,
        "actions_enabled": False,
        "notice": "Search results are informational. Verify operational and financial status with its authoritative service.",
    }
