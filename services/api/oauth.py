"""ORIOM7 OAuth 2.0 confidential clients: client credentials and authorization code + PKCE."""
from __future__ import annotations
import base64, hashlib, hmac, json, os, re, secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse, parse_qsl
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/oauth",tags=["oauth"])
SCOPES={"prompt:read","mcp:read","mcp:write","connector:read","connector:write","knowledge:read","knowledge:write","research:read","research:write","company:read","company:write","market:read","market:write","data:read","data:write","patent:read","patent:write","technology:read","technology:write"}
ACCESS_TTL=900
REFRESH_TTL_DAYS=30
CODE_TTL_SECONDS=300

def _pool(request:Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"database_not_configured"})
    return pool

def _pepper()->bytes:
    value=os.getenv("ORIOM7_OAUTH_SECRET_PEPPER") or os.getenv("ORIOM7_API_KEY_PEPPER")
    if not value: raise HTTPException(503,detail={"code":"oauth_secret_storage_not_configured"})
    return value.encode()

def _hash(value:str)->str:
    return hmac.new(_pepper(),value.encode(),hashlib.sha256).hexdigest()

def _validate_redirects(uris:list[str]):
    for uri in uris:
        p=urlparse(uri)
        if not p.scheme or not p.netloc or p.username or p.password or p.fragment:
            raise HTTPException(422,detail={"code":"invalid_redirect_uri"})
        if p.scheme!="https" and not (p.scheme=="http" and p.hostname in {"localhost","127.0.0.1","::1"}):
            raise HTTPException(422,detail={"code":"redirect_uri_must_use_https"})

def _redirect(uri:str,**params):
    p=urlparse(uri); query=dict(parse_qsl(p.query,keep_blank_values=True)); query.update(params)
    return urlunparse(p._replace(query=urlencode(query)))

async def _role(conn,org_id,subject,roles=None):
    row=await conn.fetchrow("SELECT role FROM oriom7_org_members WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'",org_id,subject)
    if not row or (roles and row["role"] not in roles): raise HTTPException(403,detail={"code":"organisation_role_required"})
    return row["role"]

async def _audit(conn,org_id,subject,event,resource_type,resource_id,metadata=None):
    await conn.execute("""INSERT INTO oriom7_security_audit_events(org_id,actor_subject,event_type,resource_type,resource_id,metadata)
      VALUES($1::uuid,$2,$3,$4,$5,$6::jsonb)""",org_id,subject,event,resource_type,resource_id,json.dumps(metadata or {}))

class ClientCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name:str=Field(min_length=2,max_length=120)
    scopes:list[str]=Field(min_length=1,max_length=8)
    redirect_uris:list[str]=Field(default_factory=list,max_length=10)
    grant_types:list[str]=Field(default_factory=lambda:["client_credentials","authorization_code","refresh_token"],max_length=3)

class ConsentRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    client_id:str=Field(min_length=10,max_length=200)
    redirect_uri:str=Field(min_length=8,max_length=2048)
    response_type:str
    scope:str=Field(min_length=1,max_length=500)
    state:str=Field(min_length=16,max_length=512)
    code_challenge:str=Field(min_length=43,max_length=128)
    code_challenge_method:str
    approved:bool
    request_token:str=Field(min_length=32,max_length=128)

async def _client_auth(conn,client_id,client_secret):
    row=await conn.fetchrow("""SELECT client_id,org_id::text,created_by,client_secret_hash,allowed_scopes,status,grant_types
      FROM oriom7_oauth_clients WHERE client_id=$1""",client_id)
    if not row or row["status"]!="active" or not hmac.compare_digest(row["client_secret_hash"].strip(),_hash(client_secret)):
        raise HTTPException(401,detail={"error":"invalid_client"},headers={"WWW-Authenticate":"Basic"})
    return row

def _client_credentials(authorization,form):
    cid=form.get("client_id",[""])[0]; secret=form.get("client_secret",[""])[0]
    if authorization and authorization.lower().startswith("basic "):
        try: cid,secret=base64.b64decode(authorization[6:],validate=True).decode().split(":",1)
        except Exception: raise HTTPException(401,detail={"error":"invalid_client"})
    if not cid or not secret: raise HTTPException(401,detail={"error":"invalid_client"},headers={"WWW-Authenticate":"Basic"})
    return cid,secret

