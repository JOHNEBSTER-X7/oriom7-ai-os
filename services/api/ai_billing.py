"""Dated provider rate cards and invoice import/reconciliation endpoints."""
from __future__ import annotations
from datetime import date, datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/ai-economics",tags=["AI Model Economics"])

class RateCardCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    provider_key:str=Field(min_length=2,max_length=80,pattern="^[a-z0-9_]+$")
    model_id:str=Field(min_length=1,max_length=200)
    currency:str=Field(default="USD",pattern="^[A-Z]{3}$")
    input_cost_per_million:Decimal=Field(ge=0,max_digits=24,decimal_places=8)
    output_cost_per_million:Decimal=Field(ge=0,max_digits=24,decimal_places=8)
    cached_input_cost_per_million:Decimal|None=Field(default=None,ge=0,max_digits=24,decimal_places=8)
    effective_from:datetime
    effective_to:datetime|None=None
    source_url:str|None=Field(default=None,max_length=2000)
    source_label:str=Field(min_length=2,max_length=200)
    verified_at:datetime|None=None

class InvoiceLineInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    description:str=Field(min_length=1,max_length=1000)
    model_id:str|None=Field(default=None,max_length=200)
    usage_quantity:Decimal|None=Field(default=None,ge=0,max_digits=24,decimal_places=8)
    unit:str|None=Field(default=None,max_length=80)
    amount_minor:int=Field(ge=0,le=10**15)

class InvoiceImport(BaseModel):
    model_config=ConfigDict(extra="forbid")
    provider_key:str=Field(min_length=2,max_length=80,pattern="^[a-z0-9_]+$")
    external_invoice_id:str=Field(min_length=1,max_length=200)
    currency:str=Field(pattern="^[A-Z]{3}$")
    invoice_total_minor:int=Field(ge=0,le=10**15)
    invoice_period_start:date|None=None
    invoice_period_end:date|None=None
    invoice_date:date|None=None
    lines:list[InvoiceLineInput]=Field(min_length=1,max_length=2000)

    @model_validator(mode="after")
    def validate_invoice_totals(self):
        if sum(line.amount_minor for line in self.lines) != self.invoice_total_minor:
            raise ValueError("invoice line totals must equal invoice_total_minor")
        if self.invoice_period_start and self.invoice_period_end and self.invoice_period_end < self.invoice_period_start:
            raise ValueError("invoice_period_end cannot precede invoice_period_start")
        return self

def pool_for(request:Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"database_not_configured"})
    return pool

async def member(conn,org_id:str,subject:str,write:bool=False):
    row=await conn.fetchrow("SELECT role FROM oriom7_org_members WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'",org_id,subject)
    if not row: raise HTTPException(403,detail={"code":"organisation_access_denied"})
    if write and row["role"] not in {"owner","admin","member"}: raise HTTPException(403,detail={"code":"organisation_role_required"})

@router.post("/organisations/{org_id}/rate-cards",status_code=201)
async def create_rate_card(org_id:str,payload:RateCardCreate,request:Request,subject:str=Depends(authenticated_subject)):
    if payload.effective_to and payload.effective_to<=payload.effective_from:
        raise HTTPException(422,detail={"code":"invalid_rate_card_effective_period"})
    async with pool_for(request).acquire() as conn:
        await member(conn,org_id,subject,True)
        row=await conn.fetchrow("""INSERT INTO oriom7_ai_model_rate_cards
        (org_id,provider_key,model_id,currency,input_cost_per_million,output_cost_per_million,cached_input_cost_per_million,
         effective_from,effective_to,source_url,source_label,verified_at)
        VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
        RETURNING rate_id::text,provider_key,model_id,currency,effective_from,effective_to,source_label,verified_at""",
        org_id,payload.provider_key,payload.model_id,payload.currency,payload.input_cost_per_million,payload.output_cost_per_million,
        payload.cached_input_cost_per_million,payload.effective_from,payload.effective_to,payload.source_url,payload.source_label,payload.verified_at)
    return {"rate_card":dict(row)}

