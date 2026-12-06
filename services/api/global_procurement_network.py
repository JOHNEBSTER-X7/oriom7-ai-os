"""Enterprise procurement and tender intelligence for GCAOS V1.7.

Tender records are source-linked research leads. Supplier responses and bid stages
are internal records only; this module does not submit tenders or execute contracts.
"""
from __future__ import annotations
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/commerce/procurement",tags=["global-procurement-network"])
SUPPLIER_ROLES=("manufacturer","oem_odm","authorised_distributor","reseller","supplier","systems_integrator")

class ProcurementOpportunityCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    buyer_prospect_id:uuid.UUID|None=None
    buyer_name:str=Field(min_length=2,max_length=240)
    country_code:str=Field(pattern=r"^[A-Z]{2}$")
    title:str=Field(min_length=5,max_length=300)
    description:str=Field(default="",max_length=5000)
    category:str=Field(min_length=2,max_length=160)
    procurement_reference:str=Field(default="",max_length=160)
    procurement_method:str=Field(default="",max_length=120)
    estimated_value:Decimal|None=Field(default=None,ge=0,max_digits=18,decimal_places=2)
    currency:str|None=Field(default=None,pattern=r"^[A-Z]{3}$")
    published_at:datetime|None=None
    submission_deadline:datetime|None=None
    source_url:HttpUrl
    source_published_at:datetime|None=None
    source_notes:str=Field(default="",max_length=3000)
    status:Literal["open","closed","awarded","cancelled","unknown"]="unknown"

    @model_validator(mode="after")
    def validate_tender_fields(self):
        if (self.estimated_value is None)!=(self.currency is None):
            raise ValueError("estimated_value and currency must be supplied together")
        if self.submission_deadline and self.published_at and self.submission_deadline<self.published_at:
            raise ValueError("submission_deadline cannot precede published_at")
        return self

class OpportunityReview(BaseModel):
    model_config=ConfigDict(extra="forbid")
    decision:Literal["accept","dismiss","request_update"]
    rationale:str=Field(min_length=5,max_length=2000)
    status:Literal["open","closed","awarded","cancelled","unknown"]|None=None

class RecurringPlanCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    buyer_prospect_id:uuid.UUID
    name:str=Field(min_length=3,max_length=240)
    category:str=Field(min_length=2,max_length=160)
    specification_summary:str=Field(default="",max_length=3000)
    cadence:Literal["weekly","monthly","quarterly","twice_yearly","annually","ad_hoc","unknown"]
    expected_next_date:date|None=None
    estimated_value:Decimal|None=Field(default=None,ge=0,max_digits=18,decimal_places=2)
    currency:str|None=Field(default=None,pattern=r"^[A-Z]{3}$")
    source_url:HttpUrl|None=None
    source_notes:str=Field(default="",max_length=3000)
    status:Literal["active","paused","closed","unconfirmed"]="unconfirmed"

    @model_validator(mode="after")
    def validate_plan_value(self):
        if (self.estimated_value is None)!=(self.currency is None):
            raise ValueError("estimated_value and currency must be supplied together")
        return self

class SupplierResponseCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    supplier_prospect_id:uuid.UUID
    response_status:Literal["research_candidate","invited_manually","bid_preparation","submitted_manually","withdrawn","disqualified"]="research_candidate"
    quoted_value:Decimal|None=Field(default=None,ge=0,max_digits=18,decimal_places=2)
    currency:str|None=Field(default=None,pattern=r"^[A-Z]{3}$")
    delivery_days:int|None=Field(default=None,ge=1,le=3650)
    compliance_summary:str=Field(default="",max_length=3000)
    capability_summary:str=Field(default="",max_length=3000)
    source_url:HttpUrl|None=None
    notes:str=Field(default="",max_length=3000)

    @model_validator(mode="after")
    def validate_response_quote(self):
        if (self.quoted_value is None)!=(self.currency is None):
            raise ValueError("quoted_value and currency must be supplied together")
        return self

class ContractOpportunityCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    procurement_opportunity_id:uuid.UUID
    response_id:uuid.UUID|None=None
    name:str=Field(min_length=3,max_length=240)
    stage:Literal["lead","qualification","bid_preparation","submitted_manually","shortlisted","awarded","not_awarded","withdrawn","closed"]="lead"
    estimated_value:Decimal|None=Field(default=None,ge=0,max_digits=18,decimal_places=2)
    currency:str|None=Field(default=None,pattern=r"^[A-Z]{3}$")
    expected_decision_date:date|None=None
    rationale:str=Field(default="",max_length=2000)

    @model_validator(mode="after")
    def validate_contract_value(self):
        if (self.estimated_value is None)!=(self.currency is None):
            raise ValueError("estimated_value and currency must be supplied together")
        return self

