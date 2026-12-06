"""Evidence-led commercial qualification for GCAOS. Scores are research signals, not certification."""
from __future__ import annotations
import json, uuid
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/commerce", tags=["global-commerce-qualification"])
EvidenceType = Literal["company_registry","regulatory_record","manufacturer_capability","factory_or_facility","product_catalogue","oem_odm_service","authorisation","resale_activity","fleet_or_asset_operation","freight_arrangement","buyer_procurement","data_centre_capacity","gpu_or_ai_deployment","capital_project","procurement_tender","hiring_signal","certification","other"]
SourceGrade = Literal["regulator_or_registry","first_party","reputable_third_party","unassessed"]
Polarity = Literal["supports","contradicts","neutral"]

class EvidenceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evidence_type: EvidenceType
    source_grade: SourceGrade
    polarity: Polarity
    source_url: HttpUrl
    observed_at: datetime
    finding: str = Field(min_length=15, max_length=3000)
    reviewer_note: str = Field(default="", max_length=1200)

WEIGHTS = {"company_registry":2,"regulatory_record":3,"manufacturer_capability":3,"factory_or_facility":3,"product_catalogue":1,"oem_odm_service":2,"authorisation":4,"resale_activity":2,"fleet_or_asset_operation":3,"freight_arrangement":2,"buyer_procurement":3,"data_centre_capacity":3,"gpu_or_ai_deployment":3,"capital_project":2,"procurement_tender":3,"hiring_signal":1,"certification":2,"other":0.5}
MULTIPLIERS = {"regulator_or_registry":1.25,"first_party":1.0,"reputable_third_party":0.75,"unassessed":0.35}
BUYER = {"buyer_procurement","data_centre_capacity","gpu_or_ai_deployment","capital_project","procurement_tender","hiring_signal"}
ROLE = {"manufacturer":{"manufacturer_capability","factory_or_facility","product_catalogue","certification"},"oem_odm":{"oem_odm_service","manufacturer_capability","factory_or_facility"},"authorised_distributor":{"authorisation"},"reseller":{"resale_activity","product_catalogue"},"freight_forwarder":{"freight_arrangement"},"carrier":{"fleet_or_asset_operation","regulatory_record"},"buyer":BUYER}

def score_evidence(items: list[dict], target_role: str) -> dict:
    role_points=buyer_points=0.0
    role_support=role_contradict=buyer_support=0
    for item in items:
        points=WEIGHTS[item["evidence_type"]]*MULTIPLIERS[item["source_grade"]]
        if item["polarity"]=="neutral": continue
        signed=points if item["polarity"]=="supports" else -points
        if item["evidence_type"] in ROLE.get(target_role,set()):
            role_points+=signed
            role_support+=item["polarity"]=="supports"
            role_contradict+=item["polarity"]=="contradicts"
        if item["evidence_type"] in BUYER:
            buyer_points+=signed
            buyer_support+=item["polarity"]=="supports"
    role_score=round(max(0,min(100,role_points*10)),1)
    buyer_score=round(max(0,min(100,buyer_points*8)),1)
    if role_contradict and role_points<=0: status="conflicted"
    elif role_score>=45 and role_support>=2: status="evidence_supported"
    elif role_support or role_contradict: status="needs_review"
    else: status="unassessed"
    likelihood="strong_signals" if buyer_score>=40 and buyer_support>=2 else "some_signals" if buyer_score>=15 and buyer_support else "weak_signals" if buyer_support else "no_evidence"
    auth=[x for x in items if x["evidence_type"]=="authorisation" and x["polarity"]=="supports"]
    auth_status="evidence_supported" if any(x["source_grade"] in ("first_party","regulator_or_registry") for x in auth) else "unverified"
    return {"target_role":target_role,"role_score":role_score,"role_status":status,"buyer_likelihood_score":buyer_score,"buyer_likelihood":likelihood,"authorisation_evidence_status":auth_status,"supporting_evidence_count":role_support,"contradictory_evidence_count":role_contradict,"buyer_signal_count":buyer_support,"assessment_limitations":["Scores reflect only evidence manually recorded in this workspace.","First-party claims are not independently audited.","Authorisation requires direct manufacturer or regulator evidence.","Buyer signals indicate potential demand, not purchasing intent or a contract."]}

