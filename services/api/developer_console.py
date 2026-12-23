"""Developer console APIs: usage analytics, webhook endpoint configuration and billing overview.

Webhook delivery is intentionally not performed by request handlers. A separate
outbox worker is required before configured endpoints receive production events.
"""
from __future__ import annotations
import hashlib, hmac, os, secrets
from datetime import date, timedelta
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/developer", tags=["developer-console"])

def _pool(request: Request):
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(503, detail={"code": "database_not_configured"})
    return pool

async def _role(conn, org_id: str, subject: str, roles: set[str] | None = None):
    row = await conn.fetchrow("""SELECT role FROM oriom7_org_members
        WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'""", org_id, subject)
    if not row or (roles and row["role"] not in roles):
        raise HTTPException(403, detail={"code": "organisation_access_denied"})
    return row["role"]

class WebhookCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=100)
    url: str = Field(min_length=12, max_length=2048)
    events: list[str] = Field(min_length=1, max_length=20)

class WebhookUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool

ALLOWED_EVENTS = {"prompt.published", "prompt.purchase.completed", "usage.quota.warning",
                  "subscription.updated", "subscription.deleted"}

def _validate_url(value: str):
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise HTTPException(422, detail={"code": "webhook_requires_https_url"})
    if not set(value_events := []):  # keep URL validation independent of event data
        pass

