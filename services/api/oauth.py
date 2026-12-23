"""ORIOM7 confidential OAuth client registration and client-credentials token service.

This module intentionally implements machine-to-machine client_credentials only.
It is not an interactive end-user authorisation-code server.
"""
from __future__ import annotations
import hashlib, hmac, json, os, secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/oauth", tags=["oauth"])
SCOPES = {"prompt:read"}
TOKEN_TTL_SECONDS = 900

def _pool(request: Request):
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None: raise HTTPException(503, detail={"code":"database_not_configured"})
    return pool

def _pepper() -> bytes:
    value = os.getenv("ORIOM7_OAUTH_SECRET_PEPPER") or os.getenv("ORIOM7_API_KEY_PEPPER")
    if not value: raise HTTPException(503, detail={"code":"oauth_secret_storage_not_configured"})
    return value.encode()

def _hash(value: str) -> str:
    return hmac.new(_pepper(), value.encode(), hashlib.sha256).hexdigest()

async def _role(conn, org_id: str, subject: str, roles: set[str] | None = None):
    row = await conn.fetchrow("SELECT role FROM oriom7_org_members WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'",org_id,subject)
    if not row or (roles and row["role"] not in roles):
        raise HTTPException(403,detail={"code":"organisation_role_required"})
    return row["role"]

class ClientCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name:str=Field(min_length=2,max_length=120)
    scopes:list[str]=Field(min_length=1,max_length=8)
    redirect_uris:list[str]=Field(default_factory=list,max_length=10)

def _validate_redirects(uris:list[str]):
    from urllib.parse import urlparse
    for uri in uris:
        p=urlparse(uri)
        if not p.scheme or not p.netloc or p.username or p.password or p.fragment:
            raise HTTPException(422,detail={"code":"invalid_redirect_uri"})
        if p.scheme!="https" and not (p.scheme=="http" and p.hostname in {"localhost","127.0.0.1","[::1]"}):
            raise HTTPException(422,detail={"code":"redirect_uri_must_use_https"})

async def _audit(conn,org_id,subject,event,resource_type,resource_id,metadata=None):
    await conn.execute("""INSERT INTO oriom7_security_audit_events(org_id,actor_subject,event_type,resource_type,resource_id,metadata)
        VALUES($1::uuid,$2,$3,$4,$5,$6::jsonb)""",org_id,subject,event,resource_type,resource_id,json.dumps(metadata or {}))

@router.post("/organisations/{org_id}/clients")
async def create_client(org_id:str,payload:ClientCreate,request:Request,subject:str=Depends(authenticated_subject)):
    if not set(payload.scopes)<=SCOPES: raise HTTPException(422,detail={"code":"unsupported_oauth_scope"})
    _validate_redirects(payload.redirect_uris)
    client_id="oriom7_client_"+secrets.token_urlsafe(18)
    secret="oriom7_secret_"+secrets.token_urlsafe(36)
    pool=_pool(request)
    async with pool.acquire() as c:
        await _role(c,org_id,subject,{"owner","admin"})
        await c.execute("""INSERT INTO oriom7_oauth_clients(client_id,org_id,created_by,name,client_secret_hash,redirect_uris,allowed_scopes)
            VALUES($1,$2::uuid,$3,$4,$5,$6::jsonb,$7::jsonb)""",
            client_id,org_id,subject,payload.name,_hash(secret),json.dumps(payload.redirect_uris),json.dumps(payload.scopes))
        await _audit(c,org_id,subject,"oauth.client.created","oauth_client",client_id,{"scopes":payload.scopes})
    return {"client":{"client_id":client_id,"name":payload.name,"scopes":payload.scopes,"redirect_uris":payload.redirect_uris,"status":"active"},
            "client_secret":secret,"warning":"Client secret is shown once. Store it in a server-side secret manager."}

