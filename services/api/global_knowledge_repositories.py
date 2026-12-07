"""Global multilingual knowledge repositories and accessibility contracts.

Catalog status is an operational planning signal, never a claim of complete coverage.
Source candidates require documented rights and human review before ingestion.
"""
from __future__ import annotations
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/global-knowledge",tags=["global-knowledge-repositories"])

class CountryCatalogCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    country_code:str=Field(pattern=r"^[A-Z]{2}$")
    country_name:str=Field(min_length=2,max_length=160)
    region:str=Field(default="",max_length=100)
    primary_languages:list[str]=Field(default_factory=list,max_length=30)
    coverage_notes:str=Field(default="",max_length=2000)

class LanguageCatalogCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    language_tag:str=Field(min_length=2,max_length=35)
    language_name:str=Field(min_length=2,max_length=120)
    native_name:str=Field(default="",max_length=120)
    script:str=Field(default="",max_length=80)
    text_direction:Literal["ltr","rtl"]="ltr"
    evaluation_notes:str=Field(default="",max_length=2000)

class RepositoryCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    repository_key:str=Field(pattern=r"^[a-z][a-z0-9_]{1,63}$")
    display_name:str=Field(min_length=2,max_length=160)
    domain:str=Field(min_length=2,max_length=80)
    description:str=Field(default="",max_length=2000)
    country_code:str|None=Field(default=None,pattern=r"^[A-Z]{2}$")
    language_tag:str|None=Field(default=None,min_length=2,max_length=35)

class SourceCandidateCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    repository_key:str=Field(pattern=r"^[a-z][a-z0-9_]{1,63}$")
    country_code:str|None=Field(default=None,pattern=r"^[A-Z]{2}$")
    language_tag:str|None=Field(default=None,min_length=2,max_length=35)
    source_name:str=Field(min_length=2,max_length=200)
    source_url:HttpUrl
    publisher:str=Field(default="",max_length=200)
    source_type:Literal["government_registry","official_portal","public_institution","licensed_dataset","publisher","community","partner","other"]="other"
    rights_basis:str=Field(min_length=10,max_length=1200)

class SourceReview(BaseModel):
    model_config=ConfigDict(extra="forbid")
    decision:Literal["accept","reject","needs_rights_review"]
    reviewer_note:str=Field(min_length=5,max_length=2000)

async def get_pool(request:Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"global_knowledge_database_unavailable"})
    return pool

@router.get("/countries")
async def list_countries(request:Request,status_filter:str|None=Query(None,alias="status"),limit:int=Query(250,ge=1,le=500),subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT country_code,country_name,region,status,primary_languages,source_count,
            reviewed_source_count,coverage_notes,last_reviewed_at,updated_at
            FROM oriom7_country_repository_catalog WHERE ($1::text IS NULL OR status=$1)
            ORDER BY country_name LIMIT $2""",status_filter,limit)
    return {"items":[dict(r) for r in rows],"coverage_claim":"catalog_entries_only_not_proof_of_complete_country_data"}

@router.post("/countries",status_code=201)
async def upsert_country(payload:CountryCatalogCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        row=await con.fetchrow("""INSERT INTO oriom7_country_repository_catalog
            (country_code,country_name,region,primary_languages,coverage_notes)
            VALUES($1,$2,$3,$4::jsonb,$5) ON CONFLICT(country_code) DO UPDATE SET
            country_name=EXCLUDED.country_name,region=EXCLUDED.region,primary_languages=EXCLUDED.primary_languages,
            coverage_notes=EXCLUDED.coverage_notes,updated_at=NOW()
            RETURNING country_code,country_name,region,status,primary_languages,coverage_notes,updated_at""",
            payload.country_code,payload.country_name,payload.region,__import__("json").dumps(payload.primary_languages),payload.coverage_notes)
    return dict(row)

@router.get("/languages")
async def list_languages(request:Request,status_filter:str|None=Query(None,alias="status"),limit:int=Query(250,ge=1,le=500),subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT language_tag,language_name,native_name,script,text_direction,status,
            speech_input_available,speech_output_available,evaluation_notes,updated_at
            FROM oriom7_language_catalog WHERE ($1::text IS NULL OR status=$1)
            ORDER BY language_name LIMIT $2""",status_filter,limit)
    return {"items":[dict(r) for r in rows],"coverage_claim":"language_entries_only_speech_support_requires_validated_provider_and_language_evaluation"}

