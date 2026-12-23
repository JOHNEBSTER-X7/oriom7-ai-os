"""API-key authentication, scope checks, plan quotas and usage metering."""
from __future__ import annotations
import hashlib,hmac,os,json
from datetime import datetime,timezone
from fastapi import HTTPException,Request
from starlette.responses import Response

PLAN_LIMITS={"free":1000,"builder":25000,"pro":150000,"enterprise":None}
def _digest(token:str)->str:
    pepper=os.getenv("ORIOM7_API_KEY_PEPPER")
    if not pepper: return ""
    return hmac.new(pepper.encode(),token.encode(),hashlib.sha256).hexdigest()

def _required_scope(path:str,method:str)->str|None:
    if path.startswith("/v1/prompt-catalogue/"): return "prompt:read"
    if path.startswith("/v1/prompt-sources/") or path.startswith("/v1/prompt-discovery/"): return "prompt:write" if method!="GET" else "prompt:read"
    if path.startswith("/v1/prompt-evaluation/"): return "evaluation:run"
    if path.startswith("/v1/marketplace/"): return "marketplace:read"
    if path.startswith("/v1/assistant/"): return "prompt:read"
    return None

async def api_platform_middleware(request:Request,call_next):
    auth=request.headers.get("authorization","")
    if auth.startswith("Bearer oriom7_"):
        pool=getattr(request.app.state,"database_pool",None)
        if pool is None: return Response('{"detail":{"code":"api_key_auth_unavailable"}}',status_code=503,media_type="application/json")
        token=auth[7:].strip()
        digest=_digest(token)
        if not digest: return Response('{"detail":{"code":"api_key_auth_not_configured"}}',status_code=503,media_type="application/json")
        async with pool.acquire() as c:
            row=await c.fetchrow("""SELECT k.key_id::text,k.org_id::text,k.created_by,k.scopes,o.plan_id,
                o.subscription_status,o.billing_period_end
                FROM oriom7_api_keys k JOIN oriom7_organisations o USING(org_id)
                WHERE k.key_hash=$1 AND k.revoked_at IS NULL""",digest)
        if not row:
            return Response('{"detail":{"code":"invalid_api_key"}}',status_code=401,media_type="application/json")
        request.state.user_id=row["created_by"]
        request.state.api_key_id=row["key_id"]
        request.state.api_org_id=row["org_id"]
        scopes=row["scopes"] if isinstance(row["scopes"],list) else (json.loads(row["scopes"]) if isinstance(row["scopes"],str) else [])
        required=_required_scope(request.url.path,request.method)
        if required and required not in scopes:
            return Response('{"detail":{"code":"api_key_scope_insufficient","required_scope":"'+required+'"}}',status_code=403,media_type="application/json")
        plan=row["plan_id"] or "free"
        limit=PLAN_LIMITS.get(plan,1000)
        async with pool.acquire() as c:
            count=await c.fetchval("""SELECT COUNT(*) FROM oriom7_usage_events
                WHERE org_id=$1::uuid AND created_at >= date_trunc('month',NOW())""",row["org_id"])
        if limit is not None and count>=limit:
            return Response('{"detail":{"code":"monthly_request_quota_exceeded","plan":"'+plan+'","limit":'+str(limit)+'}}',status_code=429,media_type="application/json")
        response=await call_next(request)
        if response.status_code<500:
            async with pool.acquire() as c:
                await c.execute("""INSERT INTO oriom7_usage_events(org_id,subject_id,api_key_id,route)
                    VALUES($1::uuid,$2,$3::uuid,$4)""",row["org_id"],row["created_by"],row["key_id"],request.url.path)
                await c.execute("UPDATE oriom7_api_keys SET last_used_at=NOW() WHERE key_id=$1::uuid",row["key_id"])
        return response
    return await call_next(request)
