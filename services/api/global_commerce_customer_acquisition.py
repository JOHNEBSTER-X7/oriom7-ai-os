"""Buyer intelligence, account activity and sales forecasting for GCAOS V1.5.

Demand signals and forecast weights are triage aids. No messages are sent.
"""
from __future__ import annotations
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/commerce",tags=["global-customer-acquisition"])

SEGMENTS={"strong_demand_signals":40,"developing_demand_signals":15,"emerging_demand_signals":1}
STAGE_WEIGHTS={"identified":0.05,"qualified":0.15,"contact_prepared":0.20,"contacted_manually":0.25,"discovery":0.35,"proposal_or_rfq":0.50,"negotiation":0.70,"won":1.0,"lost":0.0,"on_hold":0.0}

class AccountActivityCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    activity_type:Literal["research_note","call","meeting","email_manual","event","referral","proposal","other"]
    subject:str=Field(min_length=3,max_length=240)
    notes:str=Field(min_length=5,max_length=4000)
    occurred_at:datetime|None=None
    next_action:str=Field(default="",max_length=1000)
    next_action_due:datetime|None=None
    opportunity_id:uuid.UUID|None=None

def segment_buyer(assessment:dict|None)->dict:
    if not assessment:
        return {"segment":"unassessed","score":None,"signals":"No buyer evidence assessment is recorded."}
    score=float(assessment.get("buyer_likelihood_score",0) or 0)
    if score>=40 and int(assessment.get("buyer_signal_count",0) or 0)>=2:
        segment="strong_demand_signals"
    elif score>=15 and int(assessment.get("buyer_signal_count",0) or 0)>0:
        segment="developing_demand_signals"
    elif int(assessment.get("buyer_signal_count",0) or 0)>0:
        segment="emerging_demand_signals"
    else:
        segment="no_recorded_demand_signals"
    return {"segment":segment,"score":round(score,1),
      "signals":assessment.get("buyer_likelihood","no_evidence"),
      "limitations":"Demand signals do not establish budget, procurement authority, intent to buy or a sales opportunity."}

def forecast_by_currency(rows:list[dict])->dict:
    totals={}
    for row in rows:
        currency=row["currency"].strip()
        value=Decimal(str(row["estimated_value"] or "0"))
        weight=Decimal(str(STAGE_WEIGHTS[row["stage"]]))
        item=totals.setdefault(currency,{"pipeline_value":Decimal("0"),"weighted_value":Decimal("0"),"opportunity_count":0})
        item["pipeline_value"]+=value
        item["weighted_value"]+=value*weight
        item["opportunity_count"]+=1
    return {currency:{"pipeline_value":str(v["pipeline_value"].quantize(Decimal("0.01"))),
       "weighted_value":str(v["weighted_value"].quantize(Decimal("0.01"))),
       "opportunity_count":v["opportunity_count"]} for currency,v in totals.items()}

async def pool_for(request:Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"commerce_database_unavailable"})
    return pool

