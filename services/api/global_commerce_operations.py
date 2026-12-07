"""Commercial operations: supplier onboarding, catalogues, landed-cost scenarios and deal pipeline.

All external verification, price inputs and stage changes are operator supplied.
No payment, dispatch, customs filing or booking is performed.
"""
from __future__ import annotations
import json, uuid
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/commerce",tags=["global-commerce-operations"])

CHECKS=("legal_identity","company_registry","beneficial_ownership","sanctions_and_restricted_party_screening","export_control_review","bank_account_independently_verified","manufacturer_or_reseller_authority","product_compliance_and_certifications","quality_and_warranty","references_and_reputation","data_protection_and_security")
class OnboardingCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    reviewer_notes:str=Field(default="",max_length=3000)
    checklist:dict[str,bool]=Field(default_factory=dict)
class OnboardingDecision(BaseModel):
    model_config=ConfigDict(extra="forbid")
    decision:Literal["approved_for_commercial_review","rejected","request_more_information"]
    rationale:str=Field(min_length=10,max_length=2000)
class ProductCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    sku:str=Field(min_length=1,max_length=120)
    name:str=Field(min_length=2,max_length=240)
    category:str=Field(min_length=2,max_length=120)
    description:str=Field(default="",max_length=3000)
    specifications:dict=Field(default_factory=dict)
    certifications:list[str]=Field(default_factory=list,max_length=40)
    moq:str=Field(default="",max_length=120)
    availability:str=Field(default="",max_length=240)
    source_url:HttpUrl|None=None
class OpportunityCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name:str=Field(min_length=3,max_length=240)
    direction:Literal["sales","procurement","partnership","other"]
    venture:str=Field(min_length=2,max_length=120)
    prospect_id:uuid.UUID|None=None
    requirement_id:uuid.UUID|None=None
    estimated_value:Decimal|None=Field(default=None,gt=0,max_digits=18,decimal_places=2)
    currency:str=Field(default="USD",pattern=r"^[A-Z]{3}$")
    expected_close_date:datetime|None=None
    next_action:str=Field(default="",max_length=1000)
    notes:str=Field(default="",max_length=3000)
class OpportunityStage(BaseModel):
    model_config=ConfigDict(extra="forbid")
    stage:Literal["identified","qualified","contact_prepared","contacted_manually","discovery","proposal_or_rfq","negotiation","won","lost","on_hold"]
    rationale:str=Field(min_length=10,max_length=2000)
class LandedCostInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    currency:str=Field(pattern=r"^[A-Z]{3}$")
    fx_to_reporting:Decimal=Field(gt=0,max_digits=18,decimal_places=8)
    unit_price:Decimal=Field(ge=0,max_digits=18,decimal_places=4)
    quantity:Decimal=Field(gt=0,max_digits=18,decimal_places=4)
    freight:Decimal=Field(default=Decimal("0"),ge=0,max_digits=18,decimal_places=2)
    insurance:Decimal=Field(default=Decimal("0"),ge=0,max_digits=18,decimal_places=2)
    duty:Decimal=Field(default=Decimal("0"),ge=0,max_digits=18,decimal_places=2)
    taxes:Decimal=Field(default=Decimal("0"),ge=0,max_digits=18,decimal_places=2)
    handling:Decimal=Field(default=Decimal("0"),ge=0,max_digits=18,decimal_places=2)
    other_costs:Decimal=Field(default=Decimal("0"),ge=0,max_digits=18,decimal_places=2)
    reporting_currency:str=Field(default="USD",pattern=r"^[A-Z]{3}$")

def calculate_landed_cost(data:dict)->dict:
    goods=data["unit_price"]*data["quantity"]
    total=goods+sum((data[k] for k in ("freight","insurance","duty","taxes","handling","other_costs")),Decimal("0"))
    converted=(total*data["fx_to_reporting"]).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
    unit=(converted/data["quantity"]).quantize(Decimal("0.0001"),rounding=ROUND_HALF_UP)
    return {"source_currency":data["currency"],"reporting_currency":data["reporting_currency"],
      "goods_value":str(goods.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)),
      "source_currency_total":str(total.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)),
      "reporting_currency_total":str(converted),"landed_unit_cost":str(unit),
      "fx_to_reporting":str(data["fx_to_reporting"]),
      "assumptions":["All FX and cost inputs are user supplied; no live FX, tariff or tax data is retrieved.",
        "Duty, taxes and freight depend on route, classification, origin, destination and Incoterms.",
        "This is an estimate, not a customs declaration, tax calculation or binding carrier quote."]}