@router.post("/organisations/{org_id}/clients")
async def create_client(org_id:str,payload:ClientCreate,request:Request,subject:str=Depends(authenticated_subject)):
    if not set(payload.scopes)<=SCOPES: raise HTTPException(422,detail={"code":"unsupported_oauth_scope"})
    if not set(payload.grant_types)<= {"client_credentials","authorization_code","refresh_token"} or not payload.grant_types:
        raise HTTPException(422,detail={"code":"unsupported_grant_type"})
    if "authorization_code" in payload.grant_types and not payload.redirect_uris:
        raise HTTPException(422,detail={"code":"authorization_code_requires_redirect_uri"})
    if "refresh_token" in payload.grant_types and "authorization_code" not in payload.grant_types:
        raise HTTPException(422,detail={"code":"refresh_token_requires_authorization_code"})
    _validate_redirects(payload.redirect_uris)
    cid="oriom7_client_"+secrets.token_urlsafe(18); secret="oriom7_secret_"+secrets.token_urlsafe(36)
    pool=_pool(request)
    async with pool.acquire() as c:
        await _role(c,org_id,subject,{"owner","admin"})
        await c.execute("""INSERT INTO oriom7_oauth_clients(client_id,org_id,created_by,name,client_secret_hash,redirect_uris,allowed_scopes,grant_types)
          VALUES($1,$2::uuid,$3,$4,$5,$6::jsonb,$7::jsonb,$8::jsonb)""",
          cid,org_id,subject,payload.name,_hash(secret),json.dumps(payload.redirect_uris),json.dumps(payload.scopes),json.dumps(payload.grant_types))
        await _audit(c,org_id,subject,"oauth.client.created","oauth_client",cid,{"scopes":payload.scopes,"grant_types":payload.grant_types})
    return {"client":{"client_id":cid,"name":payload.name,"scopes":payload.scopes,"redirect_uris":payload.redirect_uris,"grant_types":payload.grant_types,"status":"active"},
      "client_secret":secret,"warning":"Secret is shown once. Store it in a server-side secret manager."}

