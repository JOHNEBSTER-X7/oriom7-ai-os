"""ORIOM7 enterprise workspaces, scoped API credentials and usage ledger."""
from __future__ import annotations
import hashlib, hmac, os, secrets
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/enterprise",tags=["enterprise"])

def _pool(request:Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"database_not_configured"})
    return pool

def _pepper()->bytes:
    value=os.getenv("ORIOM7_API_KEY_PEPPER")
    if not value: raise HTTPException(503,detail={"code":"api_key_issuance_not_configured"})
    return value.encode()

def _digest(token:str)->str:
    return hmac.new(_pepper(),token.encode(),hashlib.sha256).hexdigest()

async def _membership(c,org_id:str,subject:str,roles:set[str]|None=None):
    row=await c.fetchrow("SELECT role FROM oriom7_org_members WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'",org_id,subject)
    if not row: raise HTTPException(403,detail={"code":"organisation_access_denied"})
    if roles and row["role"] not in roles: raise HTTPException(403,detail={"code":"organisation_role_required"})
    return row["role"]

class OrgCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name:str=Field(min_length=2,max_length=120)
    slug:str=Field(min_length=2,max_length=60,pattern="^[a-z0-9]+(?:-[a-z0-9]+)*$")

class MemberAdd(BaseModel):
    model_config=ConfigDict(extra="forbid")
    subject_id:str=Field(min_length=2,max_length=200)
    role:str=Field(default="member",pattern="^(admin|member|billing)$")

class KeyCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name:str=Field(min_length=2,max_length=100)
    scopes:list[str]=Field(default_factory=lambda:["prompt:read"],min_length=1,max_length=10)

@router.get("/plans")
async def plans(_subject:str=Depends(authenticated_subject)):
    return {"plans":[
        {"id":"free","name":"Free","monthly_included_requests":1000,"workspaces":1,"api_access":False},
        {"id":"builder","name":"Builder","monthly_included_requests":25000,"workspaces":3,"api_access":True},
        {"id":"pro","name":"Pro","monthly_included_requests":150000,"workspaces":10,"api_access":True},
        {"id":"enterprise","name":"Enterprise","monthly_included_requests":None,"workspaces":None,"api_access":True}
    ],"note":"Illustrative plan catalogue only; billing enforcement and live subscription state are not yet connected."}

