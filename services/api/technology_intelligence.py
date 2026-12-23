"""Cross-source research, institution and patent technology discovery with provenance."""
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from accessibility import authenticated_subject
from public_data_sources import PublicDataQuery, _execute, _member
from patent_intelligence import _search_uspto, _audit_patent_query

router = APIRouter(prefix="/v1/technology-intelligence", tags=["Global Technology & Innovation Intelligence"])


class TechnologyDiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=3, max_length=300)
    patent_query: str | None = Field(default=None, min_length=3, max_length=500)
    limit_per_source: int = Field(default=10, ge=1, le=50)


def _openalex_profile(record: dict[str, Any]) -> dict[str, Any]:
    authorships = record.get("authorships") if isinstance(record.get("authorships"), list) else []
    institutions = []
    authors = []
    for item in authorships:
        if not isinstance(item, dict):
            continue
        author = item.get("author")
        if isinstance(author, dict) and author.get("display_name"):
            authors.append({"name": author["display_name"], "id": author.get("id")})
        for inst in item.get("institutions", []) if isinstance(item.get("institutions"), list) else []:
            if isinstance(inst, dict) and inst.get("display_name"):
                institutions.append({"name": inst["display_name"], "id": inst.get("id"), "country_code": inst.get("country_code")})
    unique = {x.get("id") or x["name"]: x for x in institutions}
    return {
        "title": record.get("title"),
        "work_id": record.get("id"),
        "doi": record.get("doi"),
        "publication_year": record.get("publication_year"),
        "type": record.get("type"),
        "authors": authors,
        "institutions": list(unique.values()),
        "topics": record.get("topics", []),
        "cited_by_count": record.get("cited_by_count"),
        "source": "OpenAlex",
    }


def _crossref_profile(record: dict[str, Any]) -> dict[str, Any]:
    authors = record.get("author") if isinstance(record.get("author"), list) else []
    return {
        "title": (record.get("title") or [None])[0],
        "doi": record.get("DOI"),
        "published": record.get("published"),
        "publisher": record.get("publisher"),
        "type": record.get("type"),
        "authors": [{"given": a.get("given"), "family": a.get("family"), "affiliation": a.get("affiliation", [])}
                    for a in authors if isinstance(a, dict)],
        "source": "Crossref",
    }


@router.get("/providers")
async def technology_providers():
    return {
        "providers": [
            {"id": "openalex", "status": "live_adapter", "coverage": "Scholarly works, authors, institutions and topics"},
            {"id": "crossref", "status": "live_adapter", "coverage": "DOI metadata, publication and publisher records"},
            {"id": "uspto_odp", "status": "live_adapter", "coverage": "US patent application discovery; requires USPTO_ODP_API_KEY"},
            {"id": "epo_ops", "status": "catalogued_adapter_pending", "coverage": "International patent family and legal-event data"},
            {"id": "gleif", "status": "separate_live_adapter", "coverage": "Legal entity reference data; no automatic institution-to-company identity match"},
        ],
        "status_note": "Results are source-backed discovery candidates. Cross-source identity, ownership and commercial relationships are not automatically verified.",
    }


@router.post("/organisations/{org_id}/discover", status_code=200)
async def discover_technology(
    org_id: str,
    payload: TechnologyDiscoveryRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = await _member(request, org_id, subject, True)
    limit = payload.limit_per_source
    results: dict[str, Any] = {"topic": payload.topic, "publications": [], "research_institutions": [],
                               "patent_applications": [], "limitations": []}

    for provider in ("openalex", "crossref"):
        query = PublicDataQuery(provider=provider, query_type="works_search",
                                query_text=payload.topic, limit=limit)
        try:
            rows, source_url, metadata = await _execute(query)
            if provider == "openalex":
                profiles = [_openalex_profile(x) for x in rows if isinstance(x, dict)]
                results["publications"].extend(profiles)
                for profile in profiles:
                    results["research_institutions"].extend(profile["institutions"])
            else:
                results["publications"].extend(_crossref_profile(x) for x in rows if isinstance(x, dict))
            safe = {"query_text": payload.topic, "limit": limit}
            async with pool.acquire() as conn:
                await conn.execute(
                    """INSERT INTO oriom7_public_data_queries
                       (org_id,created_by,provider,query_type,query_parameters,response_metadata,result_count,source_url)
                       VALUES($1::uuid,$2,$3,'works_search',$4::jsonb,$5::jsonb,$6,$7)""",
                    org_id, subject, provider, json.dumps(safe), json.dumps(metadata, default=str),
                    len(rows), source_url,
                )
        except HTTPException as exc:
            results["limitations"].append({"provider": provider, "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"})

    # Deduplicate institutions by stable OpenAlex ID where available; names remain candidates, not resolved identities.
    unique_institutions = {}
    for institution in results["research_institutions"]:
        key = institution.get("id") or institution.get("name")
        if key:
            unique_institutions[key] = institution
    results["research_institutions"] = list(unique_institutions.values())

    if payload.patent_query:
        try:
            patents, source_url = await _search_uspto(payload.patent_query, 0, limit)
            await _audit_patent_query(pool, org_id, subject, "technology_patent_discovery",
                                      {"query": payload.patent_query, "limit": limit}, patents, source_url)
            results["patent_applications"] = patents.get("patentFileWrapperDataBag", []) if isinstance(patents, dict) else patents
            results["patent_source_url"] = source_url
        except HTTPException as exc:
            results["limitations"].append({"provider": "uspto_odp",
                "code": exc.detail.get("code") if isinstance(exc.detail, dict) else "provider_error"})
    else:
        results["limitations"].append({"provider": "uspto_odp", "note": "Patent discovery skipped because patent_query was not supplied."})

    results["counts"] = {
        "publications": len(results["publications"]),
        "research_institutions": len(results["research_institutions"]),
        "patent_applications": len(results["patent_applications"]),
    }
    results["interpretation_warning"] = (
        "Publication authorship and affiliation metadata do not establish current employment, IP ownership, "
        "technology licensing availability or institutional endorsement. Patent application search results do not "
        "establish grant, validity, enforceability, current ownership or freedom to operate. Cross-source matches "
        "are discovery candidates requiring independent verification."
    )
    return results
