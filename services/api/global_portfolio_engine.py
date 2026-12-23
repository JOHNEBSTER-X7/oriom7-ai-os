"""Tenant-scoped global portfolio, market-entry and capacity planning APIs."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/global-scale", tags=["Global Economic Intelligence"])

class BusinessUnitCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=160)
    sector: str = Field(min_length=2, max_length=120)
    business_model: str = Field(pattern="^(saas|usage_based|marketplace|payments|licensing|services|manufacturing|infrastructure|other)$")
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    baseline_revenue: Decimal = Field(default=Decimal("0"), ge=0, max_digits=30, decimal_places=2)
    target_revenue: Decimal = Field(default=Decimal("0"), ge=0, max_digits=30, decimal_places=2)
    gross_margin_percent: Decimal | None = Field(default=None, ge=0, le=100)
    parent_unit_id: str | None = None
    status: str = Field(default="planned", pattern="^(planned|active|paused|exited)$")

class MarketEntryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit_id: str
    country_code: str = Field(pattern="^[A-Z]{2}$")
    industry: str = Field(min_length=2, max_length=120)
    tam: Decimal = Field(ge=0, max_digits=30, decimal_places=2)
    sam: Decimal = Field(ge=0, max_digits=30, decimal_places=2)
    som: Decimal = Field(ge=0, max_digits=30, decimal_places=2)
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    target_penetration_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    target_entry_date: date | None = None
    status: str = Field(default="research", pattern="^(research|planned|entering|active|paused|rejected)$")
    assumptions: dict[str, Any] = Field(default_factory=dict)

    @field_validator("assumptions")
    @classmethod
    def limit_assumptions(cls, value):
        if len(value) > 100:
            raise ValueError("At most 100 assumptions are allowed.")
        return value

    def validate_market_sizes(self):
        if self.sam > self.tam or self.som > self.sam:
            raise ValueError("Market sizes must satisfy SOM <= SAM <= TAM.")

class CapacityPlanCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit_id: str
    name: str = Field(min_length=2, max_length=160)
    target_date: date
    workforce_fte: int = Field(default=0, ge=0, le=100000000)
    annual_transaction_capacity: int = Field(default=0, ge=0)
    monthly_compute_units: Decimal = Field(default=Decimal("0"), ge=0, max_digits=24, decimal_places=2)
    annual_energy_kwh: Decimal = Field(default=Decimal("0"), ge=0, max_digits=24, decimal_places=2)
    capex_required: Decimal = Field(default=Decimal("0"), ge=0, max_digits=30, decimal_places=2)
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    status: str = Field(default="proposed", pattern="^(proposed|funded|in_progress|operational|cancelled)$")

def _pool(request: Request):
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(503, detail={"code": "database_not_configured"})
    return pool

async def _membership(connection, org_id: str, subject: str, write: bool = False):
    row = await connection.fetchrow(
        """SELECT role FROM oriom7_org_members
           WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'""", org_id, subject
    )
    if not row:
        raise HTTPException(403, detail={"code": "organisation_access_denied"})
    if write and row["role"] not in {"owner", "admin", "member"}:
        raise HTTPException(403, detail={"code": "organisation_role_required"})

async def _unit_exists(connection, org_id: str, unit_id: str):
    found = await connection.fetchval(
        "SELECT EXISTS(SELECT 1 FROM oriom7_global_business_units WHERE org_id=$1::uuid AND unit_id=$2::uuid)",
        org_id, unit_id
    )
    if not found:
        raise HTTPException(404, detail={"code": "business_unit_not_found"})

@router.post("/organisations/{org_id}/business-units", status_code=201)
async def create_business_unit(org_id: str, payload: BusinessUnitCreate, request: Request,
                               subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject, write=True)
        if payload.parent_unit_id:
            await _unit_exists(connection, org_id, payload.parent_unit_id)
        try:
            row = await connection.fetchrow(
                """INSERT INTO oriom7_global_business_units
                   (org_id,parent_unit_id,name,sector,business_model,currency,baseline_revenue,
                    target_revenue,gross_margin_percent,status,created_by)
                   VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8,$9,$10,$11)
                   RETURNING unit_id::text,name,sector,business_model,currency,baseline_revenue,
                             target_revenue,gross_margin_percent,status,created_at""",
                org_id, payload.parent_unit_id, payload.name, payload.sector, payload.business_model,
                payload.currency, payload.baseline_revenue, payload.target_revenue,
                payload.gross_margin_percent, payload.status, subject
            )
        except Exception as exc:
            if "unique" in str(exc).lower():
                raise HTTPException(409, detail={"code": "business_unit_name_exists"}) from exc
            raise
    return {"business_unit": dict(row)}

@router.get("/organisations/{org_id}/business-units")
async def list_business_units(org_id: str, request: Request,
                              subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject)
        rows = await connection.fetch(
            """SELECT unit_id::text,parent_unit_id::text,name,sector,business_model,currency,
                      baseline_revenue,target_revenue,gross_margin_percent,status,created_at
               FROM oriom7_global_business_units WHERE org_id=$1::uuid ORDER BY name LIMIT 500""", org_id
        )
    return {"business_units": [dict(row) for row in rows]}