@router.post("/organisations")
async def create_org(payload:OrgCreate,request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as c:
        try:
            async with c.transaction():
                org=await c.fetchrow("""INSERT INTO oriom7_organisations(name,slug,created_by)
                    VALUES($1,$2,$3) RETURNING org_id::text,name,slug,created_at""",payload.name,payload.slug,subject)
                await c.execute("""INSERT INTO oriom7_org_members(org_id,subject_id,role,status)
                    VALUES($1::uuid,$2,'owner','active')""",org["org_id"],subject)
        except Exception as exc:
            if "unique" in str(exc).lower():
                raise HTTPException(409,detail={"code":"organisation_slug_taken"}) from exc
            raise
    return {"organisation":dict(org)}

@router.get("/organisations")
async def list_orgs(request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as c:
        rows=await c.fetch("""SELECT o.org_id::text,o.name,o.slug,m.role,o.created_at
            FROM oriom7_organisations o JOIN oriom7_org_members m USING(org_id)
            WHERE m.subject_id=$1 AND m.status='active' ORDER BY o.created_at DESC""",subject)
    return {"organisations":[dict(x) for x in rows]}

@router.get("/organisations/{org_id}/members")
async def members(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as c:
        await _membership(c,org_id,subject)
        rows=await c.fetch("""SELECT subject_id,role,status,joined_at FROM oriom7_org_members
            WHERE org_id=$1::uuid ORDER BY joined_at""",org_id)
    return {"members":[dict(x) for x in rows]}

@router.post("/organisations/{org_id}/members")
async def add_member(org_id:str,payload:MemberAdd,request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as c:
        await _membership(c,org_id,subject,{"owner","admin"})
        await c.execute("""INSERT INTO oriom7_org_members(org_id,subject_id,role,status)
            VALUES($1::uuid,$2,$3,'active')
            ON CONFLICT(org_id,subject_id) DO UPDATE SET role=EXCLUDED.role,status='active'""",
            org_id,payload.subject_id,payload.role)
    return {"added":True,"role":payload.role,"note":"Membership uses the trusted ORIOM7 subject ID; invitation email delivery is not included."}

@router.post("/organisations/{org_id}/api-keys")
async def create_key(org_id:str,payload:KeyCreate,request:Request,subject:str=Depends(authenticated_subject)):
    allowed={"prompt:read","prompt:write","evaluation:run","marketplace:read","growth:read","growth:write","global-scale:read","global-scale:write","portfolio:read","portfolio:write","ai-economics:read","ai-economics:write","agent:read","agent:write","mcp:read","mcp:write","connector:read","connector:write","knowledge:read","knowledge:write","research:read","research:write","company:read","company:write","market:read","market:write","data:read","data:write","patent:read","patent:write","technology:read","technology:write"}
    if not set(payload.scopes)<=allowed: raise HTTPException(422,detail={"code":"unsupported_api_scope"})
    pool=_pool(request)
    token="oriom7_"+secrets.token_urlsafe(32)
    prefix=token[:16]
    async with pool.acquire() as c:
        await _membership(c,org_id,subject,{"owner","admin"})
        row=await c.fetchrow("""INSERT INTO oriom7_api_keys(org_id,created_by,name,key_prefix,key_hash,scopes)
            VALUES($1::uuid,$2,$3,$4,$5,$6::jsonb)
            RETURNING key_id::text,name,key_prefix,scopes,created_at""",
            org_id,subject,payload.name,prefix,_digest(token),__import__("json").dumps(payload.scopes))
    return {"key":dict(row),"secret":token,"warning":"Copy this secret now. It cannot be retrieved again."}

@router.get("/organisations/{org_id}/api-keys")
async def list_keys(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as c:
        await _membership(c,org_id,subject,{"owner","admin"})
        rows=await c.fetch("""SELECT key_id::text,name,key_prefix,scopes,created_at,last_used_at,revoked_at
            FROM oriom7_api_keys WHERE org_id=$1::uuid ORDER BY created_at DESC""",org_id)
    return {"api_keys":[dict(x) for x in rows]}

@router.delete("/organisations/{org_id}/api-keys/{key_id}")
async def revoke_key(org_id:str,key_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as c:
        await _membership(c,org_id,subject,{"owner","admin"})
        row=await c.fetchrow("""UPDATE oriom7_api_keys SET revoked_at=NOW()
            WHERE org_id=$1::uuid AND key_id=$2::uuid AND revoked_at IS NULL
            RETURNING key_id::text""",org_id,key_id)
    if not row: raise HTTPException(404,detail={"code":"active_api_key_not_found"})
    return {"revoked":True,"key_id":row["key_id"]}

@router.get("/organisations/{org_id}/usage")
async def usage(org_id:str,request:Request,subject:str=Depends(authenticated_subject),
                month:str|None=None):
    if month and (len(month)!=7 or month[4]!="-"): raise HTTPException(422,detail={"code":"month_must_be_yyyy_mm"})
    pool=_pool(request)
    async with pool.acquire() as c:
        await _membership(c,org_id,subject)
        row=await c.fetchrow("""SELECT COUNT(*)::bigint AS requests,
            COALESCE(SUM(input_tokens),0)::bigint AS input_tokens,
            COALESCE(SUM(output_tokens),0)::bigint AS output_tokens,
            COALESCE(SUM(cost_microusd),0)::bigint AS cost_microusd
            FROM oriom7_usage_events WHERE org_id=$1::uuid
            AND ($2::text IS NULL OR to_char(created_at,'YYYY-MM')=$2)""",org_id,month)
    return {"usage":dict(row),"currency":"USD","cost_precision":"microdollars",
            "note":"Usage is reported from recorded events; automatic request metering is a subsequent integration step."}
