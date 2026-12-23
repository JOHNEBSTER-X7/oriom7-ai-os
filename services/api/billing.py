"""ORIOM7 organisation subscription checkout and Stripe billing webhook."""
from __future__ import annotations
import hashlib,hmac,json,os,time
import httpx
from fastapi import APIRouter,Depends,Header,HTTPException,Request
from pydantic import BaseModel,ConfigDict,Field
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/billing",tags=["billing"])
PLANS={"builder":("price_builder","Builder"),"pro":("price_pro","Pro"),"enterprise":("price_enterprise","Enterprise")}
def _pool(request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"database_not_configured"})
    return pool
class Checkout(BaseModel):
    model_config=ConfigDict(extra="forbid")
    org_id:str=Field(min_length=36,max_length=36)
    plan_id:str=Field(pattern="^(builder|pro|enterprise)$")
@router.post("/checkout")
async def create_checkout(payload:Checkout,request:Request,subject:str=Depends(authenticated_subject)):
    secret=os.getenv("STRIPE_SECRET_KEY"); price=os.getenv("ORIOM7_STRIPE_PRICE_"+payload.plan_id.upper())
    if not secret or not price: raise HTTPException(503,detail={"code":"billing_plan_not_configured"})
    success=os.getenv("ORIOM7_BILLING_SUCCESS_URL"); cancel=os.getenv("ORIOM7_BILLING_CANCEL_URL")
    if not success or not cancel: raise HTTPException(503,detail={"code":"billing_return_urls_not_configured"})
    pool=_pool(request)
    async with pool.acquire() as c:
        role=await c.fetchval("""SELECT role FROM oriom7_org_members WHERE org_id=$1::uuid
            AND subject_id=$2 AND status='active'""",payload.org_id,subject)
        if role not in ("owner","admin","billing"): raise HTTPException(403,detail={"code":"billing_role_required"})
        org=await c.fetchrow("SELECT stripe_customer_id FROM oriom7_organisations WHERE org_id=$1::uuid",payload.org_id)
    form={"mode":"subscription","line_items[0][price]":price,"line_items[0][quantity]":"1",
          "success_url":success,"cancel_url":cancel,"metadata[org_id]":payload.org_id,
          "metadata[plan_id]":payload.plan_id}
    if org and org["stripe_customer_id"]: form["customer"]=org["stripe_customer_id"]
    else: form["customer_creation"]="always"
    async with httpx.AsyncClient(timeout=20) as client:
        response=await client.post("https://api.stripe.com/v1/checkout/sessions",auth=(secret,""),data=form)
    if response.status_code>=400: raise HTTPException(502,detail={"code":"stripe_checkout_failed"})
    data=response.json()
    async with pool.acquire() as c:
        await c.execute("""INSERT INTO oriom7_billing_sessions(stripe_session_id,org_id,plan_id,status)
            VALUES($1,$2::uuid,$3,'pending') ON CONFLICT(stripe_session_id) DO NOTHING""",
            data["id"],payload.org_id,payload.plan_id)
    return {"checkout_url":data.get("url"),"session_id":data["id"]}
@router.post("/stripe/webhook")
async def webhook(request:Request,signature:str|None=Header(default=None,alias="Stripe-Signature")):
    secret=os.getenv("STRIPE_WEBHOOK_SECRET")
    if not secret: raise HTTPException(503,detail={"code":"stripe_webhook_not_configured"})
    raw=await request.body()
    try:
        parts=dict(x.split("=",1) for x in (signature or "").split(",") if "=" in x)
        timestamp=parts["t"]
        if abs(int(time.time())-int(timestamp))>300: raise ValueError()
        expected=hmac.new(secret.encode(),timestamp.encode()+b"."+raw,hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected,parts["v1"]): raise ValueError()
        event=json.loads(raw)
    except Exception: raise HTTPException(400,detail={"code":"invalid_stripe_signature"})
    pool=_pool(request); typ=event.get("type"); obj=event.get("data",{}).get("object",{})
    if typ=="checkout.session.completed":
        meta=obj.get("metadata") or {}; org_id=meta.get("org_id"); plan=meta.get("plan_id")
        if org_id and plan in PLANS:
            async with pool.acquire() as c:
                await c.execute("""UPDATE oriom7_organisations SET plan_id=$2,stripe_customer_id=$3,
                    stripe_subscription_id=$4,subscription_status='active',updated_at=NOW()
                    WHERE org_id=$1::uuid""",org_id,plan,obj.get("customer"),obj.get("subscription"))
                await c.execute("UPDATE oriom7_billing_sessions SET status='completed' WHERE stripe_session_id=$1",obj.get("id"))
    elif typ in ("customer.subscription.updated","customer.subscription.deleted"):
        sub_id=obj.get("id"); status=obj.get("status","canceled")
        async with pool.acquire() as c:
            await c.execute("""UPDATE oriom7_organisations SET subscription_status=$2,
                plan_id=CASE WHEN $2 IN ('canceled','unpaid','incomplete_expired') THEN 'free' ELSE plan_id END,
                updated_at=NOW() WHERE stripe_subscription_id=$1""",sub_id,status)
    return {"received":True}