class ContractStageUpdate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    stage:Literal["lead","qualification","bid_preparation","submitted_manually","shortlisted","awarded","not_awarded","withdrawn","closed"]
    rationale:str=Field(min_length=5,max_length=2000)
    expected_decision_date:date|None=None

async def pool_for(request:Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"commerce_database_unavailable"})
    return pool

def compare_supplier_responses(rows:list[dict])->dict:
    groups={}
    for row in rows:
        if row.get("quoted_value") is None or not row.get("currency"):
            continue
        currency=str(row["currency"]).strip()
        groups.setdefault(currency,[]).append(row)
    comparisons={}
    for currency,items in groups.items():
        prices=[Decimal(str(x["quoted_value"])) for x in items]
        times=[int(x["delivery_days"]) for x in items if x.get("delivery_days") is not None]
        min_price=min(prices) if prices else None
        min_time=min(times) if times else None
        ranked=[]
        for row in items:
            price=Decimal(str(row["quoted_value"]))
            price_score=(float(min_price/price)*60.0) if min_price is not None and price>0 else 0.0
            time=row.get("delivery_days")
            time_score=(float(min_time/int(time))*40.0) if min_time is not None and time else 0.0
            ranked.append({"response_id":row["response_id"],"supplier_prospect_id":row["supplier_prospect_id"],
                "supplier_name":row["supplier_name"],"quoted_value":str(price),"currency":currency,
                "delivery_days":time,"comparison_score":round(price_score+time_score,2),
                "response_status":row.get("response_status","unknown")})
        comparisons[currency]=sorted(ranked,key=lambda x:x["comparison_score"],reverse=True)
    return {"by_currency":comparisons,
        "method":"Within each currency, price contributes up to 60 points and stated delivery time up to 40 points. Missing delivery time contributes zero.",
        "limitations":["This is a transparent arithmetic shortlist, not a procurement award recommendation.",
          "Supplier capability, compliance, warranty, quality, capacity, payment terms and delivery reliability are not scored.",
          "Currencies are not converted or compared against one another.",
          "Only supplier responses with a recorded quoted value are ranked."]}

@router.post("/opportunities",status_code=201)
async def create_opportunity(payload:ProcurementOpportunityCreate,request:Request,subject:str=Depends(authenticated_subject)):
    if (payload.estimated_value is None)!=(payload.currency is None):
        raise HTTPException(422,detail={"code":"value_and_currency_must_be_supplied_together"})
    if payload.submission_deadline and payload.published_at and payload.submission_deadline<payload.published_at:
        raise HTTPException(422,detail={"code":"deadline_precedes_publication"})
    pool=await pool_for(request)
    async with pool.acquire() as con:
        if not await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_country_desks WHERE country_code=$1)",payload.country_code):
            raise HTTPException(422,detail={"code":"country_desk_not_configured"})
        if payload.buyer_prospect_id and not await con.fetchval("""SELECT EXISTS(SELECT 1 FROM commerce_prospects
            WHERE prospect_id=$1 AND owner_subject=$2 AND organisation_role='buyer')""",payload.buyer_prospect_id,subject):
            raise HTTPException(404,detail={"code":"buyer_prospect_not_found"})
        row=await con.fetchrow("""INSERT INTO commerce_procurement_opportunities
            (owner_subject,buyer_prospect_id,buyer_name,country_code,title,description,category,procurement_reference,
             procurement_method,estimated_value,currency,published_at,submission_deadline,source_url,source_published_at,
             source_notes,status)
            VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17)
            RETURNING procurement_opportunity_id::text,buyer_prospect_id::text,buyer_name,country_code,title,description,
             category,procurement_reference,procurement_method,estimated_value::text,currency,published_at,submission_deadline,
             source_url,source_published_at,source_checked_at,source_notes,status,review_status,created_at""",
            subject,payload.buyer_prospect_id,payload.buyer_name,payload.country_code,payload.title,payload.description,
            payload.category,payload.procurement_reference,payload.procurement_method,payload.estimated_value,payload.currency,
            payload.published_at,payload.submission_deadline,str(payload.source_url),
            payload.source_published_at,payload.source_notes,payload.status)
    return _serialise_dates(dict(row),("published_at","submission_deadline","source_published_at","source_checked_at","created_at"))

