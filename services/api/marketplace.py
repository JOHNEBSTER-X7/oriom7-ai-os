"""ORIOM7 creator prompt marketplace with Stripe-hosted checkout."""
from __future__ import annotations
import hashlib, hmac, json, os, time
from typing import Any
from urllib.parse import urlencode
import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/marketplace", tags=["prompt-marketplace"])

def _pool(request: Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"database_not_configured"})
    return pool

def _operator(token: str | None):
    expected=os.getenv("ORIOM7_PROMPT_IMPORT_TOKEN")
    if not expected: raise HTTPException(503,detail={"code":"marketplace_review_not_configured"})
    if not token or not hmac.compare_digest(token,expected):
        raise HTTPException(401,detail={"code":"marketplace_review_unauthorised"})

class ListingCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    title:str=Field(min_length=3,max_length=160)
    description:str=Field(min_length=20,max_length=4000)
    prompt_content:str=Field(min_length=30,max_length=20000)
    category:str=Field(min_length=2,max_length=80)
    tags:list[str]=Field(default_factory=list,max_length=20)
    price_currency:str=Field(default="usd",pattern="^[a-z]{3}$")
    price_minor:int=Field(ge=0,le=100000000)
    stripe_price_id:str|None=Field(default=None,max_length=128)
    access_type:str=Field(default="one_time",pattern="^(free|one_time|subscription)$")

class Review(BaseModel):
    model_config=ConfigDict(extra="forbid")
    status:str=Field(pattern="^(published|rejected|draft)$")
    note:str=Field(default="",max_length=1000)

@router.get("/listings")
async def browse(request:Request,q:str="",category:str|None=None,limit:int=20,offset:int=0,
                 _subject:str=Depends(authenticated_subject)):
    if len(q)>200 or not 1<=limit<=100 or not 0<=offset<=100000:
        raise HTTPException(422,detail={"code":"invalid_pagination_or_query"})
    pool=_pool(request)
    async with pool.acquire() as c:
        rows=await c.fetch("""SELECT listing_id::text,creator_subject,title,description,category,tags,
            price_currency,price_minor,access_type,created_at FROM oriom7_marketplace_listings
            WHERE status='published' AND ($1='' OR title ILIKE '%'||$1||'%' OR description ILIKE '%'||$1||'%')
            AND ($2::text IS NULL OR category=$2) ORDER BY created_at DESC LIMIT $3 OFFSET $4""",q,category,limit,offset)
    return {"items":[dict(x) for x in rows],"limit":limit,"offset":offset}

@router.post("/listings")
async def create_listing(payload:ListingCreate,request:Request,subject:str=Depends(authenticated_subject)):
    if payload.access_type=="free" and payload.price_minor!=0:
        raise HTTPException(422,detail={"code":"free_listing_must_have_zero_price"})
    if payload.access_type!="free" and payload.price_minor==0:
        raise HTTPException(422,detail={"code":"paid_listing_requires_nonzero_price"})
    if payload.access_type=="subscription" and not payload.stripe_price_id:
        raise HTTPException(422,detail={"code":"subscription_requires_stripe_price_id"})
    pool=_pool(request)
    async with pool.acquire() as c:
        row=await c.fetchrow("""INSERT INTO oriom7_marketplace_listings
        (creator_subject,title,description,prompt_content,category,tags,price_currency,price_minor,stripe_price_id,access_type,status)
        VALUES($1,$2,$3,$4,$5,$6::jsonb,$7,$8,$9,$10,'draft')
        RETURNING listing_id::text,status,created_at""",subject,payload.title,payload.description,payload.prompt_content,
        payload.category,json.dumps(payload.tags),payload.price_currency,payload.price_minor,payload.stripe_price_id,payload.access_type)
    return {"listing":dict(row),"note":"Listing submitted as draft and requires operator review."}

