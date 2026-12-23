"""ORIOM7 Global Scale Engine: transparent scenario arithmetic, not a forecasting guarantee."""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/global-scale", tags=["Global Scale Engine"])

METRICS = {
    "arr": "Annual recurring contracted revenue",
    "revenue": "Recognised revenue over a stated accounting period",
    "bookings": "Signed commercial bookings; not recognised revenue",
    "gmv": "Gross merchandise / transaction value; not platform revenue",
    "market_capitalisation": "Equity market valuation",
    "enterprise_value": "Enterprise valuation measure",
    "aum": "Assets under management or administration; not revenue",
    "balance_sheet_assets": "Balance-sheet asset value",
    "economic_value": "Modelled wider economic activity; attribution is uncertain",
}
HORIZONS = [Decimal("100000000000"), Decimal("1000000000000"),
            Decimal("5000000000000"), Decimal("50000000000000")]

def calculate_scenario(baseline: Decimal, target: Decimal, years: int) -> dict[str, Any]:
    if baseline < 0 or target <= 0 or years < 1:
        raise ValueError("Baseline must be non-negative, target positive, and horizon at least one year.")
    if target < baseline:
        raise ValueError("Target must be greater than or equal to baseline.")
    if baseline == 0:
        cagr = None
        required_growth = None
    elif target == baseline:
        cagr = Decimal("0")
        required_growth = Decimal("0")
    else:
        # Decimal fractional powers are supported by Python's Decimal implementation.
        cagr = (target / baseline) ** (Decimal(1) / Decimal(years)) - Decimal(1)
        required_growth = cagr * Decimal(100)
    annual_path = []
    if baseline > 0:
        for year in range(years + 1):
            annual_path.append({
                "year": year,
                "value": str((baseline * ((target / baseline) ** (Decimal(year) / Decimal(years)))).quantize(Decimal("0.01")))
            })
    return {
        "baseline": str(baseline),
        "target": str(target),
        "years": years,
        "gap": str(target - baseline),
        "required_cagr_percent": str(required_growth.quantize(Decimal("0.0001"))) if required_growth is not None else None,
        "annual_path": annual_path,
        "status": "calculable" if baseline > 0 else "baseline_required",
        "warning": "Mathematical scenario only. This is not a forecast, feasibility assessment, valuation opinion or guarantee."
    }

class ScenarioCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=160)
    metric: str
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    baseline_amount: Decimal = Field(ge=0, max_digits=30, decimal_places=2)
    target_amount: Decimal = Field(gt=0, max_digits=30, decimal_places=2)
    horizon_years: int = Field(ge=1, le=100)
    baseline_date: date
    target_date: date
    assumptions: dict[str, Any] = Field(default_factory=dict)

    @field_validator("metric")
    @classmethod
    def valid_metric(cls, value: str) -> str:
        if value not in METRICS:
            raise ValueError("Unsupported metric. Choose a defined global-scale metric.")
        return value

    @field_validator("assumptions")
    @classmethod
    def bounded_assumptions(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(value) > 100:
            raise ValueError("At most 100 named assumptions are allowed.")
        return value

    def validate_dates_and_values(self):
        if self.target_date <= self.baseline_date:
            raise ValueError("Target date must be after baseline date.")
        if self.target_amount < self.baseline_amount:
            raise ValueError("Target amount must be greater than or equal to baseline amount.")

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

@router.get("/metrics")
async def metric_taxonomy():
    return {"metrics": METRICS, "scenario_horizons": [str(x) for x in HORIZONS],
            "rule": "Metrics are never aggregated or relabelled across definitions."}

@router.post("/organisations/{org_id}/scenarios", status_code=201)
async def create_scenario(org_id: str, payload: ScenarioCreate, request: Request,
                          subject: str = Depends(authenticated_subject)):
    try:
        payload.validate_dates_and_values()
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "invalid_scenario", "message": str(exc)}) from exc
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject, write=True)
        row = await connection.fetchrow(
            """INSERT INTO oriom7_global_scale_scenarios
               (org_id,name,metric,currency,baseline_amount,target_amount,horizon_years,
                baseline_date,target_date,assumptions,created_by)
               VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10::jsonb,$11)
               RETURNING scenario_id::text,name,metric,currency,baseline_amount,target_amount,
                         horizon_years,baseline_date,target_date,assumptions,status,created_at""",
            org_id, payload.name, payload.metric, payload.currency, payload.baseline_amount,
            payload.target_amount, payload.horizon_years, payload.baseline_date,
            payload.target_date, __import__("json").dumps(payload.assumptions), subject
        )
    return {"scenario": dict(row), "calculation": calculate_scenario(
        payload.baseline_amount, payload.target_amount, payload.horizon_years),
        "metric_definition": METRICS[payload.metric]}

@router.get("/organisations/{org_id}/scenarios")
async def list_scenarios(org_id: str, request: Request,
                         subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject)
        rows = await connection.fetch(
            """SELECT scenario_id::text,name,metric,currency,baseline_amount,target_amount,
                      horizon_years,baseline_date,target_date,assumptions,status,created_at,updated_at
               FROM oriom7_global_scale_scenarios
               WHERE org_id=$1::uuid ORDER BY updated_at DESC LIMIT 200""", org_id
        )
    return {"scenarios": [dict(row) for row in rows], "metric_definitions": METRICS}

@router.get("/organisations/{org_id}/horizons")
async def horizon_templates(org_id: str, request: Request,
                            subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject)
    return {"horizons": [{"target": str(value), "currency": "USD", "status": "template_only"}
                         for value in HORIZONS],
            "note": "Templates only; select a metric, verified baseline and target date before modelling."}