@router.get("/organisations/{org_id}/overview")
async def overview(org_id: str, request: Request, subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as c:
        await _role(c, org_id, subject)
        org = await c.fetchrow("""SELECT name,slug,plan_id,subscription_status,billing_period_end,
            stripe_customer_id IS NOT NULL AS billing_customer_configured
            FROM oriom7_organisations WHERE org_id=$1::uuid""", org_id)
        if not org:
            raise HTTPException(404, detail={"code": "organisation_not_found"})
        usage = await c.fetchrow("""SELECT COUNT(*)::bigint AS requests,
            COALESCE(SUM(input_tokens),0)::bigint AS input_tokens,
            COALESCE(SUM(output_tokens),0)::bigint AS output_tokens
            FROM oriom7_usage_events WHERE org_id=$1::uuid
            AND created_at >= date_trunc('month',NOW())""", org_id)
        keys = await c.fetchval("SELECT COUNT(*) FROM oriom7_api_keys WHERE org_id=$1::uuid AND revoked_at IS NULL", org_id)
        hooks = await c.fetchval("SELECT COUNT(*) FROM oriom7_webhook_endpoints WHERE org_id=$1::uuid AND enabled=true", org_id)
    return {"organisation": dict(org), "current_month_usage": dict(usage),
            "active_api_keys": keys, "enabled_webhooks": hooks}

@router.get("/organisations/{org_id}/usage/daily")
async def daily_usage(org_id: str, request: Request, days: int = 30,
                      subject: str = Depends(authenticated_subject)):
    if days < 1 or days > 90:
        raise HTTPException(422, detail={"code": "days_must_be_between_1_and_90"})
    pool = _pool(request)
    async with pool.acquire() as c:
        await _role(c, org_id, subject)
        rows = await c.fetch("""SELECT created_at::date AS day, COUNT(*)::bigint AS requests,
            COALESCE(SUM(input_tokens),0)::bigint AS input_tokens,
            COALESCE(SUM(output_tokens),0)::bigint AS output_tokens
            FROM oriom7_usage_events WHERE org_id=$1::uuid
            AND created_at >= CURRENT_DATE - ($2::int - 1)
            GROUP BY created_at::date ORDER BY day""", org_id, days)
    return {"days": days, "series": [dict(r) for r in rows]}

@router.get("/organisations/{org_id}/billing")
async def billing_summary(org_id: str, request: Request, subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as c:
        await _role(c, org_id, subject)
        org = await c.fetchrow("""SELECT plan_id,subscription_status,billing_period_end,
            stripe_customer_id IS NOT NULL AS stripe_customer_configured,
            stripe_subscription_id IS NOT NULL AS subscription_configured
            FROM oriom7_organisations WHERE org_id=$1::uuid""", org_id)
        sessions = await c.fetch("""SELECT stripe_session_id,status,plan_id,created_at
            FROM oriom7_billing_sessions WHERE org_id=$1::uuid ORDER BY created_at DESC LIMIT 20""", org_id)
    return {"subscription": dict(org) if org else None, "recent_checkout_sessions": [dict(x) for x in sessions],
            "invoices": [], "note": "Invoice retrieval and downloadable invoice history are not yet integrated."}

@router.post("/organisations/{org_id}/webhooks")
async def create_webhook(org_id: str, payload: WebhookCreate, request: Request,
                         subject: str = Depends(authenticated_subject)):
    parsed = urlparse(payload.url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise HTTPException(422, detail={"code": "webhook_requires_https_url"})
    if not set(payload.events) <= ALLOWED_EVENTS:
        raise HTTPException(422, detail={"code": "unsupported_webhook_event"})
    secret = "oriom7_whsec_" + secrets.token_urlsafe(32)
    digest = hmac.new(os.getenv("ORIOM7_WEBHOOK_SECRET_PEPPER", os.getenv("ORIOM7_API_KEY_PEPPER", "")).encode(),
                      secret.encode(), hashlib.sha256).hexdigest()
    if not os.getenv("ORIOM7_WEBHOOK_SECRET_PEPPER") and not os.getenv("ORIOM7_API_KEY_PEPPER"):
        raise HTTPException(503, detail={"code": "webhook_secret_storage_not_configured"})
    pool = _pool(request)
    async with pool.acquire() as c:
        await _role(c, org_id, subject, {"owner", "admin"})
        row = await c.fetchrow("""INSERT INTO oriom7_webhook_endpoints
            (org_id,created_by,name,url,events,secret_hash)
            VALUES($1::uuid,$2,$3,$4,$5::jsonb,$6)
            RETURNING webhook_id::text,name,url,events,enabled,created_at""",
            org_id, subject, payload.name, payload.url, __import__("json").dumps(payload.events), digest)
    return {"webhook": dict(row), "signing_secret": secret,
            "warning": "Store this secret securely; it is returned only once. Delivery is not active until the outbox worker is deployed."}

@router.get("/organisations/{org_id}/webhooks")
async def list_webhooks(org_id: str, request: Request, subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as c:
        await _role(c, org_id, subject)
        rows = await c.fetch("""SELECT webhook_id::text,name,url,events,enabled,created_at,updated_at
            FROM oriom7_webhook_endpoints WHERE org_id=$1::uuid ORDER BY created_at DESC""", org_id)
    return {"webhooks": [dict(x) for x in rows]}

@router.patch("/organisations/{org_id}/webhooks/{webhook_id}")
async def set_webhook(org_id: str, webhook_id: str, payload: WebhookUpdate, request: Request,
                      subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as c:
        await _role(c, org_id, subject, {"owner", "admin"})
        row = await c.fetchrow("""UPDATE oriom7_webhook_endpoints SET enabled=$3,updated_at=NOW()
            WHERE org_id=$1::uuid AND webhook_id=$2::uuid
            RETURNING webhook_id::text,enabled""", org_id, webhook_id, payload.enabled)
    if not row:
        raise HTTPException(404, detail={"code": "webhook_not_found"})
    return {"webhook": dict(row)}

@router.delete("/organisations/{org_id}/webhooks/{webhook_id}")
async def delete_webhook(org_id: str, webhook_id: str, request: Request,
                         subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as c:
        await _role(c, org_id, subject, {"owner", "admin"})
        result = await c.execute("DELETE FROM oriom7_webhook_endpoints WHERE org_id=$1::uuid AND webhook_id=$2::uuid",
                                 org_id, webhook_id)
    if result.endswith("0"):
        raise HTTPException(404, detail={"code": "webhook_not_found"})
    return {"deleted": True}