async def get_pool(request:Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"commerce_database_unavailable"})
    return pool

@router.post("/prospects/{prospect_id}/onboarding",status_code=201)
async def create_onboarding(prospect_id:uuid.UUID,payload:OnboardingCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    unknown=set(payload.checklist)-set(CHECKS)
    if unknown: raise HTTPException(422,detail={"code":"unknown_checklist_items","items":sorted(unknown)})
    async with pool.acquire() as con:
        exists=await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_prospects WHERE prospect_id=$1 AND owner_subject=$2)",prospect_id,subject)
        if not exists: raise HTTPException(404,detail={"code":"prospect_not_found"})
        row=await con.fetchrow("""INSERT INTO commerce_supplier_onboarding(owner_subject,prospect_id,checklist,reviewer_notes)
        VALUES($1,$2,$3::jsonb,$4) RETURNING onboarding_id::text,status,checklist,reviewer_notes,created_at""",
        subject,prospect_id,json.dumps(payload.checklist),payload.reviewer_notes)
    return {**dict(row),"created_at":row["created_at"].isoformat(),"required_checks":list(CHECKS),"commercial_clearance":False}

@router.get("/prospects/{prospect_id}/onboarding")
async def list_onboarding(prospect_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT o.onboarding_id::text,o.status,o.checklist,o.reviewer_notes,o.decision_rationale,o.created_at,o.reviewed_at
        FROM commerce_supplier_onboarding o JOIN commerce_prospects p ON p.prospect_id=o.prospect_id
        WHERE o.prospect_id=$1 AND o.owner_subject=$2 AND p.owner_subject=$2 ORDER BY o.created_at DESC""",prospect_id,subject)
    return {"items":[{**dict(r),"created_at":r["created_at"].isoformat(),"reviewed_at":r["reviewed_at"].isoformat() if r["reviewed_at"] else None} for r in rows],"required_checks":list(CHECKS)}

@router.post("/onboarding/{onboarding_id}/decision")
async def decide_onboarding(onboarding_id:uuid.UUID,payload:OnboardingDecision,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        row=await con.fetchrow("""UPDATE commerce_supplier_onboarding SET status=$3,decision_rationale=$4,reviewed_at=NOW()
        WHERE onboarding_id=$1 AND owner_subject=$2 AND status='pending_review'
        RETURNING onboarding_id::text,prospect_id::text,status,reviewed_at""",
        onboarding_id,subject,payload.decision,payload.rationale)
    if row is None: raise HTTPException(404,detail={"code":"pending_onboarding_not_found"})
    return {**dict(row),"reviewed_at":row["reviewed_at"].isoformat(),
      "commercial_clearance":False,
      "message":"This records an internal review outcome only; it is not regulatory approval, a sanctions clearance certificate or proof of supplier legitimacy."}

@router.post("/prospects/{prospect_id}/products",status_code=201)
async def create_product(prospect_id:uuid.UUID,payload:ProductCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        exists=await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_prospects WHERE prospect_id=$1 AND owner_subject=$2)",prospect_id,subject)
        if not exists: raise HTTPException(404,detail={"code":"prospect_not_found"})
        row=await con.fetchrow("""INSERT INTO commerce_supplier_products(owner_subject,prospect_id,sku,name,category,description,specifications,certifications,moq,availability,source_url)
        VALUES($1,$2,$3,$4,$5,$6,$7::jsonb,$8::jsonb,$9,$10,$11)
        RETURNING product_id::text,prospect_id::text,sku,name,category,description,specifications,certifications,moq,availability,source_url,created_at""",
        subject,prospect_id,payload.sku,payload.name,payload.category,payload.description,json.dumps(payload.specifications),json.dumps(payload.certifications),payload.moq,payload.availability,str(payload.source_url) if payload.source_url else None)
    return {**dict(row),"created_at":row["created_at"].isoformat()}

@router.get("/prospects/{prospect_id}/products")
async def list_products(prospect_id:uuid.UUID,request:Request,limit:int=Query(100,ge=1,le=250),subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT x.product_id::text,x.sku,x.name,x.category,x.description,x.specifications,x.certifications,x.moq,x.availability,x.source_url,x.created_at
        FROM commerce_supplier_products x JOIN commerce_prospects p ON p.prospect_id=x.prospect_id
        WHERE x.prospect_id=$1 AND x.owner_subject=$2 AND p.owner_subject=$2 ORDER BY x.created_at DESC LIMIT $3""",prospect_id,subject,limit)
    return {"items":[{**dict(r),"created_at":r["created_at"].isoformat()} for r in rows]}