@router.post("/languages",status_code=201)
async def upsert_language(payload:LanguageCatalogCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        row=await con.fetchrow("""INSERT INTO oriom7_language_catalog
            (language_tag,language_name,native_name,script,text_direction,evaluation_notes)
            VALUES($1,$2,$3,$4,$5,$6) ON CONFLICT(language_tag) DO UPDATE SET
            language_name=EXCLUDED.language_name,native_name=EXCLUDED.native_name,script=EXCLUDED.script,
            text_direction=EXCLUDED.text_direction,evaluation_notes=EXCLUDED.evaluation_notes,updated_at=NOW()
            RETURNING language_tag,language_name,native_name,script,text_direction,status,updated_at""",
            payload.language_tag,payload.language_name,payload.native_name,payload.script,payload.text_direction,payload.evaluation_notes)
    return dict(row)

@router.get("/repositories")
async def list_repositories(request:Request,country_code:str|None=Query(None,pattern=r"^[A-Z]{2}$"),
    language_tag:str|None=Query(None,max_length=35),domain:str|None=Query(None,max_length=80),
    limit:int=Query(250,ge=1,le=500),subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT repository_key,display_name,domain,description,country_code,language_tag,status,rights_policy,updated_at
            FROM oriom7_knowledge_repository_catalog WHERE ($1::char(2) IS NULL OR country_code=$1)
            AND ($2::text IS NULL OR language_tag=$2) AND ($3::text IS NULL OR domain=$3)
            ORDER BY domain,display_name LIMIT $4""",country_code,language_tag,domain,limit)
    return {"items":[dict(r) for r in rows]}

@router.post("/repositories",status_code=201)
async def create_repository(payload:RepositoryCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        row=await con.fetchrow("""INSERT INTO oriom7_knowledge_repository_catalog
            (repository_key,display_name,domain,description,country_code,language_tag)
            VALUES($1,$2,$3,$4,$5,$6) RETURNING repository_key,display_name,domain,description,country_code,language_tag,status""",
            payload.repository_key,payload.display_name,payload.domain,payload.description,payload.country_code,payload.language_tag)
    return dict(row)

@router.post("/sources",status_code=201)
async def create_source_candidate(payload:SourceCandidateCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        row=await con.fetchrow("""INSERT INTO oriom7_repository_source_candidates
            (owner_subject,repository_key,country_code,language_tag,source_name,source_url,publisher,source_type,rights_basis)
            VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9)
            RETURNING source_id::text,repository_key,country_code,language_tag,source_name,source_url,publisher,source_type,
            rights_basis,review_status,created_at""",subject,payload.repository_key,payload.country_code,payload.language_tag,
            payload.source_name,str(payload.source_url),payload.publisher,payload.source_type,payload.rights_basis)
    return dict(row)

@router.get("/sources")
async def list_source_candidates(request:Request,review_status:str|None=Query(None,pattern=r"^(pending_review|accepted|rejected|needs_rights_review)$"),
    repository_key:str|None=None,limit:int=Query(100,ge=1,le=250),subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT source_id::text,repository_key,country_code,language_tag,source_name,source_url,publisher,
            source_type,rights_basis,checked_at,review_status,reviewer_note,created_at,updated_at
            FROM oriom7_repository_source_candidates WHERE owner_subject=$1
            AND ($2::text IS NULL OR review_status=$2) AND ($3::text IS NULL OR repository_key=$3)
            ORDER BY created_at DESC LIMIT $4""",subject,review_status,repository_key,limit)
    return {"items":[dict(r) for r in rows]}

@router.post("/sources/{source_id}/review")
async def review_source(source_id:uuid.UUID,payload:SourceReview,request:Request,subject:str=Depends(authenticated_subject)):
    pool=await get_pool(request)
    status={"accept":"accepted","reject":"rejected","needs_rights_review":"needs_rights_review"}[payload.decision]
    async with pool.acquire() as con:
        row=await con.fetchrow("""UPDATE oriom7_repository_source_candidates SET review_status=$3,reviewer_note=$4,
            checked_at=NOW(),updated_at=NOW() WHERE source_id=$1 AND owner_subject=$2 AND review_status='pending_review'
            RETURNING source_id::text,repository_key,review_status,reviewer_note,checked_at""",source_id,subject,status,payload.reviewer_note)
    if row is None: raise HTTPException(404,detail={"code":"pending_source_candidate_not_found"})
    return dict(row)

@router.get("/accessibility-contract")
async def accessibility_contract(subject:str=Depends(authenticated_subject)):
    """Capabilities the UI/orchestrator should implement; no speech or translation provider is called."""
    return {"modes":["text","plain_language","voice_input","speech_output","visual_navigation","picture_supported"],
        "principles":["user_selectable_language","preserve_original_text","show_translation_provenance",
        "audio_alternative_for_important_text","icon_plus_label_not_icon_only","keyboard_and_screen_reader_support",
        "low_bandwidth_progressive_enhancement","never_infer_literacy_or_disability"],
        "provider_execution":"not_connected",
        "speech_support":"only_claim_supported_for_languages_with_validated_catalog_flags",
        "translation_policy":"retain_original_and_label_machine_translation_until_human_review",
        "coverage_note":"This endpoint describes product requirements, not implemented speech, translation or pictorial UI."}
