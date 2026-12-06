"""Demand-to-supply matching, RFQ preparation and quotation tracking for GCAOS.

Matching is explainable triage. RFQs are drafts only; no dispatch or commitments.
"""
from __future__ import annotations
import json, uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/commerce",tags=["global-commerce-matching"])

class RequirementCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    venture: str=Field(min_length=2,max_length=120)
    name: str=Field(min_length=3,max_length=240)
    direction: Literal["find_supplier","find_buyer"]
    sector: str=Field(min_length=2,max_length=120)
    product_or_service: str=Field(min_length=3,max_length=500)
    target_roles: list[str]=Field(default_factory=list,max_length=12)
    preferred_countries: list[str]=Field(default_factory=list,max_length=20)
    specifications: dict=Field(default_factory=dict)
    quantity: str=Field(default="",max_length=120)
    notes: str=Field(default="",max_length=2000)

class MatchRun(BaseModel):
    model_config=ConfigDict(extra="forbid")
    limit: int=Field(default=100,ge=1,le=250)

class RFQDraftCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    scope: str=Field(min_length=10,max_length=4000)
    quantity: str=Field(default="",max_length=120)
    required_delivery_country: str=Field(default="",max_length=120)
    requested_incoterm: str=Field(default="",max_length=40)
    requested_delivery_window: str=Field(default="",max_length=120)
    questions: list[str]=Field(default_factory=list,max_length=30)

class QuoteCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    supplier_reference: str=Field(default="",max_length=160)
    currency: str=Field(pattern=r"^[A-Z]{3}$")
    unit_price: Decimal=Field(gt=0, max_digits=18, decimal_places=4)
    quantity: str=Field(default="",max_length=120)
    minimum_order_quantity: str=Field(default="",max_length=120)
    lead_time: str=Field(min_length=1,max_length=120)
    incoterm: str=Field(default="",max_length=40)
    delivery_country: str=Field(default="",max_length=120)
    valid_until: datetime | None=None
    source_url: str=Field(default="",max_length=1000)
    notes: str=Field(default="",max_length=3000)

async def pool_for(request:Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"commerce_database_unavailable"})
    return pool

def calculate_match(requirement:dict, prospect:dict, assessment:dict|None=None)->dict:
    sector_req=str(requirement["sector"]).casefold()
    sectors=[str(x).casefold() for x in (prospect.get("sectors") or [])]
    sector_hit=any(sector_req==s or sector_req in s or s in sector_req for s in sectors)
    direction=requirement["direction"]
    allowed=set(requirement.get("target_roles") or (
        ["manufacturer","oem_odm","authorised_distributor","supplier","systems_integrator"] if direction=="find_supplier"
        else ["buyer"]))
    role_hit=prospect["organisation_role"] in allowed
    countries=requirement.get("preferred_countries") or []
    country_hit=not countries or prospect["country_code"].strip() in countries
    evidence_score=float((assessment or {}).get("role_score",0))
    # A missing assessment is neutral, not a negative legitimacy judgement.
    score=(40 if sector_hit else 0)+(30 if role_hit else 0)+(15 if country_hit else 0)+(min(15,evidence_score*0.15) if assessment else 0)
    reasons=[]
    reasons.append("sector_match" if sector_hit else "sector_not_matched")
    reasons.append("role_match" if role_hit else "role_not_matched")
    reasons.append("country_preference_match" if country_hit else "country_preference_not_matched")
    reasons.append("qualification_evidence_available" if assessment else "qualification_not_yet_assessed")
    return {"fit_score":round(score,1),"eligible":sector_hit and role_hit and country_hit,
            "direction":direction,"reasons":reasons,
            "qualification_status":(assessment or {}).get("role_status","unassessed"),
            "qualification_score":evidence_score if assessment else None,
            "limitations":["Fit score is a prioritisation heuristic, not a probability or recommendation to transact.",
                           "Sector and role labels are self-entered and may be incomplete.",
                           "No technical specification, stock, pricing, credit or delivery capability is independently validated."]}

