"""Tenant-audited patent application search through the USPTO Open Data Portal."""
from __future__ import annotations

import json
import os
from datetime import date, datetime, timezone
from typing import Any
from uuid import UUID
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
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


class ResearcherInventorComparisonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    application_number: str = Field(min_length=1, max_length=40)
    researcher_name: str = Field(min_length=2, max_length=240)
    openalex_author_id: str | None = Field(default=None, max_length=160)
    orcid: str | None = Field(default=None, pattern=r"^(\\d{4}-){3}\\d{3}[\\dX]$", max_length=19)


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


def _extract_inventor_candidates(data: Any) -> list[dict[str, Any]]:
    """Extract provider-labelled inventor records without asserting identity or legal inventorship."""
    records = _unique_records(_walk_named_values(data, ("inventor", "inventors")))
    output: list[dict[str, Any]] = []
    for record in records:
        output.append({
            "source_record": record,
            "name": record.get("inventorName") or record.get("inventor_name")
                    or record.get("name") or record.get("fullName"),
            "first_name": record.get("firstName") or record.get("first_name"),
            "last_name": record.get("lastName") or record.get("last_name"),
            "sequence": record.get("sequence") or record.get("inventorSequenceNumber"),
            "evidence_status": "provider_record_unverified",
        })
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
                "status": "live_adapter",
                "authentication": "OAuth client credentials via EPO_OPS_KEY and EPO_OPS_SECRET",
                "coverage": "EPO OPS family members and returned legal-event records for publication identifiers; adapter connected, credentials required",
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


import base64
import re
import xml.etree.ElementTree as ET


EPO_OPS_BASE = "https://ops.epo.org/3.2"
EPO_OPS_REST = f"{EPO_OPS_BASE}/rest-services"


def _normalise_docdb_publication_number(value: str) -> str:
    compact = re.sub(r"\s+", "", value.upper())
    match = re.fullmatch(r"([A-Z]{2})[.]?([0-9]{1,12})[.]?([A-Z][0-9]?)", compact)
    if not match:
        raise HTTPException(422, detail={"code":"invalid_docdb_publication_number",
            "message":"Use a publication identifier such as EP.1000000.A1 or EP1000000A1."})
    return f"{match.group(1)}.{match.group(2)}.{match.group(3)}"


async def _epo_ops_access_token() -> str:
    key = os.getenv("EPO_OPS_KEY")
    secret = os.getenv("EPO_OPS_SECRET")
    if not key or not secret:
        raise HTTPException(503,detail={"code":"epo_ops_credentials_not_configured",
            "required_environment":["EPO_OPS_KEY","EPO_OPS_SECRET"]})
    credentials = base64.b64encode(f"{key}:{secret}".encode()).decode()
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT,follow_redirects=False) as client:
            response = await client.post(
                f"{EPO_OPS_BASE}/auth/accesstoken",
                headers={"Authorization":f"Basic {credentials}","Content-Type":"application/x-www-form-urlencoded"},
                data={"grant_type":"client_credentials"})
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status in (401,403):
            raise HTTPException(502,detail={"code":"epo_ops_authentication_failed","provider_status":status}) from exc
        raise HTTPException(502,detail={"code":"epo_ops_token_service_error","provider_status":status}) from exc
    except (httpx.HTTPError,ValueError) as exc:
        raise HTTPException(502,detail={"code":"epo_ops_token_service_unavailable","failure_type":type(exc).__name__}) from exc
    token = data.get("access_token") if isinstance(data,dict) else None
    if not token: raise HTTPException(502,detail={"code":"epo_ops_token_missing"})
    return token


async def _get_epo_family_legal(publication_number: str) -> tuple[str,str]:
    docdb = _normalise_docdb_publication_number(publication_number)
    token = await _epo_ops_access_token()
    url = f"{EPO_OPS_REST}/family/publication/docdb/{quote(docdb,safe='.')}/biblio,legal"
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT,follow_redirects=False) as client:
            response = await client.get(url,headers={"Authorization":f"Bearer {token}","Accept":"application/ops+xml"})
            response.raise_for_status()
            if len(response.content)>MAX_RESPONSE_BYTES:
                raise HTTPException(502,detail={"code":"epo_ops_response_too_large"})
            return response.text,url
    except HTTPException: raise
    except httpx.HTTPStatusError as exc:
        status=exc.response.status_code
        code="epo_ops_quota_or_rate_limit" if status in (403,429) else "epo_ops_record_not_found" if status==404 else "epo_ops_provider_error"
        raise HTTPException(502,detail={"code":code,"provider_status":status}) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(502,detail={"code":"epo_ops_provider_unavailable","failure_type":type(exc).__name__}) from exc


