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



class PatentRelationshipCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subject_type: str = Field(pattern="^(patent|company|institution|technology)$")
    subject_identifier: str = Field(min_length=1, max_length=240)
    subject_label: str | None = Field(default=None, max_length=240)
    relationship_type: str = Field(pattern="^(cites|cited_by|priority_of|continuation_of|assigned_to|owned_by_reported|developed_by|commercialised_by|related_technology|licensed_to)$")
    object_type: str = Field(pattern="^(patent|company|institution|technology)$")
    object_identifier: str = Field(min_length=1, max_length=240)
    object_label: str | None = Field(default=None, max_length=240)
    jurisdiction: str | None = Field(default=None, max_length=120)
    source_provider: str = Field(default="user_supplied", pattern="^(user_supplied|uspto_odp|epo_ops|wipo|institution|company_registry|other)$")
    source_url: str | None = Field(default=None, max_length=2000)
    evidence_status: str = Field(default="unverified", pattern="^(unverified|source_recorded|independently_reviewed|rights_holder_confirmed)$")
    notes: str | None = Field(default=None, max_length=4000)
    metadata: dict[str, Any] = Field(default_factory=dict)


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



@router.post("/organisations/{org_id}/relationship-edges", status_code=201)
async def create_patent_relationship_edge(
    org_id: str,
    payload: PatentRelationshipCreateRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    if payload.subject_type == payload.object_type and payload.subject_identifier == payload.object_identifier:
        raise HTTPException(422, detail={"code": "self_relationship_not_allowed"})
    if payload.source_url and not payload.source_url.startswith(("https://", "http://")):
        raise HTTPException(422, detail={"code": "source_url_must_be_http_or_https"})
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO oriom7_patent_relationship_edges
               (org_id,created_by,subject_type,subject_identifier,subject_label,relationship_type,
                object_type,object_identifier,object_label,jurisdiction,source_provider,source_url,
                evidence_status,notes,metadata)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15::jsonb)
               ON CONFLICT(org_id,subject_type,subject_identifier,relationship_type,object_type,object_identifier)
               DO UPDATE SET subject_label=EXCLUDED.subject_label,object_label=EXCLUDED.object_label,
                 jurisdiction=EXCLUDED.jurisdiction,source_provider=EXCLUDED.source_provider,
                 source_url=EXCLUDED.source_url,evidence_status=EXCLUDED.evidence_status,
                 notes=EXCLUDED.notes,metadata=EXCLUDED.metadata
               RETURNING edge_id::text,subject_type,subject_identifier,relationship_type,
                         object_type,object_identifier,source_provider,evidence_status,created_at""",
            org_id, subject, payload.subject_type, payload.subject_identifier, payload.subject_label,
            payload.relationship_type, payload.object_type, payload.object_identifier,
            payload.object_label, payload.jurisdiction, payload.source_provider, payload.source_url,
            payload.evidence_status, payload.notes, json.dumps(payload.metadata))
    return {**dict(row), "warning": "Relationship is an evidence record, not a legal conclusion. Confirm citations, title, ownership and commercial rights against authoritative records."}


@router.get("/organisations/{org_id}/relationship-graph")
async def get_patent_relationship_graph(
    org_id: str,
    request: Request,
    node_type: str | None = Query(default=None, pattern="^(patent|company|institution|technology)$"),
    node_identifier: str | None = Query(default=None, min_length=1, max_length=240),
    relationship_type: str | None = Query(default=None, pattern="^(cites|cited_by|priority_of|continuation_of|assigned_to|owned_by_reported|developed_by|commercialised_by|related_technology|licensed_to)$"),
    evidence_status: str | None = Query(default=None, pattern="^(unverified|source_recorded|independently_reviewed|rights_holder_confirmed)$"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT edge_id::text,subject_type,subject_identifier,subject_label,relationship_type,
                      object_type,object_identifier,object_label,jurisdiction,source_provider,source_url,
                      evidence_status,observed_at,notes,metadata,created_at
               FROM oriom7_patent_relationship_edges
               WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR subject_type=$2 OR object_type=$2)
                 AND ($3::text IS NULL OR (subject_identifier=$3 OR object_identifier=$3))
                 AND ($4::text IS NULL OR relationship_type=$4)
                 AND ($5::text IS NULL OR evidence_status=$5)
               ORDER BY created_at DESC LIMIT $6 OFFSET $7""",
            org_id, node_type, node_identifier, relationship_type, evidence_status, limit, offset)
        total = await conn.fetchval(
            """SELECT count(*) FROM oriom7_patent_relationship_edges
               WHERE org_id=$1::uuid
                 AND ($2::text IS NULL OR subject_type=$2 OR object_type=$2)
                 AND ($3::text IS NULL OR subject_identifier=$3 OR object_identifier=$3)
                 AND ($4::text IS NULL OR relationship_type=$4)
                 AND ($5::text IS NULL OR evidence_status=$5)""",
            org_id, node_type, node_identifier, relationship_type, evidence_status)
    return {
        "edges": [dict(row) for row in rows], "total": total, "limit": limit, "offset": offset,
        "warning": "Graph coverage depends on recorded source evidence. Missing edges do not prove that no relationship exists; unverified edges must not be treated as confirmed ownership, citations or licensing rights.",
    }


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


class PatentPortfolioRefreshRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    application_number: str | None = Field(default=None, min_length=3, max_length=40)