@router.get("/organisations/{org_id}/rate-cards")
async def list_rate_cards(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    async with pool_for(request).acquire() as conn:
        await member(conn,org_id,subject)
        rows=await conn.fetch("""SELECT rate_id::text,provider_key,model_id,currency,input_cost_per_million,
        output_cost_per_million,cached_input_cost_per_million,effective_from,effective_to,source_url,source_label,verified_at
        FROM oriom7_ai_model_rate_cards WHERE org_id=$1::uuid ORDER BY provider_key,model_id,effective_from DESC""",org_id)
    return {"rate_cards":[dict(r) for r in rows]}

@router.post("/organisations/{org_id}/invoices/import",status_code=201)
async def import_invoice(org_id:str,payload:InvoiceImport,request:Request,subject:str=Depends(authenticated_subject)):
    if payload.invoice_period_start and payload.invoice_period_end and payload.invoice_period_end<payload.invoice_period_start:
        raise HTTPException(422,detail={"code":"invalid_invoice_period"})
    line_total=sum(x.amount_minor for x in payload.lines)
    if line_total!=payload.invoice_total_minor:
        raise HTTPException(422,detail={"code":"invoice_line_total_mismatch","line_total_minor":line_total,"invoice_total_minor":payload.invoice_total_minor})
    async with pool_for(request).acquire() as conn:
        await member(conn,org_id,subject,True)
        async with conn.transaction():
            existing=await conn.fetchval("""SELECT invoice_id::text FROM oriom7_ai_provider_invoices
                WHERE org_id=$1::uuid AND provider_key=$2 AND external_invoice_id=$3""",org_id,payload.provider_key,payload.external_invoice_id)
            if existing: raise HTTPException(409,detail={"code":"invoice_already_imported","invoice_id":existing})
            invoice=await conn.fetchrow("""INSERT INTO oriom7_ai_provider_invoices
                (org_id,provider_key,external_invoice_id,currency,invoice_total_minor,invoice_period_start,invoice_period_end,invoice_date)
                VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8) RETURNING invoice_id::text""",
                org_id,payload.provider_key,payload.external_invoice_id,payload.currency,payload.invoice_total_minor,
                payload.invoice_period_start,payload.invoice_period_end,payload.invoice_date)
            for line in payload.lines:
                await conn.execute("""INSERT INTO oriom7_ai_provider_invoice_lines
                    (invoice_id,description,model_id,usage_quantity,unit,amount_minor)
                    VALUES($1::uuid,$2,$3,$4,$5,$6)""",invoice["invoice_id"],line.description,line.model_id,line.usage_quantity,line.unit,line.amount_minor)
    return {"invoice_id":invoice["invoice_id"],"status":"imported","line_count":len(payload.lines),
            "invoice_total_minor":payload.invoice_total_minor,"currency":payload.currency,
            "reconciliation":"not_yet_reconciled"}

@router.get("/organisations/{org_id}/invoices")
async def list_invoices(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    async with pool_for(request).acquire() as conn:
        await member(conn,org_id,subject)
        rows=await conn.fetch("""SELECT i.invoice_id::text,i.provider_key,i.external_invoice_id,i.currency,i.invoice_total_minor,
            i.invoice_period_start,i.invoice_period_end,i.invoice_date,i.status,i.imported_at,
            COUNT(l.line_id)::int line_count,COALESCE(SUM(l.amount_minor),0)::bigint line_total_minor,
            COUNT(*) FILTER(WHERE l.reconciliation_status='matched')::int matched_lines
            FROM oriom7_ai_provider_invoices i LEFT JOIN oriom7_ai_provider_invoice_lines l ON l.invoice_id=i.invoice_id
            WHERE i.org_id=$1::uuid GROUP BY i.invoice_id ORDER BY i.imported_at DESC""",org_id)
    return {"invoices":[dict(r) for r in rows]}

@router.post("/organisations/{org_id}/invoices/{invoice_id}/reconcile")
async def reconcile_invoice(org_id:str,invoice_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    """Match USD invoice lines to recorded model usage; non-USD lines remain variance until FX is provided."""
    async with pool_for(request).acquire() as conn:
        await member(conn,org_id,subject,True)
        async with conn.transaction():
            invoice=await conn.fetchrow("""SELECT invoice_id::text,provider_key,currency,invoice_period_start,invoice_period_end
                FROM oriom7_ai_provider_invoices WHERE invoice_id=$1::uuid AND org_id=$2::uuid FOR UPDATE""",invoice_id,org_id)
            if not invoice: raise HTTPException(404,detail={"code":"invoice_not_found"})
            lines=await conn.fetch("""SELECT line_id::text,model_id,amount_minor FROM oriom7_ai_provider_invoice_lines
                WHERE invoice_id=$1::uuid ORDER BY created_at""",invoice_id)
            matched=0
            for line in lines:
                if invoice["currency"]!="USD" or not line["model_id"] or not invoice["invoice_period_start"] or not invoice["invoice_period_end"]:
                    await conn.execute("""UPDATE oriom7_ai_provider_invoice_lines SET reconciliation_status='variance',linked_usage_cost_microusd=0
                        WHERE line_id=$1::uuid""",line["line_id"])
                    continue
                usage=await conn.fetchval("""SELECT COALESCE(SUM(cost_microusd),0)::bigint FROM oriom7_ai_model_usage
                    WHERE org_id=$1::uuid AND provider_key=$2 AND model_id=$3
                      AND occurred_at >= $4::date AND occurred_at < ($5::date + INTERVAL '1 day')""",
                    org_id,invoice["provider_key"],line["model_id"],invoice["invoice_period_start"],invoice["invoice_period_end"])
                invoice_microusd=line["amount_minor"]*10000
                # One-cent tolerance accommodates minor provider rounding differences.
                status="matched" if abs(invoice_microusd-usage)<=10000 else "variance"
                if status=="matched": matched+=1
                await conn.execute("""UPDATE oriom7_ai_provider_invoice_lines SET reconciliation_status=$2,linked_usage_cost_microusd=$3
                    WHERE line_id=$1::uuid""",line["line_id"],status,usage)
            final_status="reconciled" if matched==len(lines) and len(lines)>0 else "disputed"
            await conn.execute("UPDATE oriom7_ai_provider_invoices SET status=$2 WHERE invoice_id=$1::uuid",invoice_id,final_status)
    return {"invoice_id":invoice_id,"status":final_status,"matched_lines":matched,"total_lines":len(lines),
            "note":"Only USD lines with model identifiers and invoice periods are matched. Other currencies require an explicit FX rate and conversion provenance."}