async def _pool(request: Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(status_code=503,detail={"code":"commerce_database_unavailable"})
    return pool

@router.post("/prospects/{prospect_id}/evidence",status_code=201)
async def add_prospect_evidence(prospect_id:uuid.UUID,payload:EvidenceCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await _pool(request)
    async with pool.acquire() as con:
        async with con.transaction():
            exists=await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_prospects WHERE prospect_id=$1 AND owner_subject=$2)",prospect_id,subject)
            if not exists: raise HTTPException(404,detail={"code":"prospect_not_found"})
            row=await con.fetchrow("""INSERT INTO commerce_prospect_evidence(owner_subject,prospect_id,evidence_type,source_grade,polarity,source_url,observed_at,finding,reviewer_note) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9) RETURNING evidence_id::text,evidence_type,source_grade,polarity,source_url,observed_at,created_at""",subject,prospect_id,payload.evidence_type,payload.source_grade,payload.polarity,str(payload.source_url),payload.observed_at,payload.finding,payload.reviewer_note)
            await con.execute("UPDATE commerce_prospects SET verification_status='needs_review' WHERE prospect_id=$1 AND owner_subject=$2 AND verification_status='unverified'",prospect_id,subject)
    return {"evidence_id":row["evidence_id"],"prospect_id":str(prospect_id),"evidence_type":row["evidence_type"],"source_grade":row["source_grade"],"polarity":row["polarity"],"source_url":row["source_url"],"observed_at":row["observed_at"].isoformat(),"created_at":row["created_at"].isoformat()}

@router.get("/prospects/{prospect_id}/evidence")
async def list_prospect_evidence(prospect_id:uuid.UUID,request:Request,limit:int=Query(default=100,ge=1,le=200),subject:str=Depends(authenticated_subject)):
    pool=await _pool(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT e.evidence_id::text,e.evidence_type,e.source_grade,e.polarity,e.source_url,e.observed_at,e.finding,e.reviewer_note,e.created_at FROM commerce_prospect_evidence e JOIN commerce_prospects p ON p.prospect_id=e.prospect_id WHERE e.prospect_id=$1 AND e.owner_subject=$2 AND p.owner_subject=$2 ORDER BY e.observed_at DESC LIMIT $3""",prospect_id,subject,limit)
    return {"items":[{"evidence_id":r["evidence_id"],"evidence_type":r["evidence_type"],"source_grade":r["source_grade"],"polarity":r["polarity"],"source_url":r["source_url"],"observed_at":r["observed_at"].isoformat(),"finding":r["finding"],"reviewer_note":r["reviewer_note"],"created_at":r["created_at"].isoformat()} for r in rows]}

@router.post("/prospects/{prospect_id}/assess")
async def assess_prospect(prospect_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await _pool(request)
    async with pool.acquire() as con:
        prospect=await con.fetchrow("SELECT prospect_id::text,organisation_role FROM commerce_prospects WHERE prospect_id=$1 AND owner_subject=$2",prospect_id,subject)
        if prospect is None: raise HTTPException(404,detail={"code":"prospect_not_found"})
        evidence=await con.fetch("SELECT evidence_type,source_grade,polarity FROM commerce_prospect_evidence WHERE prospect_id=$1 AND owner_subject=$2",prospect_id,subject)
        result=score_evidence([dict(r) for r in evidence],prospect["organisation_role"])
        result.update({"prospect_id":prospect["prospect_id"],"assessed_at":datetime.now(timezone.utc).isoformat()})
        await con.execute("INSERT INTO commerce_qualification_assessments(owner_subject,prospect_id,assessment) VALUES($1,$2,$3::jsonb)",subject,prospect_id,json.dumps(result))
    return result

@router.get("/prospects/{prospect_id}/assessments")
async def list_prospect_assessments(prospect_id:uuid.UUID,request:Request,limit:int=Query(default=20,ge=1,le=100),subject:str=Depends(authenticated_subject)):
    pool=await _pool(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT a.assessment_id::text,a.assessment,a.created_at FROM commerce_qualification_assessments a JOIN commerce_prospects p ON p.prospect_id=a.prospect_id WHERE a.prospect_id=$1 AND a.owner_subject=$2 AND p.owner_subject=$2 ORDER BY a.created_at DESC LIMIT $3""",prospect_id,subject,limit)
    return {"items":[{"assessment_id":r["assessment_id"],"assessment":r["assessment"],"created_at":r["created_at"].isoformat()} for r in rows]}
