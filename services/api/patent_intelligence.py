"""Tenant-audited patent application search through the USPTO Open Data Portal."""
from __future__ import annotations

import json
import os
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from accessibility import authenticated_subject
from public_data_sources import _member

router = APIRouter(prefix="/v1/patent-intelligence", tags=["Patent & IP Intelligence"])
USPTO_SEARCH_URL = "https://api.uspto.gov/api/v1/patent/applications/search"
TIMEOUT = 25.0
MAX_RESPONSE_BYTES = 5_000_000


class PatentSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=3, max_length=500, description="USPTO ODP query syntax; see official API syntax documentation.")
    offset: int = Field(default=0, ge=0, le=100_000)
    limit: int = Field(default=25, ge=1, le=100)


async def _search_uspto(query: str, offset: int, limit: int) -> tuple[Any, str]:
    api_key = os.getenv("USPTO_ODP_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail={"code": "uspto_api_key_not_configured"})
    body = {"q": query, "pagination": {"offset": offset, "limit": limit}}
    try:
        async with httpx.AsyncClient(
            timeout=TIMEOUT,
            follow_redirects=False,
            headers={"X-API-KEY": api_key, "User-Agent": "ORIOM7-PatentIntelligence/1.0"},
        ) as client:
            response = await client.post(USPTO_SEARCH_URL, json=body)
            response.raise_for_status()
            if len(response.content) > MAX_RESPONSE_BYTES:
                raise HTTPException(status_code=502, detail={"code": "uspto_response_too_large"})
            data = response.json()
    except HTTPException:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail={"code": "uspto_provider_unavailable", "failure_type": type(exc).__name__},
        ) from exc
    if not isinstance(data, (dict, list)):
        raise HTTPException(status_code=502, detail={"code": "uspto_unexpected_response"})
    return data, USPTO_SEARCH_URL


@router.get("/providers")
async def patent_provider_catalogue():
    return {
        "providers": [
            {
                "id": "uspto_odp",
                "name": "USPTO Open Data Portal",
                "status": "live_adapter",
                "authentication": "USPTO_ODP_API_KEY environment variable",
                "coverage": "USPTO patent application search and application records exposed by the ODP search API",
                "documentation": "https://data.uspto.gov/apis/getting-started",
            },
            {
                "id": "epo_ops",
                "name": "European Patent Office Open Patent Services",
                "status": "catalogued_adapter_pending",
                "authentication": "OAuth client credentials",
                "coverage": "Patent bibliographic, full-text and legal-event data; adapter not yet connected",
                "documentation": "https://www.epo.org/en/searching-for-patents/data/web-services/ops",
            },
            {
                "id": "wipo_patentscope",
                "name": "WIPO PATENTSCOPE",
                "status": "research_portal_not_api_adapter",
                "authentication": "WIPO account for selected functions",
                "coverage": "Published PCT applications and participating national/regional collections; no general search API adapter claimed",
                "documentation": "https://www.wipo.int/en/web/patentscope",
            },
        ],
        "status_note": "Only USPTO ODP is callable through this API. Provider catalogue entries do not imply live connectivity.",
    }


@router.post("/organisations/{org_id}/search", status_code=200)
async def search_patents(
    org_id: str,
    payload: PatentSearchRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    data, source_url = await _search_uspto(payload.query, payload.offset, payload.limit)
    safe_parameters = {"query": payload.query, "offset": payload.offset, "limit": payload.limit}
    async with pool.acquire() as conn:
        await conn.execute(
            """INSERT INTO oriom7_public_data_queries
               (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
               VALUES($1::uuid,$2,'uspto','patent_application_search',$3::jsonb,$4::jsonb,$5,$6)""",
            org_id,
            subject,
            json.dumps(safe_parameters),
            json.dumps({"source": "USPTO Open Data Portal", "offset": payload.offset, "limit": payload.limit}),
            _result_count(data),
            source_url,
        )
    return {
        "provider": "uspto_odp",
        "query": payload.query,
        "source_url": source_url,
        "results": data,
        "warning": "Search results are discovery evidence, not legal advice, patent validity opinions, ownership verification or freedom-to-operate clearance. Confirm records and legal status in official registers.",
    }


def _result_count(data: Any) -> int:
    if isinstance(data, list):
        return len(data)
    if isinstance(data, dict):
        for key in ("patentFileWrapperDataBag", "results", "content"):
            value = data.get(key)
            if isinstance(value, list):
                return len(value)
    return 0
