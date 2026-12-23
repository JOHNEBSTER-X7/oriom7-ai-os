"""Tenant-audited patent application search through the USPTO Open Data Portal."""
from __future__ import annotations

import json
import os
from typing import Any
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from accessibility import authenticated_subject
from public_data_sources import _member

router = APIRouter(prefix="/v1/patent-intelligence", tags=["Patent & IP Intelligence"])
USPTO_BASE_URL = "https://api.uspto.gov/api/v1/patent/applications"
USPTO_SEARCH_URL = f"{USPTO_BASE_URL}/search"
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


async def _get_uspto_application(application_number: str, resource: str | None = None) -> tuple[Any, str]:
    api_key = os.getenv("USPTO_ODP_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail={"code": "uspto_api_key_not_configured"})
    encoded_number = quote(application_number, safe="")
    suffix = f"/{resource}" if resource else ""
    url = f"{USPTO_BASE_URL}/{encoded_number}{suffix}"
    try:
        async with httpx.AsyncClient(
            timeout=TIMEOUT,
            follow_redirects=False,
            headers={"X-API-KEY": api_key, "User-Agent": "ORIOM7-PatentIntelligence/1.0"},
        ) as client:
            response = await client.get(url)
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
    return data, url


async def _audit_patent_query(pool, org_id: str, subject: str, query_type: str,
                              parameters: dict[str, Any], data: Any, source_url: str) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """INSERT INTO oriom7_public_data_queries
               (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
               VALUES($1::uuid,$2,'uspto',$3,$4::jsonb,$5::jsonb,$6,$7)""",
            org_id, subject, query_type, json.dumps(parameters),
            json.dumps({"source": "USPTO Open Data Portal"}), _result_count(data), source_url,
        )


def _application_number(value: str) -> str:
    if not value or len(value) > 40 or not all(ch.isalnum() or ch in "-." for ch in value):
        raise HTTPException(status_code=422, detail={"code": "invalid_application_number"})
    return value


def _extract_bag(data: Any, key: str) -> list[dict[str, Any]]:
    if not isinstance(data, dict):
        return []
    bag = data.get("patentFileWrapperDataBag", [])
    if not isinstance(bag, list):
        return []
    output = []
    for record in bag:
        if isinstance(record, dict):
            value = record.get(key)
            if isinstance(value, list):
                output.extend(item for item in value if isinstance(item, dict))
            elif isinstance(value, dict):
                output.append(value)
    return output


def _walk_named_values(value: Any, fragments: tuple[str, ...]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            key_norm = str(key).lower().replace("_", "").replace("-", "")
            if any(fragment in key_norm for fragment in fragments):
                if isinstance(child, dict):
                    found.append(child)
                elif isinstance(child, list):
                    found.extend(item for item in child if isinstance(item, dict))
            found.extend(_walk_named_values(child, fragments))
    elif isinstance(value, list):
        for child in value:
            found.extend(_walk_named_values(child, fragments))
    return found


def _unique_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    output: list[dict[str, Any]] = []
    for record in records:
        marker = json.dumps(record, sort_keys=True, default=str)
        if marker not in seen:
            seen.add(marker)
            output.append(record)
    return output


def _classification_profile(data: Any) -> dict[str, list[dict[str, Any]]]:
    cpc = _unique_records(_walk_named_values(data, ("cpcclassification", "cpcclassifications", "cpc")))
    ipc = _unique_records(_walk_named_values(data, ("ipcclassification", "ipcclassifications", "internationalclassification")))
    return {"cpc": cpc, "ipc": ipc}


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
    await _audit_patent_query(pool, org_id, subject, "patent_application_search", safe_parameters, data, source_url)
    return {
        "provider": "uspto_odp",
        "query": payload.query,
        "source_url": source_url,
        "results": data,
        "warning": "Search results are discovery evidence, not legal advice, patent validity opinions, ownership verification or freedom-to-operate clearance. Confirm records and legal status in official registers.",
    }


@router.get("/organisations/{org_id}/applications/{application_number}")
async def get_patent_application(
    org_id: str,
    application_number: str,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject)
    application_number = _application_number(application_number)
    data, source_url = await _get_uspto_application(application_number)
    await _audit_patent_query(pool, org_id, subject, "patent_application_detail",
                              {"application_number": application_number}, data, source_url)
    return {
        "provider": "uspto_odp",
        "application_number": application_number,
        "source_url": source_url,
        "results": data,
        "warning": "Bibliographic application data is not a legal status opinion or proof of current ownership.",
    }


@router.get("/organisations/{org_id}/applications/{application_number}/assignments")
async def get_patent_assignments(
    org_id: str,
    application_number: str,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject)
    application_number = _application_number(application_number)
    data, source_url = await _get_uspto_application(application_number, "assignment")
    assignments = _extract_bag(data, "assignmentBag")
    await _audit_patent_query(pool, org_id, subject, "patent_assignment_history",
                              {"application_number": application_number}, data, source_url)
    return {
        "provider": "uspto_odp",
        "application_number": application_number,
        "source_url": source_url,
        "assignments": assignments,
        "raw_response": data,
        "warning": "Assignment records are recorded transactions, not a guaranteed current chain-of-title opinion. Review execution, recordation, corrective documents and subsequent transfers.",
    }


@router.get("/organisations/{org_id}/applications/{application_number}/family")
async def get_patent_family(
    org_id: str,
    application_number: str,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject)
    application_number = _application_number(application_number)
    continuity, continuity_url = await _get_uspto_application(application_number, "continuity")
    foreign_priority, priority_url = await _get_uspto_application(application_number, "foreign-priority")
    parents = _unique_records(_walk_named_values(continuity, ("parentcontinuity",)))
    children = _unique_records(_walk_named_values(continuity, ("childcontinuity",)))
    priorities = _unique_records(_walk_named_values(foreign_priority, ("foreignpriority",)))
    await _audit_patent_query(
        pool, org_id, subject, "patent_family_continuity",
        {"application_number": application_number}, 
        {"continuity": continuity, "foreign_priority": foreign_priority},
        continuity_url + " | " + priority_url,
    )
    return {
        "provider": "uspto_odp",
        "application_number": application_number,
        "family_scope": "USPTO domestic continuity and recorded foreign-priority relationships; not a complete worldwide patent family",
        "parent_continuity_records": parents,
        "child_continuity_records": children,
        "foreign_priority_records": priorities,
        "raw_continuity_response": continuity,
        "raw_foreign_priority_response": foreign_priority,
        "source_urls": [continuity_url, priority_url],
        "warning": "Continuity and priority links are sourced register relationships. They do not establish that every related application is active, granted, in force, commonly owned or legally equivalent across jurisdictions.",
    }


@router.get("/organisations/{org_id}/applications/{application_number}/technology-profile")
async def get_patent_technology_profile(
    org_id: str,
    application_number: str,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject)
    application_number = _application_number(application_number)
    data, source_url = await _get_uspto_application(application_number)
    profile = _classification_profile(data)
    await _audit_patent_query(
        pool, org_id, subject, "patent_technology_classification",
        {"application_number": application_number}, data, source_url,
    )
    return {
        "provider": "uspto_odp",
        "application_number": application_number,
        "classification_sources": profile,
        "source_url": source_url,
        "warning": "Classifications are reproduced from the retrieved record. Missing classification data is not evidence that an application lacks a technology classification.",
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