@router.post("/requirements",status_code=201)
async def create_requirement(payload:RequirementCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        row=await con.fetchrow("""INSERT INTO commerce_demand_requirements(owner_subject,venture,name,direction,sector,product_or_service,target_roles,preferred_countries,specifications,quantity,notes)
        VALUES($1,$2,$3,$4,$5,$6,$7::jsonb,$8::jsonb,$9::jsonb,$10,$11)
        RETURNING requirement_id::text,venture,name,direction,sector,product_or_service,target_roles,preferred_countries,specifications,quantity,notes,status,created_at""",
        subject,payload.venture,payload.name,payload.direction,payload.sector,payload.product_or_service,
        json.dumps(payload.target_roles),json.dumps(payload.preferred_countries),json.dumps(payload.specifications),payload.quantity,payload.notes)
    return {k:(v.isoformat() if isinstance(v,datetime) else v) for k,v in dict(row).items()}

@router.get("/requirements")
async def list_requirements(request:Request,limit:int=Query(50,ge=1,le=100),subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        rows=await con.fetch("SELECT requirement_id::text,venture,name,direction,sector,product_or_service,target_roles,preferred_countries,specifications,quantity,notes,status,created_at FROM commerce_demand_requirements WHERE owner_subject=$1 ORDER BY created_at DESC LIMIT $2",subject,limit)
    return {"items":[{k:(v.isoformat() if isinstance(v,datetime) else v) for k,v in dict(r).items()} for r in rows]}

@router.post("/requirements/{requirement_id}/match")
async def run_matching(requirement_id:uuid.UUID,payload:MatchRun,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        req=await con.fetchrow("SELECT * FROM commerce_demand_requirements WHERE requirement_id=$1 AND owner_subject=$2",requirement_id,subject)
        if req is None: raise HTTPException(404,detail={"code":"requirement_not_found"})
        req=dict(req)
        roles=req["target_roles"] or (["manufacturer","oem_odm","authorised_distributor","supplier","systems_integrator"] if req["direction"]=="find_supplier" else ["buyer"])
        prospects=await con.fetch("""SELECT p.prospect_id::text,p.legal_name,p.country_code,p.website,p.organisation_role,p.sectors,p.verification_status,
          (SELECT a.assessment FROM commerce_qualification_assessments a WHERE a.prospect_id=p.prospect_id AND a.owner_subject=p.owner_subject ORDER BY a.created_at DESC LIMIT 1) AS assessment
          FROM commerce_prospects p WHERE p.owner_subject=$1 AND p.organisation_role=ANY($2::text[])
          ORDER BY p.created_at DESC LIMIT $3""",subject,roles,payload.limit)
        output=[]
        for p in prospects:
            pd=dict(p); assessment=pd.pop("assessment",None)
            if isinstance(assessment,str):
                try: assessment=json.loads(assessment)
                except ValueError: assessment=None
            result=calculate_match(req,pd,assessment)
            row=await con.fetchrow("""INSERT INTO commerce_requirement_matches(owner_subject,requirement_id,prospect_id,fit_score,eligible,assessment)
            VALUES($1,$2,$3,$4,$5,$6::jsonb)
            ON CONFLICT(owner_subject,requirement_id,prospect_id) DO UPDATE SET fit_score=EXCLUDED.fit_score,eligible=EXCLUDED.eligible,assessment=EXCLUDED.assessment,updated_at=NOW()
            RETURNING match_id::text""",subject,requirement_id,uuid.UUID(pd["prospect_id"]),result["fit_score"],result["eligible"],json.dumps(result))
            output.append({"match_id":row["match_id"],"prospect_id":pd["prospect_id"],"legal_name":pd["legal_name"],"country_code":pd["country_code"].strip(),"website":pd["website"],"organisation_role":pd["organisation_role"],"verification_status":pd["verification_status"],**result})
    return {"requirement_id":str(requirement_id),"matches":output,"candidate_count":len(output),"message":"Matches are research priorities only; verify evidence, specifications, availability and commercial terms independently."}

@router.get("/requirements/{requirement_id}/matches")
async def list_matches(requirement_id:uuid.UUID,request:Request,limit:int=Query(100,ge=1,le=250),subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        exists=await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_demand_requirements WHERE requirement_id=$1 AND owner_subject=$2)",requirement_id,subject)
        if not exists: raise HTTPException(404,detail={"code":"requirement_not_found"})
        rows=await con.fetch("""SELECT m.match_id::text,m.prospect_id::text,p.legal_name,p.country_code,p.organisation_role,p.verification_status,m.fit_score,m.eligible,m.assessment,m.updated_at
        FROM commerce_requirement_matches m JOIN commerce_prospects p ON p.prospect_id=m.prospect_id
        WHERE m.requirement_id=$1 AND m.owner_subject=$2 AND p.owner_subject=$2 ORDER BY m.fit_score DESC,m.updated_at DESC LIMIT $3""",requirement_id,subject,limit)
    return {"items":[{"match_id":r["match_id"],"prospect_id":r["prospect_id"],"legal_name":r["legal_name"],"country_code":r["country_code"].strip(),"organisation_role":r["organisation_role"],"verification_status":r["verification_status"],"fit_score":r["fit_score"],"eligible":r["eligible"],"assessment":r["assessment"],"updated_at":r["updated_at"].isoformat()} for r in rows]}

@router.post("/matches/{match_id}/rfq-drafts",status_code=201)
async def create_rfq_draft(match_id:uuid.UUID,payload:RFQDraftCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        match=await con.fetchrow("""SELECT m.match_id,m.prospect_id FROM commerce_requirement_matches m JOIN commerce_prospects p ON p.prospect_id=m.prospect_id
        WHERE m.match_id=$1 AND m.owner_subject=$2 AND p.owner_subject=$2""",match_id,subject)
        if match is None: raise HTTPException(404,detail={"code":"match_not_found"})
        row=await con.fetchrow("""INSERT INTO commerce_rfq_drafts(owner_subject,match_id,prospect_id,scope,quantity,required_delivery_country,requested_incoterm,requested_delivery_window,questions)
        VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9::jsonb)
        RETURNING rfq_id::text,match_id::text,prospect_id::text,scope,quantity,required_delivery_country,requested_incoterm,requested_delivery_window,questions,state,created_at""",
        subject,match_id,match["prospect_id"],payload.scope,payload.quantity,payload.required_delivery_country,payload.requested_incoterm,payload.requested_delivery_window,json.dumps(payload.questions))
    return {"rfq":{k:(v.isoformat() if isinstance(v,datetime) else v) for k,v in dict(row).items()},"dispatch_enabled":False,"message":"Draft saved for review. No supplier has been contacted."}

@router.get("/rfq-drafts")
async def list_rfq_drafts(request:Request,limit:int=Query(100,ge=1,le=250),subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT rfq_id::text,match_id::text,prospect_id::text,scope,quantity,required_delivery_country,requested_incoterm,requested_delivery_window,questions,state,created_at
        FROM commerce_rfq_drafts WHERE owner_subject=$1 ORDER BY created_at DESC LIMIT $2""",subject,limit)
    return {"items":[{k:(v.isoformat() if isinstance(v,datetime) else v) for k,v in dict(r).items()} for r in rows],"dispatch_enabled":False}

@router.post("/matches/{match_id}/quotes",status_code=201)
async def record_quote(match_id:uuid.UUID,payload:QuoteCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        match=await con.fetchrow("""SELECT match_id,prospect_id FROM commerce_requirement_matches WHERE match_id=$1 AND owner_subject=$2""",match_id,subject)
        if match is None: raise HTTPException(404,detail={"code":"match_not_found"})
        row=await con.fetchrow("""INSERT INTO commerce_supplier_quotes(owner_subject,match_id,prospect_id,supplier_reference,currency,unit_price,quantity,minimum_order_quantity,lead_time,incoterm,delivery_country,valid_until,source_url,notes)
        VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
        RETURNING quote_id::text,match_id::text,currency,unit_price::text,quantity,minimum_order_quantity,lead_time,incoterm,delivery_country,valid_until,source_url,notes,created_at""",
        subject,match_id,match["prospect_id"],payload.supplier_reference,payload.currency,payload.unit_price,payload.quantity,payload.minimum_order_quantity,payload.lead_time,payload.incoterm,payload.delivery_country,payload.valid_until,payload.source_url,payload.notes)
    return {k:(v.isoformat() if isinstance(v,datetime) else v) for k,v in dict(row).items()}

@router.get("/matches/{match_id}/quotes")
async def list_quotes(match_id:uuid.UUID,request:Request,limit:int=Query(50,ge=1,le=100),subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT q.quote_id::text,q.supplier_reference,q.currency,q.unit_price::text,q.quantity,q.minimum_order_quantity,q.lead_time,q.incoterm,q.delivery_country,q.valid_until,q.source_url,q.notes,q.created_at
        FROM commerce_supplier_quotes q JOIN commerce_requirement_matches m ON m.match_id=q.match_id
        WHERE q.match_id=$1 AND q.owner_subject=$2 AND m.owner_subject=$2 ORDER BY q.created_at DESC LIMIT $3""",match_id,subject,limit)
    return {"items":[{k:(v.isoformat() if isinstance(v,datetime) else v) for k,v in dict(r).items()} for r in rows]}
