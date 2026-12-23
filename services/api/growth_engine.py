"""ORIOM7 ARR Growth Engine: tenant-scoped pipeline and auditable ARR movement APIs."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/growth", tags=["ARR Growth Engine"])

def _pool(request: Request):
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(503, detail={"code": "database_not_configured"})
    return pool

async def _membership(connection, org_id: str, subject: str, roles: set[str] | None = None):
    row = await connection.fetchrow(
        """SELECT role FROM oriom7_org_members
           WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'""",
        org_id, subject
    )
    if not row:
        raise HTTPException(403, detail={"code": "organisation_access_denied"})
    if roles and row["role"] not in roles:
        raise HTTPException(403, detail={"code": "organisation_role_required"})
    return row["role"]

class SegmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=2000)
    icp_score: Decimal = Field(default=Decimal("0"), ge=0, le=100)

class OpportunityCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    segment_id: str | None = None
    account_name: str = Field(min_length=2, max_length=200)
    title: str = Field(min_length=2, max_length=200)
    stage: str = Field(default="discovery", pattern="^(discovery|qualified|pilot|proposal|negotiation|closed_won|closed_lost)$")
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    annual_contract_value_minor: int = Field(default=0, ge=0)
    probability: Decimal = Field(default=Decimal("10"), ge=0, le=100)
    expected_close_date: date | None = None
    source_channel: str = Field(default="unspecified", max_length=100)
    loss_reason: str | None = Field(default=None, max_length=1000)

class ArrMovementCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    account_name: str = Field(min_length=2, max_length=200)
    event_type: str = Field(pattern="^(new|expansion|contraction|churn|correction)$")
    currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    amount_minor: int = Field(gt=0, le=9_000_000_000_000)
    effective_date: date
    source_reference: str = Field(min_length=3, max_length=200)
    notes: str = Field(default="", max_length=2000)

@router.post("/organisations/{org_id}/segments", status_code=201)
async def create_segment(org_id: str, payload: SegmentCreate, request: Request,
                         subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject, {"owner", "admin", "member"})
        try:
            row = await connection.fetchrow(
                """INSERT INTO oriom7_growth_segments(org_id,name,description,icp_score,created_by)
                   VALUES($1::uuid,$2,$3,$4,$5)
                   RETURNING segment_id::text,name,description,icp_score,created_at""",
                org_id, payload.name, payload.description, payload.icp_score, subject
            )
        except Exception as exc:
            if "unique" in str(exc).lower():
                raise HTTPException(409, detail={"code": "segment_name_exists"}) from exc
            raise
    return {"segment": dict(row)}

@router.get("/organisations/{org_id}/segments")
async def list_segments(org_id: str, request: Request,
                        subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject)
        rows = await connection.fetch(
            """SELECT segment_id::text,name,description,icp_score,created_at,updated_at
               FROM oriom7_growth_segments WHERE org_id=$1::uuid ORDER BY icp_score DESC,created_at DESC""",
            org_id
        )
    return {"segments": [dict(row) for row in rows]}

@router.post("/organisations/{org_id}/opportunities", status_code=201)
async def create_opportunity(org_id: str, payload: OpportunityCreate, request: Request,
                             subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject, {"owner", "admin", "member"})
        if payload.segment_id:
            exists = await connection.fetchval(
                """SELECT EXISTS(SELECT 1 FROM oriom7_growth_segments
                   WHERE segment_id=$1::uuid AND org_id=$2::uuid)""",
                payload.segment_id, org_id
            )
            if not exists:
                raise HTTPException(404, detail={"code": "segment_not_found"})
        row = await connection.fetchrow(
            """INSERT INTO oriom7_growth_opportunities(
                 org_id,segment_id,account_name,title,stage,currency,annual_contract_value_minor,
                 probability,expected_close_date,source_channel,loss_reason,created_by)
               VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
               RETURNING opportunity_id::text,segment_id::text,account_name,title,stage,currency,
                 annual_contract_value_minor,probability,expected_close_date,source_channel,created_at""",
            org_id, payload.segment_id, payload.account_name, payload.title, payload.stage,
            payload.currency, payload.annual_contract_value_minor, payload.probability,
            payload.expected_close_date, payload.source_channel, payload.loss_reason, subject
        )
    return {"opportunity": dict(row)}