@router.post("/organisations/{org_id}/markets", status_code=201)
async def create_market_entry(org_id: str, payload: MarketEntryCreate, request: Request,
                              subject: str = Depends(authenticated_subject)):
    try:
        payload.validate_market_sizes()
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "invalid_market_sizes", "message": str(exc)}) from exc
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject, write=True)
        await _unit_exists(connection, org_id, payload.unit_id)
        row = await connection.fetchrow(
            """INSERT INTO oriom7_global_market_entries
               (org_id,unit_id,country_code,industry,tam,sam,som,currency,target_penetration_percent,
                target_entry_date,status,assumptions,created_by)
               VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12::jsonb,$13)
               RETURNING market_entry_id::text,unit_id::text,country_code,industry,tam,sam,som,
                         currency,target_penetration_percent,target_entry_date,status,assumptions,created_at""",
            org_id, payload.unit_id, payload.country_code, payload.industry, payload.tam,
            payload.sam, payload.som, payload.currency, payload.target_penetration_percent,
            payload.target_entry_date, payload.status, __import__("json").dumps(payload.assumptions), subject
        )
    return {"market_entry": dict(row)}

@router.get("/organisations/{org_id}/markets")
async def list_market_entries(org_id: str, request: Request,
                              subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject)
        rows = await connection.fetch(
            """SELECT market_entry_id::text,unit_id::text,country_code,industry,tam,sam,som,currency,
                      target_penetration_percent,target_entry_date,status,assumptions,created_at
               FROM oriom7_global_market_entries WHERE org_id=$1::uuid ORDER BY created_at DESC LIMIT 1000""", org_id
        )
    return {"market_entries": [dict(row) for row in rows]}

@router.post("/organisations/{org_id}/capacity-plans", status_code=201)
async def create_capacity_plan(org_id: str, payload: CapacityPlanCreate, request: Request,
                               subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject, write=True)
        await _unit_exists(connection, org_id, payload.unit_id)
        row = await connection.fetchrow(
            """INSERT INTO oriom7_global_capacity_plans
               (org_id,unit_id,name,target_date,workforce_fte,annual_transaction_capacity,
                monthly_compute_units,annual_energy_kwh,capex_required,currency,status,created_by)
               VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
               RETURNING capacity_plan_id::text,unit_id::text,name,target_date,workforce_fte,
                         annual_transaction_capacity,monthly_compute_units,annual_energy_kwh,
                         capex_required,currency,status,created_at""",
            org_id, payload.unit_id, payload.name, payload.target_date, payload.workforce_fte,
            payload.annual_transaction_capacity, payload.monthly_compute_units, payload.annual_energy_kwh,
            payload.capex_required, payload.currency, payload.status, subject
        )
    return {"capacity_plan": dict(row)}

@router.get("/organisations/{org_id}/capacity-plans")
async def list_capacity_plans(org_id: str, request: Request,
                              subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject)
        rows = await connection.fetch(
            """SELECT capacity_plan_id::text,unit_id::text,name,target_date,workforce_fte,
                      annual_transaction_capacity,monthly_compute_units,annual_energy_kwh,
                      capex_required,currency,status,created_at
               FROM oriom7_global_capacity_plans WHERE org_id=$1::uuid ORDER BY target_date LIMIT 1000""", org_id
        )
    return {"capacity_plans": [dict(row) for row in rows]}

@router.get("/organisations/{org_id}/portfolio-overview")
async def portfolio_overview(org_id: str, request: Request,
                             subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject)
        units = await connection.fetchrow(
            """SELECT COUNT(*)::bigint AS business_units,
                      COUNT(*) FILTER (WHERE status='active')::bigint AS active_units,
                      COUNT(DISTINCT sector)::bigint AS sectors
               FROM oriom7_global_business_units WHERE org_id=$1::uuid""", org_id
        )
        markets = await connection.fetchrow(
            """SELECT COUNT(*)::bigint AS market_entries,
                      COUNT(DISTINCT country_code)::bigint AS countries,
                      COUNT(*) FILTER (WHERE status='active')::bigint AS active_markets
               FROM oriom7_global_market_entries WHERE org_id=$1::uuid""", org_id
        )
        capacity = await connection.fetchrow(
            """SELECT COUNT(*)::bigint AS capacity_plans,
                      COALESCE(SUM(workforce_fte),0)::bigint AS planned_workforce_fte,
                      COALESCE(SUM(annual_transaction_capacity),0)::bigint AS annual_transaction_capacity
               FROM oriom7_global_capacity_plans WHERE org_id=$1::uuid""", org_id
        )
    return {"business_units": dict(units), "markets": dict(markets), "capacity": dict(capacity),
            "warning": "Revenue, TAM/SAM/SOM, capital expenditure and capacity figures are planning inputs, not verified actuals. Financial values across currencies are not aggregated."}