def _serialise_dates(row:dict,keys:tuple[str,...])->dict:
    for key in keys:
        if row.get(key) is not None: row[key]=row[key].isoformat()
    return row

@router.get("/opportunities")
async def list_opportunities(request:Request,review_status:str|None=Query(None,pattern=r"^(pending_review|accepted|dismissed)$"),
    country_code:str|None=Query(None,pattern=r"^[A-Z]{2}$"),category:str|None=Query(None,max_length=160),
    limit:int=Query(100,ge=1,le=250),subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT procurement_opportunity_id::text,buyer_prospect_id::text,buyer_name,country_code,title,
            description,category,procurement_reference,procurement_method,estimated_value::text,currency,published_at,
            submission_deadline,source_url,source_published_at,source_checked_at,source_notes,status,review_status,
            review_rationale,created_at,updated_at FROM commerce_procurement_opportunities
            WHERE owner_subject=$1 AND ($2::text IS NULL OR review_status=$2)
            AND ($3::text IS NULL OR country_code=$3) AND ($4::text IS NULL OR lower(category)=lower($4))
            ORDER BY submission_deadline NULLS LAST,created_at DESC LIMIT $5""",
            subject,review_status,country_code,category,limit)
    return {"items":[_serialise_dates(dict(r),("published_at","submission_deadline","source_published_at","source_checked_at","created_at","updated_at")) for r in rows]}

@router.post("/opportunities/{opportunity_id}/review")
async def review_opportunity(opportunity_id:uuid.UUID,payload:OpportunityReview,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    state={"accept":"accepted","dismiss":"dismissed","request_update":"pending_review"}[payload.decision]
    async with pool.acquire() as con:
        row=await con.fetchrow("""UPDATE commerce_procurement_opportunities SET review_status=$3,
            review_rationale=$4,status=COALESCE($5,status),source_checked_at=NOW(),updated_at=NOW()
            WHERE procurement_opportunity_id=$1 AND owner_subject=$2 AND review_status='pending_review'
            RETURNING procurement_opportunity_id::text,review_status,status,review_rationale,source_checked_at""",
            opportunity_id,subject,state,payload.rationale,payload.status)
    if row is None: raise HTTPException(404,detail={"code":"pending_procurement_opportunity_not_found"})
    return _serialise_dates(dict(row),("source_checked_at",))

@router.post("/recurring-plans",status_code=201)
async def create_recurring_plan(payload:RecurringPlanCreate,request:Request,subject:str=Depends(authenticated_subject)):
    if (payload.estimated_value is None)!=(payload.currency is None):
        raise HTTPException(422,detail={"code":"value_and_currency_must_be_supplied_together"})
    pool=await pool_for(request)
    async with pool.acquire() as con:
        if not await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_prospects WHERE prospect_id=$1 AND owner_subject=$2 AND organisation_role='buyer')",payload.buyer_prospect_id,subject):
            raise HTTPException(404,detail={"code":"buyer_prospect_not_found"})
        row=await con.fetchrow("""INSERT INTO commerce_recurring_procurement_plans
            (owner_subject,buyer_prospect_id,name,category,specification_summary,cadence,expected_next_date,
             estimated_value,currency,source_url,source_notes,status)
            VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
            RETURNING procurement_plan_id::text,buyer_prospect_id::text,name,category,specification_summary,cadence,
             expected_next_date,estimated_value::text,currency,source_url,source_notes,status,created_at,updated_at""",
            subject,payload.buyer_prospect_id,payload.name,payload.category,payload.specification_summary,
            payload.cadence,payload.expected_next_date,payload.estimated_value,payload.currency,
            str(payload.source_url) if payload.source_url else "",payload.source_notes,payload.status)
    return _serialise_dates(dict(row),("expected_next_date","created_at","updated_at"))

@router.get("/recurring-plans")
async def list_recurring_plans(request:Request,buyer_prospect_id:uuid.UUID|None=None,
    status:str|None=Query(None,pattern=r"^(active|paused|closed|unconfirmed)$"),
    limit:int=Query(100,ge=1,le=250),subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT p.procurement_plan_id::text,p.buyer_prospect_id::text,b.legal_name AS buyer_name,
            p.name,p.category,p.specification_summary,p.cadence,p.expected_next_date,p.estimated_value::text,
            p.currency,p.source_url,p.source_notes,p.status,p.created_at,p.updated_at
            FROM commerce_recurring_procurement_plans p JOIN commerce_prospects b ON b.prospect_id=p.buyer_prospect_id
            WHERE p.owner_subject=$1 AND b.owner_subject=$1 AND ($2::uuid IS NULL OR p.buyer_prospect_id=$2)
            AND ($3::text IS NULL OR p.status=$3) ORDER BY p.expected_next_date NULLS LAST LIMIT $4""",
            subject,buyer_prospect_id,status,limit)
    return {"items":[_serialise_dates(dict(r),("expected_next_date","created_at","updated_at")) for r in rows]}