@router.get("/organisations/{org_id}/opportunities")
async def list_opportunities(org_id: str, request: Request,
                             stage: str | None = Query(default=None),
                             subject: str = Depends(authenticated_subject)):
    allowed = {"discovery", "qualified", "pilot", "proposal", "negotiation", "closed_won", "closed_lost"}
    if stage and stage not in allowed:
        raise HTTPException(422, detail={"code": "invalid_opportunity_stage"})
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject)
        rows = await connection.fetch(
            """SELECT opportunity_id::text,segment_id::text,account_name,title,stage,currency,
                      annual_contract_value_minor,probability,expected_close_date,source_channel,
                      loss_reason,created_at,updated_at
               FROM oriom7_growth_opportunities
               WHERE org_id=$1::uuid AND ($2::text IS NULL OR stage=$2)
               ORDER BY updated_at DESC LIMIT 500""",
            org_id, stage
        )
    return {"opportunities": [dict(row) for row in rows]}

@router.post("/organisations/{org_id}/arr/movements", status_code=201)
async def create_arr_movement(org_id: str, payload: ArrMovementCreate, request: Request,
                              subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject, {"owner", "admin", "billing"})
        try:
            row = await connection.fetchrow(
                """INSERT INTO oriom7_arr_movements(
                     org_id,account_name,event_type,currency,amount_minor,effective_date,
                     source_reference,notes,created_by)
                   VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9)
                   RETURNING movement_id::text,account_name,event_type,currency,amount_minor,
                     effective_date,source_reference,created_at""",
                org_id, payload.account_name, payload.event_type, payload.currency,
                payload.amount_minor, payload.effective_date, payload.source_reference,
                payload.notes, subject
            )
        except Exception as exc:
            if "unique" in str(exc).lower():
                raise HTTPException(409, detail={"code": "arr_source_reference_exists"}) from exc
            raise
    return {"movement": dict(row), "note": "Append-only ARR movement recorded; financial source reconciliation remains the organisation's responsibility."}

@router.get("/organisations/{org_id}/arr/bridge")
async def arr_bridge(org_id: str, request: Request,
                     start_date: date = Query(...), end_date: date = Query(...),
                     currency: str = Query(default="USD", pattern="^[A-Z]{3}$"),
                     subject: str = Depends(authenticated_subject)):
    if start_date > end_date:
        raise HTTPException(422, detail={"code": "start_date_after_end_date"})
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject)
        rows = await connection.fetch(
            """SELECT event_type,COALESCE(SUM(amount_minor),0)::bigint AS amount_minor,
                      COUNT(*)::bigint AS event_count
               FROM oriom7_arr_movements
               WHERE org_id=$1::uuid AND currency=$2
                 AND effective_date >= $3 AND effective_date <= $4
               GROUP BY event_type""",
            org_id, currency, start_date, end_date
        )
    totals = {name: 0 for name in ("new", "expansion", "contraction", "churn", "correction")}
    counts = {name: 0 for name in totals}
    for row in rows:
        totals[row["event_type"]] = int(row["amount_minor"])
        counts[row["event_type"]] = int(row["event_count"])
    # This is net ARR movement during the selected period, not a closing ARR balance.
    net = totals["new"] + totals["expansion"] - totals["contraction"] - totals["churn"] + totals["correction"]
    return {
        "period": {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        "currency": currency,
        "unit": "minor_currency_units",
        "movements": {key: {"amount_minor": value, "event_count": counts[key]} for key, value in totals.items()},
        "net_arr_movement_minor": net,
        "definition": "Net recurring contracted revenue movement recorded in the period. This endpoint does not infer opening or closing ARR and excludes pipeline and one-time fees."
    }

@router.get("/organisations/{org_id}/overview")
async def growth_overview(org_id: str, request: Request,
                          subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as connection:
        await _membership(connection, org_id, subject)
        segments = await connection.fetchval(
            "SELECT COUNT(*) FROM oriom7_growth_segments WHERE org_id=$1::uuid", org_id
        )
        pipeline = await connection.fetchrow(
            """SELECT COUNT(*)::bigint AS opportunities,
                      COALESCE(SUM(annual_contract_value_minor),0)::bigint AS pipeline_acv_minor,
                      COALESCE(SUM(annual_contract_value_minor*probability/100),0)::bigint AS weighted_pipeline_acv_minor
               FROM oriom7_growth_opportunities
               WHERE org_id=$1::uuid AND stage NOT IN ('closed_won','closed_lost')""",
            org_id
        )
        movements = await connection.fetchrow(
            """SELECT COUNT(*)::bigint AS arr_events,
                      COALESCE(SUM(CASE WHEN event_type IN ('new','expansion') THEN amount_minor
                                        WHEN event_type IN ('contraction','churn') THEN -amount_minor
                                        ELSE amount_minor END),0)::bigint AS net_arr_movement_minor
               FROM oriom7_arr_movements WHERE org_id=$1::uuid""",
            org_id
        )
    return {
        "segments": int(segments),
        "pipeline": dict(pipeline),
        "arr_activity": dict(movements),
        "warning": "Pipeline ACV is not ARR. ARR activity is recorded movement, not a reconciled closing ARR balance. Amounts across currencies are not aggregated in this overview."
    }
