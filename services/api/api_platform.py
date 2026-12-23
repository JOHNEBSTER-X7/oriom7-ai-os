"""API-key and OAuth access-token authentication, scope checks and usage metering."""
from __future__ import annotations
import hashlib,hmac,os,json
from fastapi import Request
from starlette.responses import Response

PLAN_LIMITS={"free":1000,"builder":25000,"pro":150000,"enterprise":None}
def _digest(token:str)->str:
    pepper=os.getenv("ORIOM7_API_KEY_PEPPER")
    if not pepper: return ""
    return hmac.new(pepper.encode(),token.encode(),hashlib.sha256).hexdigest()
def _oauth_digest(token:str)->str:
    pepper=os.getenv("ORIOM7_OAUTH_SECRET_PEPPER") or os.getenv("ORIOM7_API_KEY_PEPPER")
    if not pepper: return ""
    return hmac.new(pepper.encode(),token.encode(),hashlib.sha256).hexdigest()
def _required_scope(path:str,method:str)->str|None:
    if path.startswith("/v1/prompt-catalogue/"): return "prompt:read"
    if path.startswith("/v1/prompt-sources/") or path.startswith("/v1/prompt-discovery/"): return "prompt:write" if method!="GET" else "prompt:read"
    if path.startswith("/v1/prompt-evaluation/"): return "evaluation:run"
    if path.startswith("/v1/marketplace/"): return "marketplace:read"
    if path.startswith("/v1/assistant/"): return "prompt:read"
    if path.startswith("/v1/growth/"): return "growth:read" if method == "GET" else "growth:write"
    if path.startswith("/v1/global-scale/"):
        if "/business-units" in path or "/markets" in path or "/capacity-plans" in path or "/portfolio-overview" in path:
            return "portfolio:read" if method == "GET" else "portfolio:write"
        return "global-scale:read" if method == "GET" else "global-scale:write"
    if path.startswith("/v1/ai-economics/"):
        return "ai-economics:read" if method == "GET" else "ai-economics:write"
    if path.startswith("/v1/agents/"):
        return "agent:read" if method == "GET" else "agent:write"
    if path.startswith("/v1/mcp/"):
        return "mcp:read" if method == "GET" else "mcp:write"
    if path.startswith("/v1/technology-intelligence/"):
        return "technology:read" if method == "GET" else "technology:write"
    if path.startswith("/v1/patent-intelligence/"):
        return "patent:read" if method == "GET" else "patent:write"
    if path.startswith("/v1/public-data/"):
        return "data:read" if method == "GET" else "data:write"
    if path.startswith("/v1/market-intelligence/"):
        return "market:read" if method == "GET" else "market:write"
    if path.startswith("/v1/company-intelligence/"):
        return "company:read" if method == "GET" else "company:write"
    if path.startswith("/v1/research-intelligence/"):
        return "research:read" if method == "GET" else "research:write"
    if path.startswith("/v1/enterprise-knowledge/"):
        return "knowledge:read" if method == "GET" else "knowledge:write"
    if path.startswith("/v1/connectors/"):
        return "connector:read" if method == "GET" else "connector:write"
    return None
async def api_platform_middleware(request:Request,call_next):
    auth=request.headers.get("authorization","")
    if not auth.startswith("Bearer "): return await call_next(request)
    token=auth[7:].strip()
    is_oauth=token.startswith("oriom7_oauth_")
    is_api=token.startswith("oriom7_") and not is_oauth
    if not (is_api or is_oauth): return await call_next(request)
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: return Response('{"detail":{"code":"api_token_auth_unavailable"}}',status_code=503,media_type="application/json")
    if is_api:
        digest=_digest(token)
        if not digest: return Response('{"detail":{"code":"api_key_auth_not_configured"}}',status_code=503,media_type="application/json")
        async with pool.acquire() as c:
            row=await c.fetchrow("""SELECT k.key_id::text,k.org_id::text,k.created_by,k.scopes,o.plan_id
                FROM oriom7_api_keys k JOIN oriom7_organisations o USING(org_id)
                WHERE k.key_hash=$1 AND k.revoked_at IS NULL""",digest)
        if not row: return Response('{"detail":{"code":"invalid_api_key"}}',status_code=401,media_type="application/json")
        key_id=row["key_id"]; subject=row["created_by"]; org_id=row["org_id"]; raw_scopes=row["scopes"]; plan=row["plan_id"]
    else:
        digest=_oauth_digest(token)
        if not digest: return Response('{"detail":{"code":"oauth_auth_not_configured"}}',status_code=503,media_type="application/json")
        async with pool.acquire() as c:
            row=await c.fetchrow("""SELECT t.token_id::text,t.scopes,c.org_id::text,COALESCE(t.subject_id,c.created_by) AS created_by,o.plan_id
                FROM oriom7_oauth_access_tokens t JOIN oriom7_oauth_clients c USING(client_id)
                JOIN oriom7_organisations o USING(org_id)
                WHERE t.token_hash=$1 AND t.revoked_at IS NULL AND t.expires_at>NOW() AND c.status='active'""",digest)
        if not row: return Response('{"detail":{"code":"invalid_oauth_access_token"}}',status_code=401,media_type="application/json")
        key_id=None; subject=row["created_by"]; org_id=row["org_id"]; raw_scopes=row["scopes"]; plan=row["plan_id"]
    request.state.user_id=subject
    request.state.api_org_id=org_id
    request.state.oauth_client_credentials=is_oauth
    scopes=raw_scopes if isinstance(raw_scopes,list) else (json.loads(raw_scopes) if isinstance(raw_scopes,str) else [])
    required=_required_scope(request.url.path,request.method)
    if required and required not in scopes:
        return Response('{"detail":{"code":"api_token_scope_insufficient","required_scope":"'+required+'"}}',status_code=403,media_type="application/json")
    limit=PLAN_LIMITS.get(plan or "free",1000)
    async with pool.acquire() as c:
        count=await c.fetchval("SELECT COUNT(*) FROM oriom7_usage_events WHERE org_id=$1::uuid AND created_at>=date_trunc('month',NOW())",org_id)
    if limit is not None and count>=limit:
        return Response('{"detail":{"code":"monthly_request_quota_exceeded"}}',status_code=429,media_type="application/json")
    response=await call_next(request)
    if response.status_code<500:
        async with pool.acquire() as c:
            if key_id:
                await c.execute("""INSERT INTO oriom7_usage_events(org_id,subject_id,api_key_id,route)
                    VALUES($1::uuid,$2,$3::uuid,$4)""",org_id,subject,key_id,request.url.path)
                await c.execute("UPDATE oriom7_api_keys SET last_used_at=NOW() WHERE key_id=$1::uuid",key_id)
            else:
                await c.execute("INSERT INTO oriom7_usage_events(org_id,subject_id,route) VALUES($1::uuid,$2,$3)",org_id,subject,request.url.path)
    return response