@router.post("/opportunities/{opportunity_id}/responses",status_code=201)
async def create_supplier_response(opportunity_id:uuid.UUID,payload:SupplierResponseCreate,request:Request,subject:str=Depends(authenticated_subject)):
    if (payload.quoted_value is None)!=(payload.currency is None):
        raise HTTPException(422,detail={"code":"quoted_value_and_currency_must_be_supplied_together"})
    pool=await pool_for(request)
    async with pool.acquire() as con:
        async with con.transaction():
            opp=await con.fetchrow("""SELECT procurement_opportunity_id FROM commerce_procurement_opportunities
                WHERE procurement_opportunity_id=$1 AND owner_subject=$2 AND review_status='accepted'""",opportunity_id,subject)
            if not opp: raise HTTPException(404,detail={"code":"accepted_procurement_opportunity_not_found"})
            supplier=await con.fetchval("""SELECT EXISTS(SELECT 1 FROM commerce_prospects
                WHERE prospect_id=$1 AND owner_subject=$2 AND organisation_role=ANY($3::text[]))""",
                payload.supplier_prospect_id,subject,list(SUPPLIER_ROLES))
            if not supplier: raise HTTPException(404,detail={"code":"supplier_prospect_not_found_or_wrong_role"})
            row=await con.fetchrow("""INSERT INTO commerce_procurement_responses
                (owner_subject,procurement_opportunity_id,supplier_prospect_id,response_status,quoted_value,currency,
                 delivery_days,compliance_summary,capability_summary,source_url,notes)
                VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)
                ON CONFLICT(owner_subject,procurement_opportunity_id,supplier_prospect_id) DO UPDATE SET
                 response_status=EXCLUDED.response_status,quoted_value=EXCLUDED.quoted_value,currency=EXCLUDED.currency,
                 delivery_days=EXCLUDED.delivery_days,compliance_summary=EXCLUDED.compliance_summary,
                 capability_summary=EXCLUDED.capability_summary,source_url=EXCLUDED.source_url,notes=EXCLUDED.notes,updated_at=NOW()
                RETURNING response_id::text,procurement_opportunity_id::text,supplier_prospect_id::text,
                 response_status,quoted_value::text,currency,delivery_days,compliance_summary,capability_summary,
                 source_url,notes,created_at,updated_at""",
                subject,opportunity_id,payload.supplier_prospect_id,payload.response_status,payload.quoted_value,
                payload.currency,payload.delivery_days,payload.compliance_summary,payload.capability_summary,
                str(payload.source_url) if payload.source_url else "",payload.notes)
    return _serialise_dates(dict(row),("created_at","updated_at"))