def _parse_epo_family_legal(xml_text: str) -> tuple[list[dict[str,str]],list[dict[str,str]]]:
    try: root=ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise HTTPException(502,detail={"code":"epo_ops_invalid_xml"}) from exc
    family=[]
    legal=[]
    for member in root.iter():
        if member.tag.split("}")[-1] != "family-member": continue
        member_data={}
        for doc in member.iter():
            if doc.tag.split("}")[-1] == "document-id":
                fields={child.tag.split("}")[-1]:(child.text or "").strip() for child in list(doc)}
                if fields.get("country") and fields.get("doc-number"):
                    member_data.update({k:v for k,v in fields.items() if k in ("country","doc-number","kind","date")})
        if member_data: family.append(member_data)
        for event in member.iter():
            if event.tag.split("}")[-1] == "legal":
                legal.append({str(k):str(v) for k,v in event.attrib.items()} |
                    {"text":" ".join("".join(event.itertext()).split())[:2000]})
    return _unique_records(family),_unique_records(legal)


@router.post("/organisations/{org_id}/ip-assets/{ip_asset_id}/epo-ops/refresh")
async def refresh_epo_ops_patent_family_and_legal_events(
    org_id: str,ip_asset_id: str,request: Request,
    publication_number: str | None = Query(default=None,min_length=5,max_length=40),
    subject: str = Depends(authenticated_subject)
):
    pool=await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        asset=await conn.fetchrow(
            """SELECT ip_asset_id::text,title,publication_number,application_number,jurisdiction,
                      legal_status,ownership_status
               FROM oriom7_ip_assets WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid""",
            org_id,ip_asset_id)
    if not asset: raise HTTPException(404,detail={"code":"ip_asset_not_found"})
    requested=publication_number or asset["publication_number"]
    if not requested: raise HTTPException(422,detail={"code":"publication_number_required"})
    docdb=_normalise_docdb_publication_number(requested)
    xml_text,source_url=await _get_epo_family_legal(docdb)
    family_members,legal_events=_parse_epo_family_legal(xml_text)
    async with pool.acquire() as conn:
        async with conn.transaction():
            row=await conn.fetchrow(
                """INSERT INTO oriom7_patent_portfolio_snapshots
                   (org_id,ip_asset_id,created_by,provider,application_number,bibliographic_data,
                    assignment_records,continuity_records,technology_classifications,source_urls,
                    legal_event_records,family_members)
                   VALUES($1::uuid,$2::uuid,$3,'epo_ops',$4,$5::jsonb,'[]'::jsonb,$6::jsonb,
                          '{}'::jsonb,$7,$8::jsonb,$9::jsonb)
                   RETURNING snapshot_id::text,retrieved_at,review_status""",
                org_id,ip_asset_id,subject,docdb,json.dumps({"source":"EPO OPS family/publication biblio,legal",
                    "asset_title":asset["title"],"raw_xml":xml_text},default=str),
                json.dumps({"scope":"EPO OPS family response","member_count":len(family_members)}),
                [source_url],json.dumps(legal_events),json.dumps(family_members))
            await conn.execute(
                """INSERT INTO oriom7_public_data_queries
                   (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                   VALUES($1::uuid,$2,'epo_ops','patent_family_legal_events',$3::jsonb,$4::jsonb,$5,$6)""",
                org_id,subject,json.dumps({"ip_asset_id":ip_asset_id,"publication_number":docdb}),
                json.dumps({"family_member_count":len(family_members),"legal_event_count":len(legal_events)}),
                len(family_members)+len(legal_events),source_url)
    return {"snapshot":dict(row),"provider":"epo_ops","publication_number":docdb,
        "family_members":family_members,"legal_events":legal_events,"source_url":source_url,
        "signals":{"family_member_count":len(family_members),"legal_event_count":len(legal_events)},
        "limitations":[
            "Coverage is limited to family members and legal-event records returned by EPO OPS for this publication identifier.",
            "EPO OPS data does not guarantee complete, current or legally conclusive status in every national register.",
            "A family relationship does not establish common ownership, enforceability, validity or freedom to operate.",
            "Legal events require interpretation against the relevant national register and underlying documents."
        ]}


