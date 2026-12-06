"""Global trade routes, logistics quotes, trade-document drafts and readiness review.

All values are operator supplied. This module does not book freight, clear customs,
issue legal trade documents or commit a buyer/supplier to a transaction.
"""
from __future__ import annotations
import json, uuid
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/commerce/trade", tags=["global-trade-intelligence"])

NODE_TYPES = ("port", "airport", "rail_terminal", "city", "warehouse", "other")
MODES = ("ocean", "air", "rail", "road", "multimodal")
LOGISTICS_ROLES = ("freight_forwarder", "carrier", "customs_broker", "warehouse_operator")
CHECK_KEYS = (
    "hs_classification_review", "export_controls_review", "sanctions_review",
    "country_of_origin_review", "product_compliance_review", "licence_requirements_review",
    "import_duties_and_taxes_review", "incoterm_review", "insurance_review",
    "logistics_quote_review", "document_consistency_review", "human_approval",
)

class RouteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    origin_country: str = Field(pattern=r"^[A-Z]{2}$")
    origin_node: str = Field(min_length=2, max_length=180)
    origin_node_type: Literal["port","airport","rail_terminal","city","warehouse","other"]
    destination_country: str = Field(pattern=r"^[A-Z]{2}$")
    destination_node: str = Field(min_length=2, max_length=180)
    destination_node_type: Literal["port","airport","rail_terminal","city","warehouse","other"]
    transport_mode: Literal["ocean","air","rail","road","multimodal"]
    service_provider_id: uuid.UUID | None = None
    service_name: str = Field(default="", max_length=240)
    estimated_transit_days: int | None = Field(default=None, ge=1, le=365)
    source_url: HttpUrl | None = None
    notes: str = Field(default="", max_length=3000)

class FreightQuoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider_prospect_id: uuid.UUID | None = None
    provider_name: str = Field(min_length=2, max_length=240)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    base_freight: Decimal = Field(ge=0, max_digits=18, decimal_places=2)
    surcharges: Decimal = Field(default=Decimal("0"), ge=0, max_digits=18, decimal_places=2)
    insurance: Decimal = Field(default=Decimal("0"), ge=0, max_digits=18, decimal_places=2)
    handling: Decimal = Field(default=Decimal("0"), ge=0, max_digits=18, decimal_places=2)
    transit_days: int | None = Field(default=None, ge=1, le=365)
    incoterm: str = Field(default="", max_length=40)
    valid_until: datetime | None = None
    source_url: HttpUrl | None = None
    notes: str = Field(default="", max_length=3000)

class TradeCaseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=3, max_length=240)
    opportunity_id: uuid.UUID | None = None
    supplier_quote_id: uuid.UUID | None = None
    freight_quote_id: uuid.UUID | None = None
    route_id: uuid.UUID | None = None
    notes: str = Field(default="", max_length=3000)

class TradeLineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sku: str = Field(default="", max_length=120)
    description: str = Field(min_length=2, max_length=500)
    quantity: Decimal = Field(gt=0, max_digits=18, decimal_places=4)
    unit: str = Field(default="units", min_length=1, max_length=40)
    unit_price: Decimal = Field(default=Decimal("0"), ge=0, max_digits=18, decimal_places=4)
    hs_code: str = Field(default="", max_length=20)
    country_of_origin: str = Field(default="", pattern=r"^$|^[A-Z]{2}$")

class TradeDocumentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_type: Literal["pro_forma_invoice","commercial_invoice_draft","packing_list","purchase_order_draft","shipping_instructions"]
    reference: str = Field(default="", max_length=120)
    issue_date: date | None = None
    seller_name: str = Field(min_length=2, max_length=240)
    buyer_name: str = Field(min_length=2, max_length=240)
    seller_prospect_id: uuid.UUID | None = None
    buyer_prospect_id: uuid.UUID | None = None
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    origin_country: str = Field(pattern=r"^[A-Z]{2}$")
    destination_country: str = Field(pattern=r"^[A-Z]{2}$")
    incoterm: str = Field(default="", max_length=40)
    delivery_location: str = Field(default="", max_length=500)
    line_items: list[TradeLineItem] = Field(min_length=1, max_length=100)
    notes: str = Field(default="", max_length=4000)

class ReadinessCheckUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["pending","complete","not_applicable","needs_review"]
    rationale: str = Field(default="", max_length=2000)

async def pool_for(request: Request):
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(503, detail={"code":"commerce_database_unavailable"})
    return pool

def calculate_freight_total(data: dict) -> dict:
    components = ("base_freight", "surcharges", "insurance", "handling")
    total = sum((Decimal(data.get(k, 0)) for k in components), Decimal("0"))
    return {"currency": data["currency"], "component_totals": {
        key: str(Decimal(data.get(key, 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        for key in components},
        "total": str(total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "estimate_only": True,
        "limitations": ["Amounts and transit time are operator-supplied; no live carrier rates or schedules are queried.",
                        "Surcharges, duties, taxes, demurrage and destination charges may be excluded."]}

def validate_trade_document(payload: TradeDocumentCreate) -> dict:
    if payload.origin_country == payload.destination_country and payload.document_type == "shipping_instructions":
        raise ValueError("Cross-border shipping instructions require different origin and destination countries.")
    items = []
    total = Decimal("0")
    for item in payload.line_items:
        line_total = (item.quantity * item.unit_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total += line_total
        items.append({**item.model_dump(), "quantity": str(item.quantity),
                      "unit_price": str(item.unit_price), "line_total": str(line_total)})
    return {"line_items": items, "goods_total": str(total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "currency": payload.currency,
            "notice": "Draft for operator review only. HS codes and origin values are operator-supplied and have not been classified or verified."}

def calculate_readiness(checks: list[dict]) -> dict:
    by_key = {x["check_key"]: x["status"] for x in checks}
    completed = sum(1 for k in CHECK_KEYS if by_key.get(k) in ("complete", "not_applicable"))
    blockers = [k for k in CHECK_KEYS if by_key.get(k) == "needs_review"]
    missing = [k for k in CHECK_KEYS if by_key.get(k, "pending") == "pending"]
    non_human = [k for k in CHECK_KEYS if k != "human_approval"]
    outstanding_prechecks = [k for k in non_human if by_key.get(k, "pending") not in ("complete", "not_applicable")]
    state = "blocked" if blockers else ("ready_for_human_review" if not outstanding_prechecks else "preparation")
    return {"status": state, "completed_checks": completed, "total_checks": len(CHECK_KEYS),
            "needs_review": blockers, "pending_checks": missing,
            "human_approval_recorded": by_key.get("human_approval") == "complete",
            "transaction_authorised": False,
            "message": "Readiness is a checklist summary only. It is not customs clearance, legal approval or authority to transact."}

async def _owned_exists(con, table: str, key: str, value: uuid.UUID, subject: str) -> bool:
    # Table and key are constants supplied by this module, never request values.
    return bool(await con.fetchval(f"SELECT EXISTS(SELECT 1 FROM {table} WHERE {key}=$1 AND owner_subject=$2)", value, subject))

@router.post("/routes", status_code=201)
async def create_route(payload: RouteCreate, request: Request, subject: str = Depends(authenticated_subject)):
    pool = await pool_for(request)
    async with pool.acquire() as con:
        for country in (payload.origin_country, payload.destination_country):
            if not await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_country_desks WHERE country_code=$1)", country):
                raise HTTPException(422, detail={"code":"country_desk_not_configured","country_code":country})
        if payload.service_provider_id:
            ok = await con.fetchval("""SELECT EXISTS(SELECT 1 FROM commerce_prospects
                WHERE prospect_id=$1 AND owner_subject=$2 AND organisation_role=ANY($3::text[]))""",
                payload.service_provider_id, subject, list(LOGISTICS_ROLES))
            if not ok:
                raise HTTPException(404, detail={"code":"logistics_provider_not_found_or_wrong_role"})
        row = await con.fetchrow("""INSERT INTO commerce_trade_routes
            (owner_subject,origin_country,origin_node,origin_node_type,destination_country,destination_node,
             destination_node_type,transport_mode,service_provider_id,service_name,estimated_transit_days,source_url,notes)
            VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13)
            RETURNING route_id::text,origin_country,origin_node,origin_node_type,destination_country,destination_node,
             destination_node_type,transport_mode,service_provider_id::text,service_name,estimated_transit_days,source_url,notes,created_at""",
            subject,payload.origin_country,payload.origin_node,payload.origin_node_type,payload.destination_country,
            payload.destination_node,payload.destination_node_type,payload.transport_mode,payload.service_provider_id,
            payload.service_name,payload.estimated_transit_days,str(payload.source_url) if payload.source_url else "",payload.notes)
    return {**dict(row), "created_at":row["created_at"].isoformat()}

@router.get("/routes")
async def list_routes(request: Request, origin_country: str | None = Query(None, pattern=r"^[A-Z]{2}$"),
                      destination_country: str | None = Query(None, pattern=r"^[A-Z]{2}$"),
                      transport_mode: str | None = Query(None, pattern=r"^(ocean|air|rail|road|multimodal)$"),
                      limit: int = Query(100, ge=1, le=250), subject: str = Depends(authenticated_subject)):
    pool = await pool_for(request)
    async with pool.acquire() as con:
        rows = await con.fetch("""SELECT route_id::text,origin_country,origin_node,origin_node_type,destination_country,
            destination_node,destination_node_type,transport_mode,service_provider_id::text,service_name,
            estimated_transit_days,source_url,notes,created_at FROM commerce_trade_routes
            WHERE owner_subject=$1 AND ($2::text IS NULL OR origin_country=$2)
            AND ($3::text IS NULL OR destination_country=$3) AND ($4::text IS NULL OR transport_mode=$4)
            ORDER BY created_at DESC LIMIT $5""", subject, origin_country, destination_country, transport_mode, limit)
    return {"items":[{**dict(r),"created_at":r["created_at"].isoformat()} for r in rows]}

@router.post("/routes/{route_id}/match-logistics")
async def match_logistics(route_id: uuid.UUID, request: Request, limit: int = Query(100, ge=1, le=250),
                          subject: str = Depends(authenticated_subject)):
    pool = await pool_for(request)
    async with pool.acquire() as con:
        route = await con.fetchrow("SELECT * FROM commerce_trade_routes WHERE route_id=$1 AND owner_subject=$2", route_id, subject)
        if route is None:
            raise HTTPException(404, detail={"code":"trade_route_not_found"})
        rows = await con.fetch("""SELECT prospect_id::text,legal_name,country_code,organisation_role,sectors,
            verification_status,source_url FROM commerce_prospects
            WHERE owner_subject=$1 AND organisation_role=ANY($2::text[])
            AND country_code=ANY($3::text[])
            ORDER BY CASE WHEN country_code=$4 THEN 0 ELSE 1 END, legal_name LIMIT $5""",
            subject, list(LOGISTICS_ROLES), [route["origin_country"].strip(),route["destination_country"].strip()],
            route["origin_country"].strip(), limit)
    return {"route_id":str(route_id),"items":[{**dict(r),"country_code":r["country_code"].strip(),
        "route_role_fit":"potential_lane_participant","verified_capacity":False,
        "limitations":["Country and role matching only; route coverage, licences, insurance and available capacity are not verified.",
                       "Provider prospect records may contain self-entered or unverified information."]} for r in rows]}

@router.post("/routes/{route_id}/freight-quotes", status_code=201)
async def create_freight_quote(route_id: uuid.UUID, payload: FreightQuoteCreate, request: Request,
                               subject: str = Depends(authenticated_subject)):
    pool = await pool_for(request)
    async with pool.acquire() as con:
        if not await _owned_exists(con,"commerce_trade_routes","route_id",route_id,subject):
            raise HTTPException(404, detail={"code":"trade_route_not_found"})
        if payload.provider_prospect_id and not await con.fetchval("""SELECT EXISTS(SELECT 1 FROM commerce_prospects
            WHERE prospect_id=$1 AND owner_subject=$2 AND organisation_role=ANY($3::text[]))""",
            payload.provider_prospect_id,subject,list(LOGISTICS_ROLES)):
            raise HTTPException(404, detail={"code":"logistics_provider_not_found_or_wrong_role"})
        row = await con.fetchrow("""INSERT INTO commerce_freight_quotes
            (owner_subject,route_id,provider_prospect_id,provider_name,currency,base_freight,surcharges,insurance,
             handling,transit_days,incoterm,valid_until,source_url,notes)
            VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
            RETURNING freight_quote_id::text,route_id::text,provider_prospect_id::text,provider_name,currency,
             base_freight::text,surcharges::text,insurance::text,handling::text,transit_days,incoterm,valid_until,source_url,notes,created_at""",
            subject,route_id,payload.provider_prospect_id,payload.provider_name,payload.currency,payload.base_freight,
            payload.surcharges,payload.insurance,payload.handling,payload.transit_days,payload.incoterm,
            payload.valid_until,str(payload.source_url) if payload.source_url else "",payload.notes)
    data=dict(row)
    data["valid_until"]=data["valid_until"].isoformat() if data["valid_until"] else None
    data["created_at"]=data["created_at"].isoformat()
    data["cost_summary"]=calculate_freight_total({"currency":data["currency"],**{k:Decimal(data[k]) for k in ("base_freight","surcharges","insurance","handling")}})
    data["booking_enabled"]=False
    return data

@router.get("/routes/{route_id}/freight-quotes")
async def list_freight_quotes(route_id: uuid.UUID, request: Request, subject: str = Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        if not await _owned_exists(con,"commerce_trade_routes","route_id",route_id,subject):
            raise HTTPException(404,detail={"code":"trade_route_not_found"})
        rows=await con.fetch("""SELECT freight_quote_id::text,provider_prospect_id::text,provider_name,currency,
            base_freight::text,surcharges::text,insurance::text,handling::text,transit_days,incoterm,valid_until,
            source_url,notes,created_at FROM commerce_freight_quotes
            WHERE route_id=$1 AND owner_subject=$2 ORDER BY created_at DESC""",route_id,subject)
    items=[]
    for row in rows:
        data=dict(row); data["valid_until"]=data["valid_until"].isoformat() if data["valid_until"] else None
        data["created_at"]=data["created_at"].isoformat()
        data["cost_summary"]=calculate_freight_total({"currency":data["currency"],**{k:Decimal(data[k]) for k in ("base_freight","surcharges","insurance","handling")}})
        items.append(data)
    return {"items":items}

@router.post("/cases", status_code=201)
async def create_trade_case(payload: TradeCaseCreate, request: Request, subject: str = Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        async with con.transaction():
            if payload.opportunity_id and not await _owned_exists(con,"commerce_opportunities","opportunity_id",payload.opportunity_id,subject):
                raise HTTPException(404,detail={"code":"opportunity_not_found"})
            if payload.supplier_quote_id and not await _owned_exists(con,"commerce_supplier_quotes","quote_id",payload.supplier_quote_id,subject):
                raise HTTPException(404,detail={"code":"supplier_quote_not_found"})
            if payload.freight_quote_id and not await _owned_exists(con,"commerce_freight_quotes","freight_quote_id",payload.freight_quote_id,subject):
                raise HTTPException(404,detail={"code":"freight_quote_not_found"})
            if payload.route_id and not await _owned_exists(con,"commerce_trade_routes","route_id",payload.route_id,subject):
                raise HTTPException(404,detail={"code":"trade_route_not_found"})
            if payload.freight_quote_id:
                linked=await con.fetchval("SELECT route_id FROM commerce_freight_quotes WHERE freight_quote_id=$1 AND owner_subject=$2",payload.freight_quote_id,subject)
                if payload.route_id and linked != payload.route_id:
                    raise HTTPException(422,detail={"code":"freight_quote_route_mismatch"})
            row=await con.fetchrow("""INSERT INTO commerce_trade_cases(owner_subject,name,opportunity_id,supplier_quote_id,freight_quote_id,route_id,notes)
                VALUES($1,$2,$3,$4,$5,$6,$7)
                RETURNING trade_case_id::text,name,opportunity_id::text,supplier_quote_id::text,freight_quote_id::text,route_id::text,status,notes,created_at,updated_at""",
                subject,payload.name,payload.opportunity_id,payload.supplier_quote_id,payload.freight_quote_id,payload.route_id,payload.notes)
            for key in CHECK_KEYS:
                await con.execute("""INSERT INTO commerce_trade_readiness_checks(owner_subject,trade_case_id,check_key)
                    VALUES($1,$2,$3) ON CONFLICT(owner_subject,trade_case_id,check_key) DO NOTHING""",subject,uuid.UUID(row["trade_case_id"]),key)
    return {**dict(row),"created_at":row["created_at"].isoformat(),"updated_at":row["updated_at"].isoformat(),
            "readiness":calculate_readiness([{"check_key":k,"status":"pending"} for k in CHECK_KEYS])}

@router.get("/cases")
async def list_trade_cases(request: Request, limit: int = Query(100,ge=1,le=250), subject: str = Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        rows=await con.fetch("""SELECT trade_case_id::text,name,opportunity_id::text,supplier_quote_id::text,
            freight_quote_id::text,route_id::text,status,notes,created_at,updated_at
            FROM commerce_trade_cases WHERE owner_subject=$1 ORDER BY updated_at DESC LIMIT $2""",subject,limit)
    return {"items":[{**dict(r),"created_at":r["created_at"].isoformat(),"updated_at":r["updated_at"].isoformat()} for r in rows]}

@router.post("/cases/{trade_case_id}/documents", status_code=201)
async def create_trade_document(trade_case_id: uuid.UUID, payload: TradeDocumentCreate, request: Request,
                                subject: str = Depends(authenticated_subject)):
    try:
        validated=validate_trade_document(payload)
    except ValueError as exc:
        raise HTTPException(422,detail={"code":"invalid_trade_document","message":str(exc)})
    pool=await pool_for(request)
    async with pool.acquire() as con:
        if not await _owned_exists(con,"commerce_trade_cases","trade_case_id",trade_case_id,subject):
            raise HTTPException(404,detail={"code":"trade_case_not_found"})
        for pid in (payload.seller_prospect_id,payload.buyer_prospect_id):
            if pid and not await _owned_exists(con,"commerce_prospects","prospect_id",pid,subject):
                raise HTTPException(404,detail={"code":"trade_party_not_found"})
        for country in (payload.origin_country,payload.destination_country):
            if not await con.fetchval("SELECT EXISTS(SELECT 1 FROM commerce_country_desks WHERE country_code=$1)",country):
                raise HTTPException(422,detail={"code":"country_desk_not_configured","country_code":country})
        row=await con.fetchrow("""INSERT INTO commerce_trade_documents
            (owner_subject,trade_case_id,document_type,reference,issue_date,seller_name,buyer_name,seller_prospect_id,
             buyer_prospect_id,currency,origin_country,destination_country,incoterm,delivery_location,line_items,notes)
            VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15::jsonb,$16)
            RETURNING trade_document_id::text,trade_case_id::text,document_type,reference,issue_date,seller_name,buyer_name,
             currency,origin_country,destination_country,incoterm,delivery_location,line_items,notes,state,created_at""",
            subject,trade_case_id,payload.document_type,payload.reference,payload.issue_date,payload.seller_name,
            payload.buyer_name,payload.seller_prospect_id,payload.buyer_prospect_id,payload.currency,
            payload.origin_country,payload.destination_country,payload.incoterm,payload.delivery_location,
            json.dumps(validated["line_items"]),payload.notes)
    data=dict(row); data["issue_date"]=data["issue_date"].isoformat() if data["issue_date"] else None
    data["created_at"]=data["created_at"].isoformat()
    return {**data,"goods_total":validated["goods_total"],"currency":validated["currency"],
            "draft_notice":validated["notice"],"dispatch_enabled":False}

@router.get("/cases/{trade_case_id}/documents")
async def list_trade_documents(trade_case_id: uuid.UUID, request: Request, subject: str = Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        if not await _owned_exists(con,"commerce_trade_cases","trade_case_id",trade_case_id,subject):
            raise HTTPException(404,detail={"code":"trade_case_not_found"})
        rows=await con.fetch("""SELECT trade_document_id::text,document_type,reference,issue_date,seller_name,buyer_name,
            currency,origin_country,destination_country,incoterm,delivery_location,line_items,notes,state,created_at
            FROM commerce_trade_documents WHERE trade_case_id=$1 AND owner_subject=$2 ORDER BY created_at DESC""",
            trade_case_id,subject)
    return {"items":[{**dict(r),"issue_date":r["issue_date"].isoformat() if r["issue_date"] else None,
        "created_at":r["created_at"].isoformat()} for r in rows]}

@router.post("/cases/{trade_case_id}/checks/{check_key}")
async def update_readiness_check(trade_case_id: uuid.UUID, check_key: str, payload: ReadinessCheckUpdate,
                                 request: Request, subject: str = Depends(authenticated_subject)):
    if check_key not in CHECK_KEYS:
        raise HTTPException(422,detail={"code":"unknown_readiness_check","allowed_checks":list(CHECK_KEYS)})
    pool=await pool_for(request)
    async with pool.acquire() as con:
        async with con.transaction():
            if not await _owned_exists(con,"commerce_trade_cases","trade_case_id",trade_case_id,subject):
                raise HTTPException(404,detail={"code":"trade_case_not_found"})
            row=await con.fetchrow("""UPDATE commerce_trade_readiness_checks SET status=$4,rationale=$5,
                reviewed_by=$3,updated_at=NOW() WHERE trade_case_id=$1 AND owner_subject=$2 AND check_key=$6
                RETURNING check_id::text,check_key,status,rationale,reviewed_by,updated_at""",
                trade_case_id,subject,subject,payload.status,payload.rationale,check_key)
            await con.execute("""UPDATE commerce_trade_cases SET status=$3,updated_at=NOW()
                WHERE trade_case_id=$1 AND owner_subject=$2""",trade_case_id,subject,
                "blocked" if payload.status=="needs_review" else "preparation")
            checks=await con.fetch("SELECT check_key,status FROM commerce_trade_readiness_checks WHERE trade_case_id=$1 AND owner_subject=$2",trade_case_id,subject)
            readiness=calculate_readiness([dict(x) for x in checks])
            await con.execute("UPDATE commerce_trade_cases SET status=$3,updated_at=NOW() WHERE trade_case_id=$1 AND owner_subject=$2",
                trade_case_id,subject,readiness["status"])
    return {**dict(row),"updated_at":row["updated_at"].isoformat(),"readiness":readiness}

@router.get("/cases/{trade_case_id}/readiness")
async def get_readiness(trade_case_id: uuid.UUID, request: Request, subject: str = Depends(authenticated_subject)):
    pool=await pool_for(request)
    async with pool.acquire() as con:
        if not await _owned_exists(con,"commerce_trade_cases","trade_case_id",trade_case_id,subject):
            raise HTTPException(404,detail={"code":"trade_case_not_found"})
        rows=await con.fetch("""SELECT check_key,status,rationale,reviewed_by,updated_at FROM commerce_trade_readiness_checks
            WHERE trade_case_id=$1 AND owner_subject=$2 ORDER BY check_key""",trade_case_id,subject)
    checks=[{**dict(r),"updated_at":r["updated_at"].isoformat()} for r in rows]
    return {"trade_case_id":str(trade_case_id),"checks":checks,"summary":calculate_readiness(checks)}