@router.get("/opportunities/{opportunity_id}/responses")
async def list_supplier_responses(opportunity_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        exists=await con.fetchval("""SELECT EXISTS(SELECT 1 FROM commerce_procurement_opportunities
            WHERE procurement_opportunity_id=$1 AND owner_subject=$2)""",opportunity_id,subject)
        if not exists: raise HTTPException(404,detail={"code":"procurement_opportunity_not_found"})
        rows=await con.fetch("""SELECT r.response_id::text,r.supplier_prospect_id::text,p.legal_name AS supplier_name,
            r.response_status,r.quoted_value::text,r.currency,r.delivery_days,r.compliance_summary,
            r.capability_summary,r.source_url,r.notes,r.created_at,r.updated_at
            FROM commerce_procurement_responses r JOIN commerce_prospects p ON p.prospect_id=r.supplier_prospect_id
            WHERE r.procurement_opportunity_id=$1 AND r.owner_subject=$2 AND p.owner_subject=$2
            ORDER BY r.created_at DESC""",opportunity_id,subject)
    return {"items":[_serialise_dates(dict(r),("created_at","updated_at")) for r in rows]}

@router.get("/opportunities/{opportunity_id}/comparison")
async def compare_responses(opportunity_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        exists=await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_procurement_opportunities WHERE procurement_opportunity_id=$1 AND owner_subject=$2)",opportunity_id,subject)
        if not exists: raise HTTPException(404,detail={"code":"procurement_opportunity_not_found"})
        rows=await con.fetch("""SELECT r.response_id::text,r.supplier_prospect_id::text,p.legal_name AS supplier_name,
            r.response_status,r.quoted_value::text,r.currency,r.delivery_days
            FROM commerce_procurement_responses r JOIN commerce_prospects p ON p.prospect_id=r.supplier_prospect_id
            WHERE r.procurement_opportunity_id=$1 AND r.owner_subject=$2 AND p.owner_subject=$2
            AND r.response_status NOT IN ('withdrawn','disqualified')""",opportunity_id,subject)
    data=[dict(r) for r in rows]
    return {"procurement_opportunity_id":str(opportunity_id),**compare_supplier_responses(data)}

@router.post("/contract-opportunities",status_code=201)
async def create_contract_opportunity(payload:ContractOpportunityCreate,request:Request,subject:str=Depends(authenticated_subject)):
    if (payload.estimated_value is None)!=(payload.currency is None):
        raise HTTPException(422,detail={"code":"value_and_currency_must_be_supplied_together"})
    pool=await pool_for(request)
    async with pool.acquire() as con:
        async with con.transaction():
            opp=await con.fetchval("""SELECT EXISTS(SELECT 1 FROM commerce_procurement_opportunities
                WHERE procurement_opportunity_id=$1 AND owner_subject=$2 AND review_status='accepted')""",payload.procurement_opportunity_id,subject)
            if not opp: raise HTTPException(404,detail={"code":"accepted_procurement_opportunity_not_found"})
            if payload.response_id and not await con.fetchval("""SELECT EXISTS(SELECT 1 FROM commerce_procurement_responses
                WHERE response_id=$1 AND procurement_opportunity_id=$2 AND owner_subject=$3)""",
                payload.response_id,payload.procurement_opportunity_id,subject):
                raise HTTPException(404,detail={"code":"supplier_response_not_found"})
            row=await con.fetchrow("""INSERT INTO commerce_contract_opportunities
                (owner_subject,procurement_opportunity_id,response_id,name,stage,estimated_value,currency,expected_decision_date,rationale)
                VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9)
                RETURNING contract_opportunity_id::text,procurement_opportunity_id::text,response_id::text,name,stage,
                estimated_value::text,currency,expected_decision_date,rationale,created_at,updated_at""",
                subject,payload.procurement_opportunity_id,payload.response_id,payload.name,payload.stage,
                payload.estimated_value,payload.currency,payload.expected_decision_date,payload.rationale)
    return _serialise_dates(dict(row),("expected_decision_date","created_at","updated_at"))

@router.get("/contract-opportunities")
async def list_contract_opportunities(request:Request,stage:str|None=Query(None,pattern=r"^(lead|qualification|bid_preparation|submitted_manually|shortlisted|awarded|not_awarded|withdrawn|closed)$"),
    limit:int=Query(100,ge=1,le=250),subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT c.contract_opportunity_id::text,c.procurement_opportunity_id::text,c.response_id::text,
            c.name,c.stage,c.estimated_value::text,c.currency,c.expected_decision_date,c.rationale,c.created_at,c.updated_at,
            p.title AS tender_title,p.buyer_name FROM commerce_contract_opportunities c
            JOIN commerce_procurement_opportunities p ON p.procurement_opportunity_id=c.procurement_opportunity_id
            WHERE c.owner_subject=$1 AND p.owner_subject=$1 AND ($2::text IS NULL OR c.stage=$2)
            ORDER BY c.expected_decision_date NULLS LAST,c.updated_at DESC LIMIT $3""",subject,stage,limit)
    return {"items":[_serialise_dates(dict(r),("expected_decision_date","created_at","updated_at")) for r in rows]}

@router.post("/contract-opportunities/{contract_opportunity_id}/stage")
async def update_contract_stage(contract_opportunity_id:uuid.UUID,payload:ContractStageUpdate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        row=await con.fetchrow("""UPDATE commerce_contract_opportunities SET stage=$3,rationale=$4,
            expected_decision_date=COALESCE($5,expected_decision_date),updated_at=NOW()
            WHERE contract_opportunity_id=$1 AND owner_subject=$2
            RETURNING contract_opportunity_id::text,stage,rationale,expected_decision_date,updated_at""",
            contract_opportunity_id,subject,payload.stage,payload.rationale,payload.expected_decision_date)
    if not row: raise HTTPException(404,detail={"code":"contract_opportunity_not_found"})
    return _serialise_dates(dict(row),("expected_decision_date","updated_at"))