@router.get("/organisations/{org_id}/providers")
async def patent_intelligence_provider_status(org_id: str,request: Request,
    subject: str = Depends(authenticated_subject)):
    await _member(request,org_id,subject,False)
    return {"providers":[
        {"id":"uspto_odp","status":"live_adapter","credentials_configured":bool(os.getenv("USPTO_ODP_API_KEY"))},
        {"id":"epo_ops","status":"live_adapter","credentials_configured":bool(os.getenv("EPO_OPS_KEY") and os.getenv("EPO_OPS_SECRET")),
         "documentation":"https://www.epo.org/en/searching-for-patents/data/web-services/ops"},
        {"id":"wipo_patentscope","status":"portal_only_no_general_public_search_api_adapter",
         "documentation":"https://www.wipo.int/en/web/patentscope"}
    ],"note":"Provider availability depends on credentials, subscription/usage terms, jurisdictional coverage and upstream service availability."}


class PatentMonitorWatchCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: str = Field(pattern="^(uspto_odp|epo_ops)$")
    cadence_hours: int = Field(default=168,ge=24,le=2160)


def _decode_json_column(value):\n    if isinstance(value,str):\n        try: return json.loads(value)\n        except ValueError: return value\n    return value\n\n\nasync def _insert_monitor_event(conn,org_id,watch_id,ip_asset_id,provider,event_type,severity,summary,previous,current,source_url):
    return await conn.fetchrow(
        """INSERT INTO oriom7_patent_monitor_events
           (org_id,watch_id,ip_asset_id,provider,event_type,severity,summary,previous_value,current_value,source_url)
           VALUES($1::uuid,$2::uuid,$3::uuid,$4,$5,$6,$7,$8::jsonb,$9::jsonb,$10)
           RETURNING event_id::text,event_type,severity,summary,detected_at""",
        org_id,watch_id,ip_asset_id,provider,event_type,severity,summary,
        json.dumps(previous,default=str),json.dumps(current,default=str),source_url)


