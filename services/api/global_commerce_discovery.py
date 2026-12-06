"""Targeted, provenance-preserving supplier and logistics discovery over ORIOM7 search.

Search results are stored as unreviewed candidates. This module never certifies
organisations or sends outreach.
"""
from __future__ import annotations
import uuid
import json
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/commerce/discovery", tags=["global-commerce-discovery"])

COUNTRIES = {
    "GB": ("United Kingdom", "English", "en"),
    "CN": ("China", "Simplified Chinese 简体中文", "zh-cn"),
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

class CandidateReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: str = Field(pattern=r"^(accept_as_prospect|dismiss)$")
    legal_name: str | None = Field(default=None, min_length=2, max_length=240)
    website: HttpUrl | None = None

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


@router.post("/candidates/{candidate_id}/review")
async def review_candidate(candidate_id: uuid.UUID, payload: CandidateReview,
                           request: Request, subject: str = Depends(authenticated_subject)):
    """Human review may create an unverified prospect record; it never verifies a supplier."""
    pool = await _get_pool(request)
    async with pool.acquire() as con:
        async with con.transaction():
            candidate = await con.fetchrow("""SELECT candidate_id::text,country_code,sector,target_role,
                title,result_url,snippet,review_status FROM commerce_discovery_candidates
                WHERE candidate_id=$1 AND owner_subject=$2 FOR UPDATE""",candidate_id,subject)
            if candidate is None or candidate["review_status"] != "unreviewed":
                raise HTTPException(status_code=404,detail={"code":"unreviewed_candidate_not_found"})
            if payload.decision == "dismiss":
                await con.execute("""UPDATE commerce_discovery_candidates SET review_status='dismissed'
                    WHERE candidate_id=$1 AND owner_subject=$2""",candidate_id,subject)
                return {"candidate_id":str(candidate_id),"review_status":"dismissed"}
            if not payload.legal_name:
                raise HTTPException(status_code=422,detail={"code":"legal_name_required_for_promotion"})
            source_basis = ("Human-reviewed discovery candidate. Original search result and excerpt retained; "
                            "legal identity and supplier status remain independently unverified.")
            prospect = await con.fetchrow("""INSERT INTO commerce_prospects
                (owner_subject,legal_name,country_code,website,organisation_role,sectors,source_url,source_basis)
                VALUES($1,$2,$3,$4,$5,$6::jsonb,$7,$8)
                RETURNING prospect_id::text,verification_status""",
                subject,payload.legal_name,candidate["country_code"],
                str(payload.website) if payload.website else None,
                candidate["target_role"],json.dumps([candidate["sector"]]),
                candidate["result_url"],source_basis)
            await con.execute("""UPDATE commerce_discovery_candidates
                SET review_status='accepted_as_prospect',prospect_id=$3
                WHERE candidate_id=$1 AND owner_subject=$2""",candidate_id,subject,uuid.UUID(prospect["prospect_id"]))
    return {"candidate_id":str(candidate_id),"prospect_id":prospect["prospect_id"],
        "review_status":"accepted_as_prospect","prospect_verification_status":prospect["verification_status"],
        "message":"Added to prospects for follow-up. Supplier identity and legitimacy remain unverified."}