@router.post("/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-intelligence/refresh")
async def refresh_ip_asset_portfolio_intelligence(
    org_id: str, ip_asset_id: str, payload: PatentPortfolioRefreshRequest,
    request: Request, subject: str = Depends(authenticated_subject)
):
    """Fetch auditable USPTO bibliographic, assignment, family and classification evidence for a tenant IP asset."""
    pool = await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        asset = await conn.fetchrow(
            """SELECT ip_asset_id::text,asset_type,title,application_number,publication_number,
                      jurisdiction,filing_date,publication_date,grant_date,expiry_date,recorded_owner,
                      legal_status,ownership_status
               FROM oriom7_ip_assets WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid""",
            org_id,ip_asset_id)
    if not asset: raise HTTPException(404,detail={"code":"ip_asset_not_found"})
    application_number = _application_number(payload.application_number or asset["application_number"] or "")
    bibliographic, bibliographic_url = await _get_uspto_application(application_number)
    assignment_data, assignment_url = await _get_uspto_application(application_number,"assignment")
    continuity, continuity_url = await _get_uspto_application(application_number,"continuity")
    priority, priority_url = await _get_uspto_application(application_number,"foreign-priority")
    assignments = _extract_bag(assignment_data,"assignmentBag")
    family = {
        "parent_continuity_records":_unique_records(_walk_named_values(continuity,("parentcontinuity",))),
        "child_continuity_records":_unique_records(_walk_named_values(continuity,("childcontinuity",))),
        "foreign_priority_records":_unique_records(_walk_named_values(priority,("foreignpriority",))),
    }
    classifications = _classification_profile(bibliographic)
    sources = [bibliographic_url,assignment_url,continuity_url,priority_url]
    async with pool.acquire() as conn:
        async with conn.transaction():
            row = await conn.fetchrow(
                """INSERT INTO oriom7_patent_portfolio_snapshots
                   (org_id,ip_asset_id,created_by,application_number,bibliographic_data,assignment_records,
                    continuity_records,technology_classifications,source_urls)
                   VALUES($1::uuid,$2::uuid,$3,$4,$5::jsonb,$6::jsonb,$7::jsonb,$8::jsonb,$9)
                   RETURNING snapshot_id::text,retrieved_at,review_status""",
                org_id,ip_asset_id,subject,application_number,json.dumps(bibliographic,default=str),
                json.dumps(assignments,default=str),json.dumps(family,default=str),
                json.dumps(classifications,default=str),sources)
            await conn.execute(
                """INSERT INTO oriom7_public_data_queries
                   (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                   VALUES($1::uuid,$2,'uspto','patent_portfolio_intelligence',$3::jsonb,$4::jsonb,$5,$6)""",
                org_id,subject,json.dumps({"ip_asset_id":ip_asset_id,"application_number":application_number}),
                json.dumps({"assignment_records":len(assignments),"parent_links":len(family["parent_continuity_records"]),
                            "child_links":len(family["child_continuity_records"]),
                            "foreign_priorities":len(family["foreign_priority_records"])}),
                len(assignments)+sum(len(x) for x in family.values())," | ".join(sources))
    return {
        "snapshot":dict(row),"asset":dict(asset),"provider":"uspto_odp",
        "bibliographic_data":bibliographic,"assignment_records":assignments,
        "family_relationships":family,"technology_classifications":classifications,
        "source_urls":sources,
        "portfolio_signals":{
            "assignment_record_count":len(assignments),
            "parent_continuity_count":len(family["parent_continuity_records"]),
            "child_continuity_count":len(family["child_continuity_records"]),
            "foreign_priority_count":len(family["foreign_priority_records"]),
            "classification_count":sum(len(x) for x in classifications.values()),
            "asset_record_expiry_date":str(asset["expiry_date"]) if asset["expiry_date"] else None,
            "recorded_owner":asset["recorded_owner"],
            "legal_status_recorded_in_oriom7":asset["legal_status"],
            "ownership_status_recorded_in_oriom7":asset["ownership_status"]
        },
        "limitations":[
            "USPTO source coverage is limited to records returned by the USPTO Open Data Portal; this is not a worldwide patent-family or legal-event feed.",
            "Assignment records do not independently establish current chain of title or beneficial ownership.",
            "Continuity and foreign-priority relationships do not establish that related rights are active, granted or in force.",
            "Expiry dates and legal status in the local asset record have not been independently calculated or reconciled.",
            "Technology classifications are not a legal scope or freedom-to-operate assessment."
        ]
    }


@router.get("/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-intelligence")
async def list_ip_asset_portfolio_intelligence(
    org_id: str, ip_asset_id: str, request: Request,
    limit: int = Query(default=10,ge=1,le=50),
    subject: str = Depends(authenticated_subject)
):
    pool = await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        exists = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM oriom7_ip_assets WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid)",
            org_id,ip_asset_id)
        if not exists: raise HTTPException(404,detail={"code":"ip_asset_not_found"})
        rows = await conn.fetch(
            """SELECT snapshot_id::text,application_number,source_urls,retrieved_at,review_status,
                      jsonb_array_length(assignment_records) AS assignment_record_count,
                      jsonb_array_length(continuity_records->'parent_continuity_records') AS parent_count,
                      jsonb_array_length(continuity_records->'child_continuity_records') AS child_count,
                      jsonb_array_length(continuity_records->'foreign_priority_records') AS foreign_priority_count
               FROM oriom7_patent_portfolio_snapshots
               WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid
               ORDER BY retrieved_at DESC LIMIT $3""",org_id,ip_asset_id,limit)
    return {"snapshots":[dict(row) for row in rows],"count":len(rows),
            "warning":"Snapshots preserve source observations. Review status is separate from official register status and legal conclusions."}
