"""GCAOS V1 APIs for evidence-backed prospects and human-reviewed outreach drafts.

There is deliberately no email, social, purchasing, payment, freight-booking
or customs-dispatch capability in this module.
"""
from __future__ import annotations
import json
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/commerce", tags=["global-commerce"])

class ProspectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    legal_name: str = Field(min_length=2, max_length=240)
    country_code: str = Field(pattern=r"^[A-Z]{2}$")
    website: HttpUrl | None = None
    organisation_role: Literal["manufacturer","oem_odm","authorised_distributor","reseller","supplier","miner","processor","refiner","freight_forwarder","carrier","customs_broker","warehouse_operator","systems_integrator","buyer","other"]
    sectors: list[str] = Field(default_factory=list, max_length=30)
    source_url: HttpUrl
    source_basis: str = Field(min_length=10, max_length=1200)

class OutreachDraftCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prospect_id: uuid.UUID
    channel: Literal["email","linkedin","phone_script","other"]
    purpose: str = Field(min_length=5, max_length=500)
    subject: str = Field(default="", max_length=250)
    body: str = Field(min_length=10, max_length=12000)

class OutreachDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["approve_for_manual_dispatch","reject"]
    rationale: str = Field(min_length=10, max_length=1200)

async def _pool(request: Request):
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail={"code":"commerce_database_unavailable"})
    return pool

@router.get("/country-desks")
async def list_country_desks(request: Request, subject: str = Depends(authenticated_subject)):
    pool = await _pool(request)
    async with pool.acquire() as con:
        rows = await con.fetch("""SELECT country_code,country_name,region,status,focus_sectors,languages,logistics_modes,last_reviewed_at FROM commerce_country_desks ORDER BY country_name""")
    return {"items":[{"country_code":r["country_code"].strip(),"country_name":r["country_name"],"region":r["region"],"status":r["status"],"focus_sectors":r["focus_sectors"],"languages":r["languages"],"logistics_modes":r["logistics_modes"],"last_reviewed_at":r["last_reviewed_at"].isoformat() if r["last_reviewed_at"] else None} for r in rows]}

@router.post("/prospects", status_code=201)
async def create_prospect(payload: ProspectCreate, request: Request, subject: str = Depends(authenticated_subject)):
    pool = await _pool(request)
    async with pool.acquire() as con:
        exists = await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_country_desks WHERE country_code=$1)",payload.country_code)
        if not exists:
            raise HTTPException(422, detail={"code":"country_desk_not_configured"})
        row = await con.fetchrow("""INSERT INTO commerce_prospects
          (owner_subject,legal_name,country_code,website,organisation_role,sectors,source_url,source_basis)
          VALUES($1,$2,$3,$4,$5,$6::jsonb,$7,$8)
          RETURNING prospect_id::text,legal_name,country_code,website,organisation_role,sectors,source_url,verification_status,created_at""",
          subject,payload.legal_name,payload.country_code,str(payload.website) if payload.website else None,
          payload.organisation_role,json.dumps(payload.sectors),str(payload.source_url),payload.source_basis)
    return {"prospect_id":row["prospect_id"],"legal_name":row["legal_name"],"country_code":row["country_code"].strip(),"website":row["website"],"organisation_role":row["organisation_role"],"sectors":row["sectors"],"source_url":row["source_url"],"verification_status":row["verification_status"],"created_at":row["created_at"].isoformat()}

@router.get("/prospects")
async def list_prospects(request: Request, limit: int = Query(default=50,ge=1,le=100), offset: int = Query(default=0,ge=0,le=100000), country_code: str | None = Query(default=None,pattern=r"^[A-Z]{2}$"), subject: str = Depends(authenticated_subject)):
    pool = await _pool(request)
    async with pool.acquire() as con:
        rows = await con.fetch("""SELECT prospect_id::text,legal_name,country_code,website,organisation_role,sectors,source_url,verification_status,created_at FROM commerce_prospects WHERE owner_subject=$1 AND ($2::text IS NULL OR country_code=$2) ORDER BY created_at DESC LIMIT $3 OFFSET $4""",subject,country_code,limit,offset)
    return {"items":[{"prospect_id":r["prospect_id"],"legal_name":r["legal_name"],"country_code":r["country_code"].strip(),"website":r["website"],"organisation_role":r["organisation_role"],"sectors":r["sectors"],"source_url":r["source_url"],"verification_status":r["verification_status"],"created_at":r["created_at"].isoformat()} for r in rows],"limit":limit,"offset":offset}

@router.post("/outreach-drafts", status_code=201)
async def create_outreach_draft(payload: OutreachDraftCreate, request: Request, subject: str = Depends(authenticated_subject)):
    pool = await _pool(request)
    async with pool.acquire() as con:
        exists = await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_prospects WHERE prospect_id=$1 AND owner_subject=$2)",payload.prospect_id,subject)
        if not exists:
            raise HTTPException(404,detail={"code":"prospect_not_found"})
        row = await con.fetchrow("""INSERT INTO commerce_outreach_drafts(owner_subject,prospect_id,channel,purpose,subject,body)
          VALUES($1,$2,$3,$4,$5,$6) RETURNING draft_id::text,prospect_id::text,channel,purpose,subject,body,state,created_at""",
          subject,payload.prospect_id,payload.channel,payload.purpose,payload.subject,payload.body)
    return {"draft_id":row["draft_id"],"prospect_id":row["prospect_id"],"channel":row["channel"],"purpose":row["purpose"],"subject":row["subject"],"body":row["body"],"state":row["state"],"created_at":row["created_at"].isoformat(),"dispatch_enabled":False}

@router.get("/outreach-drafts")
async def list_outreach_drafts(request: Request, limit: int = Query(default=50,ge=1,le=100), subject: str = Depends(authenticated_subject)):
    pool = await _pool(request)
    async with pool.acquire() as con:
        rows = await con.fetch("""SELECT draft_id::text,prospect_id::text,channel,purpose,subject,body,state,reviewer_rationale,created_at,reviewed_at FROM commerce_outreach_drafts WHERE owner_subject=$1 ORDER BY created_at DESC LIMIT $2""",subject,limit)
    return {"items":[{"draft_id":r["draft_id"],"prospect_id":r["prospect_id"],"channel":r["channel"],"purpose":r["purpose"],"subject":r["subject"],"body":r["body"],"state":r["state"],"reviewer_rationale":r["reviewer_rationale"],"created_at":r["created_at"].isoformat(),"reviewed_at":r["reviewed_at"].isoformat() if r["reviewed_at"] else None} for r in rows]}

@router.post("/outreach-drafts/{draft_id}/decision")
async def decide_outreach_draft(draft_id: uuid.UUID, payload: OutreachDecision, request: Request, subject: str = Depends(authenticated_subject)):
    pool = await _pool(request)
    state = "approved_for_manual_dispatch" if payload.decision == "approve_for_manual_dispatch" else "rejected"
    async with pool.acquire() as con:
        row = await con.fetchrow("""UPDATE commerce_outreach_drafts SET state=$3,reviewer_subject=$2,reviewer_rationale=$4,reviewed_at=NOW()
          WHERE draft_id=$1 AND owner_subject=$2 AND state='pending_review' RETURNING draft_id::text,state,reviewed_at""",draft_id,subject,state,payload.rationale)
    if row is None:
        raise HTTPException(404,detail={"code":"pending_outreach_draft_not_found"})
    return {"draft_id":row["draft_id"],"state":row["state"],"reviewed_at":row["reviewed_at"].isoformat(),"dispatch_enabled":False,"message":"Decision recorded. Dispatch remains a separate, manually controlled operation."}
