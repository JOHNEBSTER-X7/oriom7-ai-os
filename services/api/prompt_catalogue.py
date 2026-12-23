"""Unified, rights-aware ORIOM7 prompt catalogue API."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/prompt-catalogue", tags=["prompt-catalogue"])

def _pool(request: Request):
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(503, detail={"code": "database_not_configured"})
    return pool

def _require_operator(token: str | None) -> None:
    expected = os.getenv("ORIOM7_PROMPT_IMPORT_TOKEN")
    if not expected:
        raise HTTPException(503, detail={"code": "prompt_catalogue_review_not_configured"})
    if not token or not hmac.compare_digest(token, expected):
        raise HTTPException(401, detail={"code": "prompt_catalogue_review_unauthorised"})

class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(pattern="^(approved|rejected|quarantined|pending)$")
    note: str = Field(default="", max_length=2000)

@router.get("/search")
async def search_catalogue(
    request: Request,
    q: str = Query(default="", max_length=300),
    category: str | None = Query(default=None, max_length=100),
    tag: str | None = Query(default=None, max_length=80),
    prompt_type: str | None = Query(default=None, max_length=30),
    source: str | None = Query(default=None, max_length=100),
    status: str = Query(default="approved", pattern="^(approved|pending|rejected|quarantined|all)$"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000),
    _subject: str = Depends(authenticated_subject),
    ingestion_token: str | None = Header(default=None, alias="X-ORIOM7-INGESTION-TOKEN"),
):
    """Search prompt records. Non-approved review queues require operator token."""
    if status != "approved":
        _require_operator(ingestion_token)
    pool = _pool(request)
    clauses, args = [], []
    def bind(value: Any) -> str:
        args.append(value)
        return f"${len(args)}"
    if status != "all":
        clauses.append(f"review_status = {bind(status)}")
    if q.strip():
        p = bind("%" + q.strip() + "%")
        clauses.append(f"(title ILIKE {p} OR description ILIKE {p} OR content ILIKE {p})")
    if category:
        clauses.append(f"category = {bind(category)}")
    if tag:
        clauses.append(f"tags @> {bind(json.dumps([tag]))}::jsonb")
    if prompt_type:
        clauses.append(f"prompt_type = {bind(prompt_type)}")
    if source:
        clauses.append(f"source_key = {bind(source)}")
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    limit_arg, offset_arg = bind(limit), bind(offset)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"""SELECT record_id::text,source_key,external_prompt_id,title,description,
                       content_hash,author,category,tags,prompt_type,source_url,licence_id,
                       review_status,imported_at,updated_at
                FROM prompt_source_records{where}
                ORDER BY updated_at DESC LIMIT {limit_arg} OFFSET {offset_arg}""", *args)
        count_args = args[:-2]
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM prompt_source_records{where}", *count_args)
    return {"items": [dict(row) for row in rows], "count": total,
            "limit": limit, "offset": offset, "status_filter": status,
            "content_included": False}

@router.get("/{record_id}")
async def get_catalogue_record(record_id: str, request: Request,
                               _subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """SELECT record_id::text,source_key,external_prompt_id,title,description,content,
                      content_hash,author,category,tags,prompt_type,source_url,licence_id,
                      licence_evidence_url,provenance,review_status,imported_at,updated_at
               FROM prompt_source_records WHERE record_id=$1::uuid""", record_id)
    if row is None:
        raise HTTPException(404, detail={"code": "prompt_record_not_found"})
    if row["review_status"] != "approved":
        raise HTTPException(403, detail={"code": "prompt_record_not_approved"})
    return {"item": dict(row), "execution_allowed": False,
            "note": "Catalogue retrieval does not execute prompt content."}

@router.post("/{record_id}/review")
async def review_catalogue_record(
    record_id: str, payload: ReviewRequest, request: Request,
    ingestion_token: str | None = Header(default=None, alias="X-ORIOM7-INGESTION-TOKEN"),
):
    _require_operator(ingestion_token)
    pool = _pool(request)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """UPDATE prompt_source_records SET review_status=$2,
                      provenance=jsonb_set(COALESCE(provenance,'{}'::jsonb),'{review_note}',to_jsonb($3::text),true),
                      updated_at=NOW()
               WHERE record_id=$1::uuid
               RETURNING record_id::text,source_key,external_prompt_id,review_status,content_hash""",
            record_id, payload.status, payload.note)
    if row is None:
        raise HTTPException(404, detail={"code": "prompt_record_not_found"})
    return {"item": dict(row), "execution_allowed": False}

@router.get("/{record_id}/versions")
async def list_prompt_versions(record_id: str, request: Request,
                               _subject: str = Depends(authenticated_subject)):
    pool = _pool(request)
    async with pool.acquire() as conn:
        row = await conn.fetchrow("SELECT source_key,external_prompt_id,review_status FROM prompt_source_records WHERE record_id=$1::uuid", record_id)
        if row is None:
            raise HTTPException(404, detail={"code": "prompt_record_not_found"})
        versions = await conn.fetch(
            """SELECT version_number,content_hash,title,source_revision,recorded_at
               FROM prompt_source_versions WHERE source_key=$1 AND external_prompt_id=$2
               ORDER BY version_number DESC LIMIT 100""", row["source_key"], row["external_prompt_id"])
    return {"versions": [dict(item) for item in versions], "count": len(versions)}

def quality_signals(title: str, description: str, content: str, tags: list[str]) -> dict[str, Any]:
    """Transparent metadata heuristic, not a model-quality or safety certification."""
    checks = {
        "has_title": bool(title.strip()),
        "has_description": bool(description.strip()),
        "has_content": bool(content.strip()),
        "has_tags": bool(tags),
        "reasonable_length": 30 <= len(content.strip()) <= 20000,
        "has_task_context": any(word in content.lower() for word in ("you are", "task", "goal", "context", "please")),
    }
    score = round(sum(checks.values()) / len(checks) * 100)
    return {"score": score, "checks": checks,
            "label": "metadata_completeness_only",
            "safety_or_effectiveness_certified": False}