@router.get("/buyers")
async def buyer_intelligence(request:Request,country_code:str|None=Query(default=None,pattern=r"^[A-Z]{2}$"),
    sector:str|None=Query(default=None,min_length=2,max_length=120),
    segment:str|None=Query(default=None,pattern=r"^(unassessed|strong_demand_signals|developing_demand_signals|emerging_demand_signals|no_recorded_demand_signals)$"),
    limit:int=Query(default=100,ge=1,le=250),subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT p.prospect_id::text,p.legal_name,p.country_code,p.website,p.sectors,p.verification_status,
          (SELECT a.assessment FROM commerce_qualification_assessments a WHERE a.prospect_id=p.prospect_id AND a.owner_subject=p.owner_subject ORDER BY a.created_at DESC LIMIT 1) AS assessment
          FROM commerce_prospects p WHERE p.owner_subject=$1 AND p.organisation_role='buyer'
          AND ($2::text IS NULL OR p.country_code=$2)
          AND ($3::text IS NULL OR EXISTS(SELECT 1 FROM jsonb_array_elements_text(p.sectors) s WHERE lower(s)=lower($3)))
          ORDER BY p.created_at DESC LIMIT $4""",subject,country_code,sector,limit)
    items=[]
    for row in rows:
        assessment=row["assessment"]
        if isinstance(assessment,str):
            import json
            try: assessment=json.loads(assessment)
            except ValueError: assessment=None
        intel=segment_buyer(assessment)
        if segment and intel["segment"]!=segment: continue
        items.append({"prospect_id":row["prospect_id"],"legal_name":row["legal_name"],
          "country_code":row["country_code"].strip(),"website":row["website"],"sectors":row["sectors"],
          "verification_status":row["verification_status"],**intel})
    return {"items":items,"count":len(items),"message":"Buyer segments reflect recorded evidence only, not confirmed purchase intent."}

@router.post("/prospects/{prospect_id}/activities",status_code=201)
async def create_account_activity(prospect_id:uuid.UUID,payload:AccountActivityCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        async with con.transaction():
            exists=await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_prospects WHERE prospect_id=$1 AND owner_subject=$2)",prospect_id,subject)
            if not exists: raise HTTPException(404,detail={"code":"prospect_not_found"})
            if payload.opportunity_id:
                ok=await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_opportunities WHERE opportunity_id=$1 AND prospect_id=$2 AND owner_subject=$3)",payload.opportunity_id,prospect_id,subject)
                if not ok: raise HTTPException(404,detail={"code":"opportunity_not_found_for_account"})
            occurred=payload.occurred_at or datetime.now(timezone.utc)
            row=await con.fetchrow("""INSERT INTO commerce_account_activities(owner_subject,prospect_id,opportunity_id,activity_type,subject,notes,occurred_at,next_action,next_action_due)
            VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9)
            RETURNING activity_id::text,prospect_id::text,opportunity_id::text,activity_type,subject,notes,occurred_at,next_action,next_action_due,created_at""",
            subject,prospect_id,payload.opportunity_id,payload.activity_type,payload.subject,payload.notes,occurred,payload.next_action,payload.next_action_due)
    return {**dict(row),"occurred_at":row["occurred_at"].isoformat(),"next_action_due":row["next_action_due"].isoformat() if row["next_action_due"] else None,"created_at":row["created_at"].isoformat()}

@router.get("/prospects/{prospect_id}/activities")
async def list_account_activities(prospect_id:uuid.UUID,request:Request,limit:int=Query(default=100,ge=1,le=250),subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT a.activity_id::text,a.opportunity_id::text,a.activity_type,a.subject,a.notes,a.occurred_at,a.next_action,a.next_action_due,a.created_at
        FROM commerce_account_activities a JOIN commerce_prospects p ON p.prospect_id=a.prospect_id
        WHERE a.prospect_id=$1 AND a.owner_subject=$2 AND p.owner_subject=$2 ORDER BY a.occurred_at DESC LIMIT $3""",prospect_id,subject,limit)
    return {"items":[{**dict(r),"occurred_at":r["occurred_at"].isoformat(),"next_action_due":r["next_action_due"].isoformat() if r["next_action_due"] else None,"created_at":r["created_at"].isoformat()} for r in rows]}

@router.get("/sales-forecast")
async def sales_forecast(request:Request,venture:str|None=Query(default=None,max_length=120),subject:str=Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT currency,stage,estimated_value::text FROM commerce_opportunities
        WHERE owner_subject=$1 AND direction='sales' AND ($2::text IS NULL OR venture=$2)""",subject,venture)
    data=[{"currency":r["currency"],"stage":r["stage"],"estimated_value":r["estimated_value"]} for r in rows]
    return {"by_currency":forecast_by_currency(data),"stage_weights":STAGE_WEIGHTS,
      "method":"Estimated opportunity value multiplied by a configurable internal stage weight.",
      "limitations":["Weights are illustrative planning assumptions, not empirically calibrated win probabilities.",
        "Currencies are reported separately and are not converted.",
        "Only manually entered sales opportunities are included; this is not booked revenue or a financial forecast."]}