@router.post("/organisations/{org_id}/monitor-watches",status_code=201)
async def create_patent_monitor_watch(org_id:str,payload:PatentMonitorWatchCreateRequest,
    request:Request,ip_asset_id:UUID=Query(...),subject:str=Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        asset=await conn.fetchrow(
            """SELECT application_number,publication_number FROM oriom7_ip_assets
               WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid""",org_id,str(ip_asset_id))
        if not asset: raise HTTPException(404,detail={"code":"ip_asset_not_found"})
        identifier=asset["application_number"] if payload.provider=="uspto_odp" else asset["publication_number"]
        if not identifier:
            raise HTTPException(422,detail={"code":"provider_identifier_required",
                "required_field":"application_number" if payload.provider=="uspto_odp" else "publication_number"})
        row=await conn.fetchrow(
            """INSERT INTO oriom7_patent_monitor_watches
               (org_id,ip_asset_id,created_by,provider,cadence_hours)
               VALUES($1::uuid,$2::uuid,$3,$4,$5)
               ON CONFLICT(org_id,ip_asset_id,provider) DO UPDATE SET
                 cadence_hours=EXCLUDED.cadence_hours,status='active',
                 next_check_at=LEAST(oriom7_patent_monitor_watches.next_check_at,NOW()),
                 updated_at=NOW()
               RETURNING watch_id::text,ip_asset_id::text,provider,cadence_hours,status,last_checked_at,next_check_at""",
            org_id,str(ip_asset_id),subject,payload.provider,payload.cadence_hours)
    return {"watch":dict(row),"note":"Watch is configured but does not run until a scheduler or an authorised check request invokes it."}


@router.get("/organisations/{org_id}/monitor-watches")
async def list_patent_monitor_watches(org_id:str,request:Request,
    subject:str=Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        rows=await conn.fetch(
            """SELECT w.watch_id::text,w.ip_asset_id::text,a.title,w.provider,w.cadence_hours,w.status,
                      w.last_checked_at,w.next_check_at
               FROM oriom7_patent_monitor_watches w JOIN oriom7_ip_assets a
                 ON a.ip_asset_id=w.ip_asset_id AND a.org_id=w.org_id
               WHERE w.org_id=$1::uuid ORDER BY w.next_check_at""",org_id)
    return {"watches":[dict(x) for x in rows],"count":len(rows)}


@router.post("/organisations/{org_id}/monitor-watches/{watch_id}/check")
async def check_patent_monitor_watch(org_id:str,watch_id:UUID,request:Request,
    subject:str=Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        watch=await conn.fetchrow(
            """SELECT w.watch_id::text,w.ip_asset_id::text,w.provider,w.cadence_hours,
                      a.application_number,a.publication_number,a.title
               FROM oriom7_patent_monitor_watches w JOIN oriom7_ip_assets a
                 ON a.ip_asset_id=w.ip_asset_id AND a.org_id=w.org_id
               WHERE w.org_id=$1::uuid AND w.watch_id=$2::uuid AND w.status='active'""",
            org_id,str(watch_id))
        if not watch: raise HTTPException(404,detail={"code":"active_monitor_watch_not_found"})
        previous=await conn.fetchrow(
            """SELECT assignment_records,continuity_records,legal_event_records,family_members,source_urls
               FROM oriom7_patent_portfolio_snapshots
               WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid AND provider=$3
               ORDER BY retrieved_at DESC LIMIT 1""",org_id,watch["ip_asset_id"],watch["provider"])
    try:
        if watch["provider"]=="epo_ops":
            if not watch["publication_number"]: raise HTTPException(422,detail={"code":"publication_number_required"})
            docdb=_normalise_docdb_publication_number(watch["publication_number"])
            raw,source_url=await _get_epo_family_legal(docdb)
            family,legal=_parse_epo_family_legal(raw)
            assignment=[]
            continuity={"scope":"epo_ops_family"}
            classification={}
            bibliographic={"publication_number":docdb}
        else:
            app=_application_number(watch["application_number"] or "")
            bibliographic,source_url=await _get_uspto_application(app)
            assignment_data,assignment_url=await _get_uspto_application(app,"assignment")
            continuity_data,continuity_url=await _get_uspto_application(app,"continuity")
            priority_data,priority_url=await _get_uspto_application(app,"foreign-priority")
            assignment=_extract_bag(assignment_data,"assignmentBag")
            family={"parent_continuity_records":_unique_records(_walk_named_values(continuity_data,("parentcontinuity",))),
                    "child_continuity_records":_unique_records(_walk_named_values(continuity_data,("childcontinuity",))),
                    "foreign_priority_records":_unique_records(_walk_named_values(priority_data,("foreignpriority",)))}
            legal=[]
            continuity=family
            classification=_classification_profile(bibliographic)
            source_url=" | ".join([source_url,assignment_url,continuity_url,priority_url])
        source_urls=[source_url]
        async with pool.acquire() as conn:
            async with conn.transaction():
                snapshot=await conn.fetchrow(
                    """INSERT INTO oriom7_patent_portfolio_snapshots
                       (org_id,ip_asset_id,created_by,provider,application_number,bibliographic_data,
                        assignment_records,continuity_records,technology_classifications,source_urls,
                        legal_event_records,family_members)
                       VALUES($1::uuid,$2::uuid,$3,$4,$5,$6::jsonb,$7::jsonb,$8::jsonb,$9::jsonb,$10,$11::jsonb,$12::jsonb)
                       RETURNING snapshot_id::text,retrieved_at""",
                    org_id,watch["ip_asset_id"],subject,watch["provider"],
                    watch["application_number"] or watch["publication_number"],json.dumps(bibliographic,default=str),
                    json.dumps(assignment,default=str),json.dumps(continuity,default=str),
                    json.dumps(classification,default=str),source_urls,json.dumps(legal,default=str),
                    json.dumps(family if watch["provider"]=="epo_ops" else [item for group in family.values() for item in group],default=str))
                detected=[]
                if previous is None:
                    detected.append(await _insert_monitor_event(conn,org_id,watch_id,watch["ip_asset_id"],watch["provider"],
                        "baseline_created","info","Initial source baseline captured",None,
                        {"snapshot_id":snapshot["snapshot_id"]},source_url))
                else:
                    old_family=_decode_json_column(previous["family_members"]) or []
                    new_family=family if watch["provider"]=="epo_ops" else [
                        item for group in family.values() for item in group]
                    added=[x for x in new_family if x not in old_family]
                    removed=[x for x in old_family if x not in new_family]
                    if added:
                        detected.append(await _insert_monitor_event(conn,org_id,watch_id,watch["ip_asset_id"],watch["provider"],
                            "family_members_added","medium","New patent family members detected",old_family,added,source_url))
                    if removed:
                        detected.append(await _insert_monitor_event(conn,org_id,watch_id,watch["ip_asset_id"],watch["provider"],
                            "family_members_removed","medium","Previously observed family members absent from latest provider response",old_family,removed,source_url))
                    old_legal=_decode_json_column(previous["legal_event_records"]) or []
                    new_legal=[x for x in legal if x not in old_legal]
                    if new_legal:
                        detected.append(await _insert_monitor_event(conn,org_id,watch_id,watch["ip_asset_id"],watch["provider"],
                            "legal_event_added","high","New patent legal-event records detected",old_legal,new_legal,source_url))
                    old_assign=_decode_json_column(previous["assignment_records"]) or []
                    if assignment!=old_assign:
                        detected.append(await _insert_monitor_event(conn,org_id,watch_id,watch["ip_asset_id"],watch["provider"],
                            "assignment_records_changed","high","Recorded assignment evidence changed",old_assign,assignment,source_url))
                await conn.execute(
                    """UPDATE oriom7_patent_monitor_watches SET last_checked_at=NOW(),
                       next_check_at=NOW()+cadence_hours*INTERVAL '1 hour',last_snapshot_id=$3::uuid,
                       updated_at=NOW() WHERE org_id=$1::uuid AND watch_id=$2::uuid""",
                    org_id,str(watch_id),snapshot["snapshot_id"])
        return {"watch_id":str(watch_id),"snapshot":dict(snapshot),"events":[dict(x) for x in detected],
            "event_count":len(detected),"source_url":source_url,
            "note":"Changes are source-record differences, not legal determinations. Family removals may reflect provider coverage changes."}
    except Exception as exc:
        async with pool.acquire() as conn:
            await _insert_monitor_event(conn,org_id,watch_id,watch["ip_asset_id"],watch["provider"],
                "provider_check_failed","medium","Patent monitoring check failed",None,
                {"error_code":getattr(exc,"detail",{}).get("code","provider_error") if isinstance(getattr(exc,"detail",None),dict) else "provider_error"},None)
        raise


@router.get("/organisations/{org_id}/monitor-events")
async def list_patent_monitor_events(org_id:str,request:Request,
    unacknowledged_only:bool=Query(default=False),limit:int=Query(default=100,ge=1,le=500),
    subject:str=Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        rows=await conn.fetch(
            """SELECT event_id::text,watch_id::text,ip_asset_id::text,provider,event_type,severity,
                      summary,previous_value,current_value,source_url,detected_at,acknowledged_at
               FROM oriom7_patent_monitor_events WHERE org_id=$1::uuid
                 AND ($2::boolean=false OR acknowledged_at IS NULL)
               ORDER BY detected_at DESC LIMIT $3""",org_id,unacknowledged_only,limit)
    return {"events":[dict(x) for x in rows],"count":len(rows)}


@router.patch("/organisations/{org_id}/monitor-events/{event_id}/acknowledge")
async def acknowledge_patent_monitor_event(org_id:str,event_id:UUID,request:Request,
    subject:str=Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        row=await conn.fetchrow(
            """UPDATE oriom7_patent_monitor_events SET acknowledged_at=NOW(),acknowledged_by=$3
               WHERE org_id=$1::uuid AND event_id=$2::uuid AND acknowledged_at IS NULL
               RETURNING event_id::text,acknowledged_at,acknowledged_by""",org_id,str(event_id),subject)
    if not row: raise HTTPException(404,detail={"code":"unacknowledged_monitor_event_not_found"})
    return {"event":dict(row)}


def _assessment_band(score: int, thresholds: tuple[int,int,int]) -> str:
    if score < thresholds[0]: return "low"
    if score < thresholds[1]: return "moderate" if thresholds==(25,50,75) else "developing"
    if score < thresholds[2]: return "high" if thresholds==(25,50,75) else "promising"
    return "critical" if thresholds==(25,50,75) else "high"


def _patent_portfolio_assessment(asset: dict, latest_snapshot: dict | None,
                                 event_counts: dict, valuation_count: int, today: date | None = None) -> dict:
    today=today or date.today()
    legal=str(asset.get("legal_status") or "unverified")
    ownership=str(asset.get("ownership_status") or "unverified")
    expiry=asset.get("expiry_date")
    if isinstance(expiry,datetime): expiry=expiry.date()
    elif isinstance(expiry,str):
        try: expiry=date.fromisoformat(expiry[:10])
        except ValueError: expiry=None
    days_to_expiry=(expiry-today).days if expiry else None
    legal_risk=0 if legal=="granted" else 20 if legal=="pending" else 35 if legal=="unverified" else 55 if legal in ("disputed","lapsed","expired","withdrawn") else 25
    ownership_risk=0 if ownership=="independently_verified" else 12 if ownership=="documents_reviewed" else 25 if ownership=="reported" else 40 if ownership=="disputed" else 30
    expiry_risk=0 if days_to_expiry is None else 10 if days_to_expiry>730 else 25 if days_to_expiry>365 else 45 if days_to_expiry>180 else 65 if days_to_expiry>90 else 85 if days_to_expiry>0 else 100
    evidence_risk=35
    if latest_snapshot:
        evidence_risk=5 if latest_snapshot.get("review_status")=="reviewed" else 18 if latest_snapshot.get("review_status")=="unreviewed" else 45
    monitor_risk=min(100,int(event_counts.get("high",0))*15+int(event_counts.get("medium",0))*7+int(event_counts.get("critical",0))*30)
    components={"legal_status_risk":legal_risk,"ownership_evidence_risk":ownership_risk,
        "expiry_proximity_risk":expiry_risk,"evidence_review_risk":evidence_risk,
        "monitor_event_risk":monitor_risk}
    risk=round(legal_risk*.25+ownership_risk*.25+expiry_risk*.20+evidence_risk*.15+monitor_risk*.15)
    risk=max(0,min(100,risk))
    readiness_components={
        "legal_status":25 if legal=="granted" else 12 if legal=="pending" else 0,
        "ownership":25 if ownership=="independently_verified" else 15 if ownership=="documents_reviewed" else 5 if ownership=="reported" else 0,
        "technical_evidence":20 if latest_snapshot else 0,
        "commercial_valuation":15 if valuation_count else 0,
        "portfolio_metadata":15 if asset.get("technology_keywords") and asset.get("jurisdiction") else 5 if asset.get("technology_keywords") or asset.get("jurisdiction") else 0
    }
    readiness=sum(readiness_components.values())
    sufficient=bool(latest_snapshot or asset.get("source_url") or asset.get("application_number") or asset.get("publication_number"))
    risk_band="insufficient_evidence" if not sufficient else "low" if risk<25 else "moderate" if risk<50 else "high" if risk<75 else "critical"
    readiness_band="insufficient_evidence" if not sufficient else "low" if readiness<25 else "developing" if readiness<50 else "promising" if readiness<75 else "high"
    return {"risk_score":risk,"risk_band":risk_band,"commercial_readiness_score":readiness,
        "commercial_readiness_band":readiness_band,"component_scores":{"risk":components,"commercial_readiness":readiness_components},
        "evidence_summary":{"legal_status_recorded":legal,"ownership_status_recorded":ownership,
            "days_to_recorded_expiry":days_to_expiry,"latest_snapshot_at":str(latest_snapshot.get("retrieved_at")) if latest_snapshot else None,
            "latest_snapshot_provider":latest_snapshot.get("provider") if latest_snapshot else None,
            "monitor_events_by_severity":event_counts,"valuation_scenarios":valuation_count},
        "limitations":[
            "Scores are deterministic screening indicators, not legal opinions, patent validity findings, freedom-to-operate analysis or investment recommendations.",
            "Legal and ownership inputs are taken from the tenant's IP asset record and are not independently verified by this assessment.",
            "An absent expiry date is treated as unknown, not as proof of long remaining term.",
            "Monitoring events represent source-record differences and may require national-register confirmation.",
            "Commercial readiness is a documentation/completeness proxy, not evidence of market demand, revenue or licensing willingness."
        ]}


@router.post("/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-assessment")
async def assess_patent_portfolio_asset(org_id:str,ip_asset_id:UUID,request:Request,
    subject:str=Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,True)
    async with pool.acquire() as conn:
        asset=await conn.fetchrow(
            """SELECT ip_asset_id::text,title,asset_type,jurisdiction,application_number,publication_number,
                      expiry_date,recorded_owner,technology_keywords,source_url,legal_status,ownership_status
               FROM oriom7_ip_assets WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid""",org_id,str(ip_asset_id))
        if not asset: raise HTTPException(404,detail={"code":"ip_asset_not_found"})
        latest=await conn.fetchrow(
            """SELECT provider,review_status,retrieved_at FROM oriom7_patent_portfolio_snapshots
               WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid ORDER BY retrieved_at DESC LIMIT 1""",
            org_id,str(ip_asset_id))
        events=await conn.fetch(
            """SELECT severity,count(*)::int AS count FROM oriom7_patent_monitor_events
               WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid AND detected_at>NOW()-INTERVAL '365 days'
               GROUP BY severity""",org_id,str(ip_asset_id))
        valuations=await conn.fetchval(
            "SELECT count(*) FROM oriom7_ip_valuation_scenarios WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid",
            org_id,str(ip_asset_id))
        event_counts={row["severity"]:row["count"] for row in events}
        assessment=_patent_portfolio_assessment(dict(asset),dict(latest) if latest else None,event_counts,int(valuations or 0))
        row=await conn.fetchrow(
            """INSERT INTO oriom7_patent_portfolio_assessments
               (org_id,ip_asset_id,created_by,risk_score,risk_band,commercial_readiness_score,
                commercial_readiness_band,component_scores,evidence_summary,limitations)
               VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8::jsonb,$9::jsonb,$10)
               RETURNING assessment_id::text,assessed_at,assessment_version""",
            org_id,str(ip_asset_id),subject,assessment["risk_score"],assessment["risk_band"],
            assessment["commercial_readiness_score"],assessment["commercial_readiness_band"],
            json.dumps(assessment["component_scores"]),json.dumps(assessment["evidence_summary"],default=str),
            assessment["limitations"])
    return {"assessment":dict(row),"asset":{"ip_asset_id":asset["ip_asset_id"],"title":asset["title"]},**assessment}


@router.get("/organisations/{org_id}/portfolio-assessments")
async def get_patent_portfolio_assessments(org_id:str,request:Request,
    limit:int=Query(default=100,ge=1,le=500),subject:str=Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        rows=await conn.fetch(
            """SELECT DISTINCT ON (a.ip_asset_id) a.assessment_id::text,a.ip_asset_id::text,
                      i.title,a.risk_score,a.risk_band,a.commercial_readiness_score,
                      a.commercial_readiness_band,a.assessed_at,a.component_scores,a.evidence_summary
               FROM oriom7_patent_portfolio_assessments a JOIN oriom7_ip_assets i
                 ON i.ip_asset_id=a.ip_asset_id AND i.org_id=a.org_id
               WHERE a.org_id=$1::uuid ORDER BY a.ip_asset_id,a.assessed_at DESC LIMIT $2""",org_id,limit)
    items=[dict(row) for row in rows]
    return {"assessments":items,"count":len(items),
        "portfolio_summary":{"asset_count":len(items),
            "average_risk_score":round(sum(x["risk_score"] for x in items)/len(items),1) if items else None,
            "average_commercial_readiness_score":round(sum(x["commercial_readiness_score"] for x in items)/len(items),1) if items else None,
            "risk_bands":{band:sum(1 for x in items if x["risk_band"]==band) for band in ("low","moderate","high","critical","insufficient_evidence")}},
        "warning":"Only assets with saved assessments are included; scores are screening indicators and do not establish legal status or commercial value."}


@router.get("/organisations/{org_id}/ip-assets/{ip_asset_id}/portfolio-assessments")
async def list_patent_portfolio_asset_assessments(org_id:str,ip_asset_id:UUID,request:Request,
    limit:int=Query(default=20,ge=1,le=100),subject:str=Depends(authenticated_subject)):
    pool=await _member(request,org_id,subject,False)
    async with pool.acquire() as conn:
        exists=await conn.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_ip_assets WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid)",org_id,str(ip_asset_id))
        if not exists: raise HTTPException(404,detail={"code":"ip_asset_not_found"})
        rows=await conn.fetch(
            """SELECT assessment_id::text,risk_score,risk_band,commercial_readiness_score,
                      commercial_readiness_band,component_scores,evidence_summary,limitations,assessed_at
               FROM oriom7_patent_portfolio_assessments WHERE org_id=$1::uuid AND ip_asset_id=$2::uuid
               ORDER BY assessed_at DESC LIMIT $3""",org_id,str(ip_asset_id),limit)
    return {"assessments":[dict(row) for row in rows],"count":len(rows)}

@router.get("/organisations/{org_id}/applications/{application_number}/inventor-candidates")
async def get_patent_inventor_candidates(
    org_id: str,
    application_number: str,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Return inventor-labelled records found in USPTO application bibliographic data."""
    pool = await _member(request, org_id, subject)
    application_number = _application_number(application_number)
    data, source_url = await _get_uspto_application(application_number)
    candidates = _extract_inventor_candidates(data)
    await _audit_patent_query(
        pool, org_id, subject, "patent_inventor_candidate_extraction",
        {"application_number": application_number},
        {"candidate_count": len(candidates), "source": "USPTO ODP"},
        source_url,
    )
    return {
        "provider": "uspto_odp",
        "application_number": application_number,
        "source_url": source_url,
        "inventor_candidates": candidates,
        "count": len(candidates),
        "interpretation": {
            "status": "provider_labelled_inventor_candidates",
            "not_established": [
                "legal identity or identity match to a publication author",
                "current employment or institutional affiliation",
                "inventorship entitlement under applicable patent law",
                "IP ownership, assignment or licensing authority",
            ],
            "next_verification": [
                "review the official application file and prosecution record",
                "resolve identity using authoritative institutional and ORCID records",
                "check corrections, declarations and relevant national register records",
                "review assignment documents separately for ownership and chain of title",
            ],
            "warning": "No automatic fuzzy name matching or relationship-graph edge creation is performed.",
        },
    }

@router.post("/organisations/{org_id}/researcher-inventor-comparison")
async def compare_researcher_with_patent_inventor_candidates(
    org_id: str,
    payload: ResearcherInventorComparisonRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    """Compare a supplied researcher identity with provider-labelled patent inventor records."""
    pool = await _member(request, org_id, subject)
    application_number = _application_number(payload.application_number)
    data, source_url = await _get_uspto_application(application_number)
    candidates = _extract_inventor_candidates(data)

    def normalise_name(value: str | None) -> str:
        return " ".join("".join(ch.lower() if ch.isalnum() else " " for ch in (value or "")).split())

    target = normalise_name(payload.researcher_name)
    comparisons = []
    for candidate in candidates:
        candidate_name = normalise_name(candidate.get("name"))
        exact = bool(target and candidate_name and target == candidate_name)
        comparisons.append({
            "inventor_candidate": candidate,
            "name_comparison": "exact_normalised_name_match" if exact else "no_exact_name_match",
            "candidate_match": exact,
            "match_basis": "normalised full-name equality only" if exact else None,
            "evidence_status": "unverified_candidate_match" if exact else "no_match",
            "warning": "Name equality is not identity resolution or proof of inventorship.",
        })

    result = {
        "application_number": application_number,
        "researcher": {
            "name": payload.researcher_name,
            "openalex_author_id": payload.openalex_author_id,
            "orcid": payload.orcid,
            "identity_status": "caller_supplied_unverified",
        },
        "comparisons": comparisons,
        "counts": {
            "patent_inventor_candidates": len(candidates),
            "exact_name_candidate_matches": sum(1 for item in comparisons if item["candidate_match"]),
        },
        "source_url": source_url,
        "interpretation": {
            "status": "name_based_candidate_comparison_only",
            "not_established": [
                "that the researcher and patent inventor are the same person",
                "legal inventorship or entitlement",
                "current institutional affiliation or employment",
                "IP ownership, assignment or licensing authority",
            ],
            "required_review": [
                "compare authoritative identity records and ORCID profile evidence",
                "review the patent application file and inventor declarations",
                "confirm affiliation and inventorship with the relevant institution or rights holder",
            ],
            "automatic_graph_write": False,
        },
    }
    await _audit_patent_query(
        pool, org_id, subject, "researcher_inventor_name_comparison",
        {"application_number": application_number, "researcher_name": payload.researcher_name,
         "openalex_author_id": payload.openalex_author_id, "orcid": payload.orcid},
        {"candidate_count": len(candidates),
         "exact_name_candidate_matches": result["counts"]["exact_name_candidate_matches"]},
        source_url,
    )
    return result
