"""Targeted, provenance-preserving supplier and logistics discovery over ORIOM7 search.

Search results are stored as unreviewed candidates. This module never certifies
organisations or sends outreach.
"""
from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/commerce/discovery", tags=["global-commerce-discovery"])

COUNTRIES = {
    "GB": ("United Kingdom", "English", "en"),
    "CN": ("China", "简体中文", "zh-cn"),
    "US": ("United States", "English", "en"),
    "SG": ("Singapore", "English", "en"),
    "AE": ("United Arab Emirates", "English", "en"),
}
ROLE_TERMS = {
    "manufacturer": "manufacturer factory",
    "oem_odm": "OEM ODM factory",
    "authorised_distributor": "authorised distributor",
    "reseller": "business reseller",
    "supplier": "industrial supplier",
    "freight_forwarder": "freight forwarder",
    "carrier": "cargo carrier",
    "customs_broker": "customs clearance broker",
    "warehouse_operator": "warehouse logistics operator",
    "systems_integrator": "systems integrator",
    "buyer": "enterprise procurement buyer",
    "other": "company",
}

class DiscoveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    country_code: str = Field(pattern=r"^[A-Z]{2}$")
    sector: str = Field(min_length=2, max_length=120)
    target_role: str = Field(pattern=r"^[a-z_]{3,40}$")
    limit: int = Field(default=10, ge=1, le=20)
    language: str | None = Field(default=None, max_length=20)

def build_discovery_query(country_code: str, sector: str, target_role: str, language: str | None = None) -> str:
    country, default_language, _ = COUNTRIES[country_code]
    role = ROLE_TERMS[target_role]
    lang = language or default_language
    # Keep query focused on public company information and business capabilities.
    return f'"{sector}" {role} company {country} official website {lang}'

async def _get_pool(request: Request):
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail={"code":"commerce_database_unavailable"})
    return pool

@router.post("/search", status_code=200)
async def discover_candidates(payload: DiscoveryRequest, request: Request,
                              subject: str = Depends(authenticated_subject)):
    if payload.country_code not in COUNTRIES:
        raise HTTPException(status_code=422, detail={"code":"country_desk_not_in_pilot"})
    if payload.target_role not in ROLE_TERMS:
        raise HTTPException(status_code=422, detail={"code":"unsupported_target_role"})
    service = getattr(request.app.state, "retrieval_service", None)
    if service is None or not service.external_providers:
        raise HTTPException(status_code=503, detail={
            "code":"external_discovery_not_configured",
            "message":"Configure an approved external search provider before running discovery."
        })
    query = build_discovery_query(payload.country_code,payload.sector,payload.target_role,payload.language)
    search_language = payload.language or COUNTRIES[payload.country_code][2]
    try:
        results = await service.search(query,payload.limit,language=search_language,
                                       include_owned=False,include_external=True)
    except Exception as exc:
        from retrieval import ExternalSearchUnavailable
        if isinstance(exc, ExternalSearchUnavailable):
            raise HTTPException(status_code=502,detail={"code":"external_discovery_failed"})
        raise
    pool = await _get_pool(request)
    saved = []
    async with pool.acquire() as con:
        for item in results:
            row = await con.fetchrow("""INSERT INTO commerce_discovery_candidates
              (owner_subject,country_code,sector,target_role,search_query,title,result_url,snippet,provider,retrieved_at)
              VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)
              ON CONFLICT(owner_subject,result_url) DO UPDATE SET
                search_query=EXCLUDED.search_query,snippet=EXCLUDED.snippet,
                provider=EXCLUDED.provider,retrieved_at=EXCLUDED.retrieved_at
              RETURNING candidate_id::text,title,result_url,snippet,provider,retrieved_at,review_status""",
              subject,payload.country_code,payload.sector,payload.target_role,query,
              item.title,item.canonical_url,item.snippet,item.provider,item.fetched_at)
            saved.append({"candidate_id":row["candidate_id"],"title":row["title"],
              "url":row["result_url"],"snippet":row["snippet"],"provider":row["provider"],
              "retrieved_at":row["retrieved_at"].isoformat(),"review_status":row["review_status"]})
    return {"query":query,"country_code":payload.country_code,"sector":payload.sector,
      "target_role":payload.target_role,"status":"completed","candidate_count":len(saved),
      "candidates":saved,"qualification":"unverified search candidates; review independently before onboarding"}

@router.get("/candidates")
async def list_candidates(request: Request, review_status: str = Query(default="unreviewed",
       pattern=r"^(unreviewed|accepted_as_prospect|dismissed|duplicate)$"),
       limit: int = Query(default=50,ge=1,le=100),
       subject: str = Depends(authenticated_subject)):
    pool = await _get_pool(request)
    async with pool.acquire() as con:
        rows = await con.fetch("""SELECT candidate_id::text,country_code,sector,target_role,title,
          result_url,snippet,provider,retrieved_at,review_status,prospect_id::text
          FROM commerce_discovery_candidates WHERE owner_subject=$1 AND review_status=$2
          ORDER BY retrieved_at DESC LIMIT $3""",subject,review_status,limit)
    return {"items":[{"candidate_id":r["candidate_id"],"country_code":r["country_code"].strip(),
      "sector":r["sector"],"target_role":r["target_role"],"title":r["title"],"url":r["result_url"],
      "snippet":r["snippet"],"provider":r["provider"],"retrieved_at":r["retrieved_at"].isoformat(),
      "review_status":r["review_status"],"prospect_id":r["prospect_id"]} for r in rows]}