@router.get("/organisations/{org_id}/clients")
async def list_clients(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as c:
        await _role(c,org_id,subject)
        rows=await c.fetch("""SELECT client_id,name,allowed_scopes AS scopes,redirect_uris,status,created_at,last_used_at
            FROM oriom7_oauth_clients WHERE org_id=$1::uuid ORDER BY created_at DESC""",org_id)
    return {"clients":[dict(r) for r in rows]}

@router.post("/organisations/{org_id}/clients/{client_id}/rotate-secret")
async def rotate_secret(org_id:str,client_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    secret="oriom7_secret_"+secrets.token_urlsafe(36); pool=_pool(request)
    async with pool.acquire() as c:
        await _role(c,org_id,subject,{"owner","admin"})
        row=await c.fetchrow("""UPDATE oriom7_oauth_clients SET client_secret_hash=$3,updated_at=NOW()
            WHERE org_id=$1::uuid AND client_id=$2 AND status='active' RETURNING client_id""",org_id,client_id,_hash(secret))
        if not row: raise HTTPException(404,detail={"code":"active_oauth_client_not_found"})
        await c.execute("UPDATE oriom7_oauth_access_tokens SET revoked_at=NOW() WHERE client_id=$1 AND revoked_at IS NULL",client_id)
        await _audit(c,org_id,subject,"oauth.client.secret_rotated","oauth_client",client_id)
    return {"client_id":client_id,"client_secret":secret,"warning":"Previous secret and all active access tokens have been invalidated."}

@router.delete("/organisations/{org_id}/clients/{client_id}")
async def revoke_client(org_id:str,client_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as c:
        await _role(c,org_id,subject,{"owner","admin"})
        row=await c.fetchrow("""UPDATE oriom7_oauth_clients SET status='revoked',updated_at=NOW()
            WHERE org_id=$1::uuid AND client_id=$2 AND status='active' RETURNING client_id""",org_id,client_id)
        if not row: raise HTTPException(404,detail={"code":"active_oauth_client_not_found"})
        await c.execute("UPDATE oriom7_oauth_access_tokens SET revoked_at=NOW() WHERE client_id=$1 AND revoked_at IS NULL",client_id)
        await _audit(c,org_id,subject,"oauth.client.revoked","oauth_client",client_id)
    return {"revoked":True,"client_id":client_id}

@router.post("/token")
async def token(request:Request,authorization:str|None=Header(default=None)):
    if request.headers.get("content-type","").split(";",1)[0].lower()!="application/x-www-form-urlencoded":
        raise HTTPException(415,detail={"error":"unsupported_media_type"})
    raw=(await request.body()).decode("utf-8","strict")
    form=parse_qs(raw,keep_blank_values=True)
    grant=form.get("grant_type",[""])[0]
    if grant!="client_credentials": raise HTTPException(400,detail={"error":"unsupported_grant_type"})
    client_id=form.get("client_id",[""])[0]; client_secret=form.get("client_secret",[""])[0]
    if authorization and authorization.lower().startswith("basic "):
        import base64
        try: client_id,client_secret=base64.b64decode(authorization[6:]).decode().split(":",1)
        except Exception: raise HTTPException(401,detail={"error":"invalid_client"})
    if not client_id or not client_secret: raise HTTPException(401,detail={"error":"invalid_client"},headers={"WWW-Authenticate":"Basic"})
    requested=set(form.get("scope",[""])[0].split())
    pool=_pool(request)
    async with pool.acquire() as c:
        row=await c.fetchrow("""SELECT client_id,org_id::text,created_by,client_secret_hash,allowed_scopes,status
            FROM oriom7_oauth_clients WHERE client_id=$1""",client_id)
        if not row or row["status"]!="active" or not hmac.compare_digest(row["client_secret_hash"].strip(),_hash(client_secret)):
            raise HTTPException(401,detail={"error":"invalid_client"},headers={"WWW-Authenticate":"Basic"})
        allowed=row["allowed_scopes"] if isinstance(row["allowed_scopes"],list) else json.loads(row["allowed_scopes"])
        scopes=requested or set(allowed)
        if not scopes or not scopes<=set(allowed): raise HTTPException(400,detail={"error":"invalid_scope"})
        access="oriom7_oauth_"+secrets.token_urlsafe(36)
        expires=datetime.now(timezone.utc)+timedelta(seconds=TOKEN_TTL_SECONDS)
        await c.execute("""INSERT INTO oriom7_oauth_access_tokens(client_id,token_hash,scopes,expires_at)
            VALUES($1,$2,$3::jsonb,$4)""",client_id,_hash(access),json.dumps(sorted(scopes)),expires)
        await c.execute("UPDATE oriom7_oauth_clients SET last_used_at=NOW() WHERE client_id=$1",client_id)
        await _audit(c,row["org_id"],row["created_by"],"oauth.token.issued","oauth_client",client_id,{"scopes":sorted(scopes)})
    return {"access_token":access,"token_type":"Bearer","expires_in":TOKEN_TTL_SECONDS,"scope":" ".join(sorted(scopes))}

@router.post("/revoke")
async def revoke_token(request:Request,authorization:str|None=Header(default=None)):
    form=parse_qs((await request.body()).decode("utf-8","strict"),keep_blank_values=True)
    value=form.get("token",[""])[0]
    client_id=form.get("client_id",[""])[0]
    client_secret=form.get("client_secret",[""])[0]
    if authorization and authorization.lower().startswith("basic "):
        import base64
        try: client_id,client_secret=base64.b64decode(authorization[6:]).decode().split(":",1)
        except Exception: raise HTTPException(401,detail={"error":"invalid_client"})
    if not value or not client_id or not client_secret: raise HTTPException(401,detail={"error":"invalid_client"})
    pool=_pool(request)
    async with pool.acquire() as c:
        client=await c.fetchrow("SELECT client_secret_hash FROM oriom7_oauth_clients WHERE client_id=$1 AND status='active'",client_id)
        if not client or not hmac.compare_digest(client["client_secret_hash"].strip(),_hash(client_secret)):
            raise HTTPException(401,detail={"error":"invalid_client"})
        await c.execute("UPDATE oriom7_oauth_access_tokens SET revoked_at=NOW() WHERE token_hash=$1 AND client_id=$2 AND revoked_at IS NULL",_hash(value),client_id)
    return {"revoked":True}

@router.get("/organisations/{org_id}/audit-events")
async def audit_events(org_id:str,request:Request,limit:int=50,subject:str=Depends(authenticated_subject)):
    if limit<1 or limit>100: raise HTTPException(422,detail={"code":"limit_must_be_between_1_and_100"})
    pool=_pool(request)
    async with pool.acquire() as c:
        await _role(c,org_id,subject,{"owner","admin"})
        rows=await c.fetch("SELECT audit_id::text,event_type,resource_type,resource_id,metadata,created_at FROM oriom7_security_audit_events WHERE org_id=$1::uuid ORDER BY created_at DESC LIMIT $2",org_id,limit)
    return {"events":[dict(r) for r in rows],"count":len(rows)}