@router.post("/landed-cost/estimate")
async def estimate_landed_cost(payload:LandedCostInput,subject:str=Depends(authenticated_subject)):
    result=calculate_landed_cost(payload.model_dump())
    return {**result,"calculated_for":"authenticated_user","not_a_quote":True}

@router.post("/opportunities",status_code=201)
async def create_opportunity(payload:OpportunityCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        if payload.prospect_id:
            ok=await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_prospects WHERE prospect_id=$1 AND owner_subject=$2)",payload.prospect_id,subject)
            if not ok: raise HTTPException(404,detail={"code":"prospect_not_found"})
        if payload.requirement_id:
            ok=await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_demand_requirements WHERE requirement_id=$1 AND owner_subject=$2)",payload.requirement_id,subject)
            if not ok: raise HTTPException(404,detail={"code":"requirement_not_found"})
        row=await con.fetchrow("""INSERT INTO commerce_opportunities(owner_subject,name,direction,venture,prospect_id,requirement_id,estimated_value,currency,expected_close_date,next_action,notes)
        VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)
        RETURNING opportunity_id::text,name,direction,venture,prospect_id::text,requirement_id::text,estimated_value::text,currency,stage,expected_close_date,next_action,notes,created_at""",
        subject,payload.name,payload.direction,payload.venture,payload.prospect_id,payload.requirement_id,payload.estimated_value,payload.currency,payload.expected_close_date,payload.next_action,payload.notes)
    return {**dict(row),"expected_close_date":row["expected_close_date"].isoformat() if row["expected_close_date"] else None,"created_at":row["created_at"].isoformat()}

@router.get("/opportunities")
async def list_opportunities(request:Request,stage:str|None=Query(default=None,pattern=r"^(identified|qualified|contact_prepared|contacted_manually|discovery|proposal_or_rfq|negotiation|won|lost|on_hold)$"),limit:int=Query(100,ge=1,le=250),subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT opportunity_id::text,name,direction,venture,prospect_id::text,requirement_id::text,estimated_value::text,currency,stage,expected_close_date,next_action,notes,created_at,updated_at
        FROM commerce_opportunities WHERE owner_subject=$1 AND ($2::text IS NULL OR stage=$2) ORDER BY updated_at DESC LIMIT $3""",subject,stage,limit)
    return {"items":[{**dict(r),"expected_close_date":r["expected_close_date"].isoformat() if r["expected_close_date"] else None,"created_at":r["created_at"].isoformat(),"updated_at":r["updated_at"].isoformat()} for r in rows]}

@router.post("/opportunities/{opportunity_id}/stage")
async def update_opportunity_stage(opportunity_id:uuid.UUID,payload:OpportunityStage,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        async with con.transaction():
            old=await con.fetchrow("SELECT stage FROM commerce_opportunities WHERE opportunity_id=$1 AND owner_subject=$2 FOR UPDATE",opportunity_id,subject)
            if old is None: raise HTTPException(404,detail={"code":"opportunity_not_found"})
            row=await con.fetchrow("""UPDATE commerce_opportunities SET stage=$3,updated_at=NOW()
            WHERE opportunity_id=$1 AND owner_subject=$2 RETURNING opportunity_id::text,stage,updated_at""",opportunity_id,subject,payload.stage)
            await con.execute("""INSERT INTO commerce_opportunity_stage_events(owner_subject,opportunity_id,from_stage,to_stage,rationale)
            VALUES($1,$2,$3,$4,$5)""",subject,opportunity_id,old["stage"],payload.stage,payload.rationale)
    return {"opportunity_id":row["opportunity_id"],"previous_stage":old["stage"],"stage":row["stage"],"updated_at":row["updated_at"].isoformat(),"message":"Manual pipeline update recorded; no external party has been contacted."}