@router.get("/organisations/{org_id}/clients")
async def list_clients(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    async with _pool(request).acquire() as c:
        await _role(c,org_id,subject)
        rows=await c.fetch("SELECT client_id,name,allowed_scopes AS scopes,redirect_uris,grant_types,status,created_at,last_used_at FROM oriom7_oauth_clients WHERE org_id=$1::uuid ORDER BY created_at DESC",org_id)
    return {"clients":[dict(r) for r in rows]}

@router.post("/organisations/{org_id}/clients/{client_id}/rotate-secret")
async def rotate_secret(org_id:str,client_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    secret="oriom7_secret_"+secrets.token_urlsafe(36)
    async with _pool(request).acquire() as c:
        await _role(c,org_id,subject,{"owner","admin"})
        row=await c.fetchrow("UPDATE oriom7_oauth_clients SET client_secret_hash=$3,updated_at=NOW() WHERE org_id=$1::uuid AND client_id=$2 AND status='active' RETURNING client_id",org_id,client_id,_hash(secret))
        if not row: raise HTTPException(404,detail={"code":"active_oauth_client_not_found"})
        await c.execute("UPDATE oriom7_oauth_access_tokens SET revoked_at=NOW() WHERE client_id=$1 AND revoked_at IS NULL",client_id)
        await c.execute("UPDATE oriom7_oauth_authorization_codes SET consumed_at=NOW() WHERE client_id=$1 AND consumed_at IS NULL",client_id)
        await _audit(c,org_id,subject,"oauth.client.secret_rotated","oauth_client",client_id)
    return {"client_id":client_id,"client_secret":secret}

@router.delete("/organisations/{org_id}/clients/{client_id}")
async def revoke_client(org_id:str,client_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    async with _pool(request).acquire() as c:
        await _role(c,org_id,subject,{"owner","admin"})
        row=await c.fetchrow("UPDATE oriom7_oauth_clients SET status='revoked',updated_at=NOW() WHERE org_id=$1::uuid AND client_id=$2 AND status='active' RETURNING client_id",org_id,client_id)
        if not row: raise HTTPException(404,detail={"code":"active_oauth_client_not_found"})
        await c.execute("UPDATE oriom7_oauth_access_tokens SET revoked_at=NOW() WHERE client_id=$1 AND revoked_at IS NULL",client_id)
        await c.execute("UPDATE oriom7_oauth_authorization_codes SET consumed_at=NOW() WHERE client_id=$1 AND consumed_at IS NULL",client_id)
        await _audit(c,org_id,subject,"oauth.client.revoked","oauth_client",client_id)
    return {"revoked":True,"client_id":client_id}

@router.get("/authorize")
async def authorization_request(client_id:str,redirect_uri:str,response_type:str,scope:str,state:str,
    code_challenge:str,code_challenge_method:str,request:Request,subject:str=Depends(authenticated_subject)):
    if response_type!="code" or not 16<=len(state)<=512 or code_challenge_method!="S256" or not re.fullmatch(r"[A-Za-z0-9_-]{43,128}",code_challenge):
        raise HTTPException(400,detail={"error":"invalid_request"})
    requested=set(scope.split())
    async with _pool(request).acquire() as c:
        client=await c.fetchrow("SELECT name,org_id::text,redirect_uris,allowed_scopes,grant_types,status FROM oriom7_oauth_clients WHERE client_id=$1",client_id)
        if not client or client["status"]!="active": raise HTTPException(400,detail={"error":"invalid_client"})
        redirects=client["redirect_uris"] if isinstance(client["redirect_uris"],list) else json.loads(client["redirect_uris"])
        allowed=client["allowed_scopes"] if isinstance(client["allowed_scopes"],list) else json.loads(client["allowed_scopes"])
        grants=client["grant_types"] if isinstance(client["grant_types"],list) else json.loads(client["grant_types"])
        if redirect_uri not in redirects: raise HTTPException(400,detail={"error":"invalid_redirect_uri"})
        if "authorization_code" not in grants or not requested or not requested<=set(allowed): raise HTTPException(400,detail={"error":"invalid_scope_or_grant"})
        request_token=secrets.token_urlsafe(36)
        await c.execute("""INSERT INTO oriom7_oauth_consent_requests
          (request_hash,client_id,subject_id,redirect_uri,scopes,state,code_challenge,code_challenge_method,expires_at)
          VALUES($1,$2,$3,$4,$5::jsonb,$6,$7,'S256',$8)""",
          _hash(request_token),client_id,subject,redirect_uri,json.dumps(sorted(requested)),state,code_challenge,
          datetime.now(timezone.utc)+timedelta(seconds=CODE_TTL_SECONDS))
    return {"consent_required":True,"application":client["name"],"client_id":client_id,"redirect_uri":redirect_uri,
      "response_type":"code","scope":" ".join(sorted(requested)),"state":state,
      "code_challenge":code_challenge,"code_challenge_method":"S256","request_token":request_token,
      "message":"Review the application and approve or deny access."}

@router.post("/authorize/consent")
async def authorization_consent(payload:ConsentRequest,request:Request,subject:str=Depends(authenticated_subject)):
    if payload.response_type!="code" or payload.code_challenge_method!="S256" or not re.fullmatch(r"[A-Za-z0-9_-]{43,128}",payload.code_challenge):
        raise HTTPException(400,detail={"error":"invalid_request"})
    requested=set(payload.scope.split())
    async with _pool(request).acquire() as c:
        async with c.transaction():
            bound=await c.fetchrow("""UPDATE oriom7_oauth_consent_requests SET consumed_at=NOW()
              WHERE request_hash=$1 AND subject_id=$2 AND consumed_at IS NULL AND expires_at>NOW()
              RETURNING client_id,redirect_uri,scopes,state,code_challenge,code_challenge_method""",
              _hash(payload.request_token),subject)
            if not bound: raise HTTPException(400,detail={"error":"invalid_or_expired_consent_request"})
            bound_scopes=set(bound["scopes"] if isinstance(bound["scopes"],list) else json.loads(bound["scopes"]))
            if (bound["client_id"]!=payload.client_id or bound["redirect_uri"]!=payload.redirect_uri or
                bound["state"]!=payload.state or bound["code_challenge"]!=payload.code_challenge or
                bound["code_challenge_method"]!=payload.code_challenge_method or bound_scopes!=requested):
                raise HTTPException(400,detail={"error":"consent_request_mismatch"})
            client=await c.fetchrow("SELECT name,org_id::text,redirect_uris,allowed_scopes,grant_types,status FROM oriom7_oauth_clients WHERE client_id=$1",payload.client_id)
            if not client or client["status"]!="active": raise HTTPException(400,detail={"error":"invalid_client"})
            redirects=client["redirect_uris"] if isinstance(client["redirect_uris"],list) else json.loads(client["redirect_uris"])
            allowed=client["allowed_scopes"] if isinstance(client["allowed_scopes"],list) else json.loads(client["allowed_scopes"])
            grants=client["grant_types"] if isinstance(client["grant_types"],list) else json.loads(client["grant_types"])
            if payload.redirect_uri not in redirects: raise HTTPException(400,detail={"error":"invalid_redirect_uri"})
            if "authorization_code" not in grants or not requested or not requested<=set(allowed): raise HTTPException(400,detail={"error":"invalid_scope"})
            if not payload.approved:
                await _audit(c,client["org_id"],subject,"oauth.consent.denied","oauth_client",payload.client_id,{"scopes":sorted(requested)})
                return {"approved":False,"redirect_to":_redirect(payload.redirect_uri,error="access_denied",state=payload.state)}
            await c.execute("""INSERT INTO oriom7_oauth_user_consents(client_id,subject_id,scopes,revoked_at)
              VALUES($1,$2,$3::jsonb,NULL) ON CONFLICT(client_id,subject_id) DO UPDATE SET scopes=EXCLUDED.scopes,granted_at=NOW(),revoked_at=NULL""",
              payload.client_id,subject,json.dumps(sorted(requested)))
            code=secrets.token_urlsafe(40); expires=datetime.now(timezone.utc)+timedelta(seconds=CODE_TTL_SECONDS)
            await c.execute("""INSERT INTO oriom7_oauth_authorization_codes(code_hash,client_id,subject_id,redirect_uri,scopes,code_challenge,code_challenge_method,expires_at)
              VALUES($1,$2,$3,$4,$5::jsonb,$6,'S256',$7)""",
              _hash(code),payload.client_id,subject,payload.redirect_uri,json.dumps(sorted(requested)),payload.code_challenge,expires)
            await _audit(c,client["org_id"],subject,"oauth.consent.granted","oauth_client",payload.client_id,{"scopes":sorted(requested)})
    return {"approved":True,"redirect_to":_redirect(payload.redirect_uri,code=code,state=payload.state)}

@router.post("/token")
async def token(request:Request,authorization:str|None=Header(default=None)):
    if request.headers.get("content-type","").split(";",1)[0].lower()!="application/x-www-form-urlencoded":
        raise HTTPException(415,detail={"error":"unsupported_media_type"})
    form=parse_qs((await request.body()).decode("utf-8","strict"),keep_blank_values=True)
    grant=form.get("grant_type",[""])[0]; pool=_pool(request)
    if grant not in {"client_credentials","authorization_code","refresh_token"}: raise HTTPException(400,detail={"error":"unsupported_grant_type"})
    cid,secret=_client_credentials(authorization,form)
    async with pool.acquire() as c:
        async with c.transaction():
            client=await _client_auth(c,cid,secret)
            grants=client["grant_types"] if isinstance(client["grant_types"],list) else json.loads(client["grant_types"])
            allowed=client["allowed_scopes"] if isinstance(client["allowed_scopes"],list) else json.loads(client["allowed_scopes"])
            if grant not in grants and not (grant=="refresh_token" and "authorization_code" in grants):
                raise HTTPException(400,detail={"error":"unauthorized_client"})
            subject=client["created_by"]; scopes=set(form.get("scope",[""])[0].split()) or set(allowed)
            if grant=="authorization_code":
                code=form.get("code",[""])[0]; redirect=form.get("redirect_uri",[""])[0]; verifier=form.get("code_verifier",[""])[0]
                if not code or not redirect or not re.fullmatch(r"[A-Za-z0-9._~-]{43,128}",verifier):
                    raise HTTPException(400,detail={"error":"invalid_grant"})
                row=await c.fetchrow("""UPDATE oriom7_oauth_authorization_codes SET consumed_at=NOW()
                  WHERE code_hash=$1 AND client_id=$2 AND redirect_uri=$3 AND consumed_at IS NULL AND expires_at>NOW()
                  RETURNING subject_id,scopes,code_challenge""",_hash(code),cid,redirect)
                if not row: raise HTTPException(400,detail={"error":"invalid_grant"})
                expected=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
                if not hmac.compare_digest(expected,row["code_challenge"]): raise HTTPException(400,detail={"error":"invalid_grant"})
                scopes=set(row["scopes"] if isinstance(row["scopes"],list) else json.loads(row["scopes"])); subject=row["subject_id"]
                consent=await c.fetchrow("SELECT scopes FROM oriom7_oauth_user_consents WHERE client_id=$1 AND subject_id=$2 AND revoked_at IS NULL",cid,subject)
                consent_scopes=set(consent["scopes"] if isinstance(consent["scopes"],list) else json.loads(consent["scopes"])) if consent else set()
                if not scopes<=consent_scopes: raise HTTPException(400,detail={"error":"consent_revoked"})
            elif grant=="refresh_token":
                refresh=form.get("refresh_token",[""])[0]
                if not refresh: raise HTTPException(400,detail={"error":"invalid_grant"})
                row=await c.fetchrow("""UPDATE oriom7_oauth_access_tokens SET revoked_at=NOW()
                  WHERE refresh_token_hash=$1 AND client_id=$2 AND revoked_at IS NULL AND refresh_expires_at>NOW()
                  RETURNING subject_id,scopes""",_hash(refresh),cid)
                if not row: raise HTTPException(400,detail={"error":"invalid_grant"})
                subject=row["subject_id"]; scopes=set(row["scopes"] if isinstance(row["scopes"],list) else json.loads(row["scopes"]))
                consent=await c.fetchrow("SELECT scopes FROM oriom7_oauth_user_consents WHERE client_id=$1 AND subject_id=$2 AND revoked_at IS NULL",cid,subject)
                consent_scopes=set(consent["scopes"] if consent and isinstance(consent["scopes"],list) else (json.loads(consent["scopes"]) if consent else []))
                if not scopes<=consent_scopes: raise HTTPException(400,detail={"error":"consent_revoked"})
            else:
                if not scopes or not scopes<=set(allowed): raise HTTPException(400,detail={"error":"invalid_scope"})
            access="oriom7_oauth_"+secrets.token_urlsafe(36); refresh_new=secrets.token_urlsafe(48) if grant in {"authorization_code","refresh_token"} else None
            expires=datetime.now(timezone.utc)+timedelta(seconds=ACCESS_TTL)
            await c.execute("""INSERT INTO oriom7_oauth_access_tokens(client_id,token_hash,scopes,expires_at,refresh_token_hash,refresh_expires_at,subject_id)
              VALUES($1,$2,$3::jsonb,$4,$5,$6,$7)""",cid,_hash(access),json.dumps(sorted(scopes)),expires,
              _hash(refresh_new) if refresh_new else None,datetime.now(timezone.utc)+timedelta(days=REFRESH_TTL_DAYS) if refresh_new else None,subject if refresh_new else None)
            await c.execute("UPDATE oriom7_oauth_clients SET last_used_at=NOW() WHERE client_id=$1",cid)
            await _audit(c,client["org_id"],subject,"oauth.token.issued","oauth_client",cid,{"grant_type":grant,"scopes":sorted(scopes)})
    result={"access_token":access,"token_type":"Bearer","expires_in":ACCESS_TTL,"scope":" ".join(sorted(scopes))}
    if refresh_new: result["refresh_token"]=refresh_new
    return result

@router.post("/revoke")
async def revoke_token(request:Request,authorization:str|None=Header(default=None)):
    if request.headers.get("content-type","").split(";",1)[0].lower()!="application/x-www-form-urlencoded":
        raise HTTPException(415,detail={"error":"unsupported_media_type"})
    form=parse_qs((await request.body()).decode("utf-8","strict"),keep_blank_values=True); value=form.get("token",[""])[0]
    if not value: raise HTTPException(400,detail={"error":"invalid_request"})
    cid,secret=_client_credentials(authorization,form)
    async with _pool(request).acquire() as c:
        await _client_auth(c,cid,secret)
        await c.execute("UPDATE oriom7_oauth_access_tokens SET revoked_at=NOW() WHERE client_id=$1 AND (token_hash=$2 OR refresh_token_hash=$2) AND revoked_at IS NULL",cid,_hash(value))
    return {"revoked":True}

@router.get("/organisations/{org_id}/audit-events")
async def audit_events(org_id:str,request:Request,limit:int=50,subject:str=Depends(authenticated_subject)):
    if limit<1 or limit>100: raise HTTPException(422,detail={"code":"limit_must_be_between_1_and_100"})
    async with _pool(request).acquire() as c:
        await _role(c,org_id,subject,{"owner","admin"})
        rows=await c.fetch("SELECT audit_id::text,event_type,resource_type,resource_id,metadata,created_at FROM oriom7_security_audit_events WHERE org_id=$1::uuid ORDER BY created_at DESC LIMIT $2",org_id,limit)
    return {"events":[dict(r) for r in rows],"count":len(rows)}

@router.delete("/organisations/{org_id}/clients/{client_id}/consent")
async def revoke_user_consent(org_id:str,client_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    async with _pool(request).acquire() as c:
        row=await c.fetchrow("UPDATE oriom7_oauth_user_consents s SET revoked_at=NOW() FROM oriom7_oauth_clients k WHERE s.client_id=k.client_id AND k.org_id=$1::uuid AND k.client_id=$2 AND s.subject_id=$3 AND s.revoked_at IS NULL RETURNING s.client_id",org_id,client_id,subject)
        if not row: raise HTTPException(404,detail={"code":"active_consent_not_found"})
        await c.execute("UPDATE oriom7_oauth_access_tokens SET revoked_at=NOW() WHERE client_id=$1 AND subject_id=$2 AND revoked_at IS NULL",client_id,subject)
        await _audit(c,org_id,subject,"oauth.consent.revoked","oauth_client",client_id)
    return {"revoked":True}