@router.get("/listings/{listing_id}")
async def listing_detail(listing_id:str,request:Request,_subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as c:
        row=await c.fetchrow("""SELECT listing_id::text,creator_subject,title,description,category,tags,
        price_currency,price_minor,access_type,status,created_at FROM oriom7_marketplace_listings
        WHERE listing_id=$1::uuid AND status='published'""",listing_id)
    if not row: raise HTTPException(404,detail={"code":"listing_not_found"})
    return {"listing":dict(row),"prompt_content_included":False}

@router.post("/listings/{listing_id}/checkout")
async def checkout(listing_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    secret=os.getenv("STRIPE_SECRET_KEY")
    if not secret: raise HTTPException(503,detail={"code":"stripe_not_configured"})
    pool=_pool(request)
    async with pool.acquire() as c:
        row=await c.fetchrow("""SELECT listing_id::text,title,price_currency,price_minor,stripe_price_id,access_type
        FROM oriom7_marketplace_listings WHERE listing_id=$1::uuid AND status='published'""",listing_id)
        if not row: raise HTTPException(404,detail={"code":"listing_not_found"})
        if row["access_type"]=="free": raise HTTPException(400,detail={"code":"free_listing_does_not_need_checkout"})
        if row["access_type"]=="subscription" and row["stripe_price_id"]:
            line={"price":row["stripe_price_id"],"quantity":1}
            mode="subscription"
        else:
            line={"price_data":{"currency":row["price_currency"],"unit_amount":row["price_minor"],
                "product_data":{"name":row["title"]}},"quantity":1}
            mode="payment"
        origin=os.getenv("ORIOM7_MARKETPLACE_SUCCESS_URL")
        cancel=os.getenv("ORIOM7_MARKETPLACE_CANCEL_URL")
        if not origin or not cancel: raise HTTPException(503,detail={"code":"marketplace_return_urls_not_configured"})
        form={"mode":mode,"success_url":origin,"cancel_url":cancel,
              "client_reference_id":subject,"metadata[listing_id]":listing_id,
              "metadata[buyer_subject]":subject,"line_items[0][quantity]":"1"}
        if mode=="subscription": form["line_items[0][price]"]=line["price"]
        else:
            form.update({"line_items[0][price_data][currency]":row["price_currency"],
                "line_items[0][price_data][unit_amount]":str(row["price_minor"]),
                "line_items[0][price_data][product_data][name]":row["title"]})
        async with httpx.AsyncClient(timeout=20) as client:
            response=await client.post("https://api.stripe.com/v1/checkout/sessions",
                auth=(secret,""),data=form)
        if response.status_code>=400: raise HTTPException(502,detail={"code":"stripe_checkout_failed"})
        data=response.json()
        async with pool.acquire() as c:
            await c.execute("""INSERT INTO oriom7_marketplace_orders
                (stripe_session_id,listing_id,buyer_subject,status,currency,amount_minor)
                VALUES($1,$2::uuid,$3,'pending',$4,$5)
                ON CONFLICT(stripe_session_id) DO NOTHING""",
                data["id"],listing_id,subject,row["price_currency"],row["price_minor"])
    return {"checkout_url":data.get("url"),"session_id":data["id"],"provider":"stripe"}

@router.post("/listings/{listing_id}/review")
async def review(listing_id:str,payload:Review,request:Request,
    token:str|None=Header(default=None,alias="X-ORIOM7-INGESTION-TOKEN")):
    _operator(token); pool=_pool(request)
    async with pool.acquire() as c:
        row=await c.fetchrow("""UPDATE oriom7_marketplace_listings SET status=$2,review_note=$3,updated_at=NOW()
            WHERE listing_id=$1::uuid RETURNING listing_id::text,status""",listing_id,payload.status,payload.note)
    if not row: raise HTTPException(404,detail={"code":"listing_not_found"})
    return {"listing":dict(row)}

@router.get("/purchases")
async def purchases(request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as c:
        rows=await c.fetch("""SELECT o.order_id::text,o.status,o.currency,o.amount_minor,o.created_at,
            l.listing_id::text,l.title,l.prompt_content FROM oriom7_marketplace_orders o
            JOIN oriom7_marketplace_listings l USING(listing_id)
            WHERE o.buyer_subject=$1 AND o.status='paid' ORDER BY o.created_at DESC""",subject)
    return {"purchases":[dict(x) for x in rows]}

@router.post("/stripe/webhook")
async def stripe_webhook(request:Request,signature:str|None=Header(default=None,alias="Stripe-Signature")):
    secret=os.getenv("STRIPE_WEBHOOK_SECRET")
    if not secret: raise HTTPException(503,detail={"code":"stripe_webhook_not_configured"})
    raw=await request.body()
    try:
        parts=dict(item.split("=",1) for item in (signature or "").split(",") if "=" in item)
        timestamp=parts["t"]; supplied=parts["v1"]
        if abs(int(time.time())-int(timestamp))>300: raise ValueError("stale")
        signed=(timestamp+".").encode()+raw
        expected=hmac.new(secret.encode(),signed,hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected,supplied): raise ValueError("signature")
        event=json.loads(raw)
    except Exception:
        raise HTTPException(400,detail={"code":"invalid_stripe_signature"})
    if event.get("type")=="checkout.session.completed":
        obj=event.get("data",{}).get("object",{})
        if obj.get("payment_status")=="paid" or obj.get("mode")=="subscription":
            pool=_pool(request)
            async with pool.acquire() as c:
                await c.execute("""UPDATE oriom7_marketplace_orders SET status='paid',stripe_payment_intent=$2,
                    updated_at=NOW() WHERE stripe_session_id=$1""",obj.get("id"),str(obj.get("payment_intent") or ""))
    return {"received":True}
