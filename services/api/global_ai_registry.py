"""ORIOM7 Global AI Intelligence Registry API.

Public read endpoints expose published catalogue metadata. Writes require a
separate server-side ingestion token. This catalogue is not a licence opinion,
security assessment, endorsement or live availability guarantee.
"""
from __future__ import annotations

import json
import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from fastapi import APIRouter, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

router = APIRouter(prefix="/v1/global-ai", tags=["global-ai-intelligence"])
EntityType = Literal["model", "agent", "framework", "provider", "research_organisation", "platform", "infrastructure", "dataset", "benchmark"]
Region = Literal["China", "United States", "Europe", "South Korea", "Japan", "International", "Other"]
WeightsAccess = Literal["open_weights", "open_source", "api_only", "closed", "mixed", "unknown"]
CommercialUse = Literal["verified_allowed", "restricted", "prohibited", "unknown", "review_required"]
Availability = Literal["available", "preview", "research", "discontinued", "unknown"]
EvidenceStatus = Literal["unverified", "single_source", "corroborated", "primary_source_verified", "disputed"]


def _https_url(value: str | None) -> str | None:
    if value is None:
        return None
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("URLs must be absolute HTTPS URLs")
    return value


class RegistryEntityInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9][a-z0-9-]+$")
    entity_type: EntityType
    name: str = Field(min_length=2, max_length=200)
    developer: str | None = Field(default=None, max_length=200)
    region: Region
    country: str | None = Field(default=None, max_length=100)
    description: str = Field(min_length=10, max_length=3000)
    official_url: str | None = None
    github_url: str | None = None
    api_docs_url: str | None = None
    research_url: str | None = None
    partnership_url: str | None = None
    categories: list[str] = Field(default_factory=list, max_length=20)
    modalities: list[str] = Field(default_factory=list, max_length=12)
    weights_access: WeightsAccess = "unknown"
    licence_name: str | None = Field(default=None, max_length=200)
    licence_url: str | None = None
    commercial_use_status: CommercialUse = "unknown"
    availability: Availability = "unknown"
    evidence_status: EvidenceStatus = "single_source"
    source_records: list[dict] = Field(default_factory=list, max_length=20)
    metadata: dict = Field(default_factory=dict)
    record_status: Literal["candidate", "published", "archived"] = "published"
    last_verified_at: datetime | None = None

    @field_validator("official_url", "github_url", "api_docs_url", "research_url", "partnership_url", "licence_url")
    @classmethod
    def validate_urls(cls, value: str | None) -> str | None:
        return _https_url(value)

    @field_validator("source_records")
    @classmethod
    def validate_sources(cls, value: list[dict]) -> list[dict]:
        if any(not isinstance(item.get("url"), str) or not item["url"].startswith("https://") for item in value):
            raise ValueError("each source record must contain an HTTPS url")
        return value


async def _pool(request: Request):
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail={"code": "global_ai_database_unavailable", "message": "Persistent registry storage is not configured."})
    return pool


def _ingestion_auth(token: str | None) -> None:
    expected = os.getenv("ORIOM7_GLOBAL_AI_INGESTION_TOKEN")
    if not expected or not token or not secrets.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Invalid registry ingestion credentials.")


def _record(row) -> dict:
    data = dict(row)
    for key in ("categories", "modalities", "source_records", "metadata"):
        value = data.get(key)
        if isinstance(value, str):
            data[key] = json.loads(value)
    for key in ("created_at", "updated_at", "last_verified_at"):
        if data.get(key):
            data[key] = data[key].isoformat()
    return data


@router.get("/stats")
async def registry_stats(request: Request):
    pool = await _pool(request)
    async with pool.acquire() as con:
        rows = await con.fetch(
            """SELECT region, entity_type, count(*)::int AS count
               FROM global_ai_registry_entities WHERE record_status='published'
               GROUP BY region, entity_type ORDER BY region, entity_type"""
        )
        total = await con.fetchval("SELECT count(*) FROM global_ai_registry_entities WHERE record_status='published'")
    return {"total": total, "breakdown": [dict(row) for row in rows], "target": 500, "target_reached": total >= 500}


@router.get("/entities")
async def list_entities(
    request: Request,
    q: str | None = Query(default=None, max_length=160),
    region: Region | None = None,
    entity_type: EntityType | None = None,
    category: str | None = Query(default=None, max_length=80),
    weights_access: WeightsAccess | None = None,
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000),
):
    pool = await _pool(request)
    query = (q or "").strip()
    async with pool.acquire() as con:
        rows = await con.fetch(
            """SELECT * FROM global_ai_registry_entities
               WHERE record_status='published'
                 AND ($1::text IS NULL OR name ILIKE '%' || $1 || '%' OR developer ILIKE '%' || $1 || '%' OR description ILIKE '%' || $1 || '%' OR slug ILIKE '%' || $1 || '%')
                 AND ($2::text IS NULL OR region=$2)
                 AND ($3::text IS NULL OR entity_type=$3)
                 AND ($4::text IS NULL OR $4=ANY(categories))
                 AND ($5::text IS NULL OR weights_access=$5)
               ORDER BY name LIMIT $6 OFFSET $7""",
            query or None, region, entity_type, category, weights_access, limit, offset,
        )
        total = await con.fetchval(
            """SELECT count(*) FROM global_ai_registry_entities
               WHERE record_status='published'
                 AND ($1::text IS NULL OR name ILIKE '%' || $1 || '%' OR developer ILIKE '%' || $1 || '%' OR description ILIKE '%' || $1 || '%' OR slug ILIKE '%' || $1 || '%')
                 AND ($2::text IS NULL OR region=$2)
                 AND ($3::text IS NULL OR entity_type=$3)
                 AND ($4::text IS NULL OR $4=ANY(categories))
                 AND ($5::text IS NULL OR weights_access=$5)""",
            query or None, region, entity_type, category, weights_access,
        )
    return {"items": [_record(row) for row in rows], "total": total, "limit": limit, "offset": offset, "target": 500}


@router.get("/entities/{slug}")
async def get_entity(slug: str, request: Request):
    pool = await _pool(request)
    async with pool.acquire() as con:
        row = await con.fetchrow(
            "SELECT * FROM global_ai_registry_entities WHERE slug=$1 AND record_status='published'", slug
        )
    if row is None:
        raise HTTPException(status_code=404, detail="AI registry entry not found.")
    return _record(row)


@router.post("/entities", status_code=status.HTTP_202_ACCEPTED)
async def upsert_entity(
    payload: RegistryEntityInput,
    request: Request,
    x_oriom7_registry_token: str | None = Header(default=None),
):
    _ingestion_auth(x_oriom7_registry_token)
    pool = await _pool(request)
    data = payload.model_dump(mode="python")
    async with pool.acquire() as con:
        row = await con.fetchrow(
            """INSERT INTO global_ai_registry_entities
               (slug, entity_type, name, developer, region, country, description,
                official_url, github_url, api_docs_url, research_url, partnership_url,
                categories, modalities, weights_access, licence_name, licence_url,
                commercial_use_status, availability, evidence_status, source_records,
                metadata, record_status, last_verified_at)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19,$20,$21::jsonb,$22::jsonb,$23,$24)
               ON CONFLICT(slug) DO UPDATE SET
                 entity_type=EXCLUDED.entity_type, name=EXCLUDED.name, developer=EXCLUDED.developer,
                 region=EXCLUDED.region, country=EXCLUDED.country, description=EXCLUDED.description,
                 official_url=EXCLUDED.official_url, github_url=EXCLUDED.github_url,
                 api_docs_url=EXCLUDED.api_docs_url, research_url=EXCLUDED.research_url,
                 partnership_url=EXCLUDED.partnership_url, categories=EXCLUDED.categories,
                 modalities=EXCLUDED.modalities, weights_access=EXCLUDED.weights_access,
                 licence_name=EXCLUDED.licence_name, licence_url=EXCLUDED.licence_url,
                 commercial_use_status=EXCLUDED.commercial_use_status, availability=EXCLUDED.availability,
                 evidence_status=EXCLUDED.evidence_status, source_records=EXCLUDED.source_records,
                 metadata=EXCLUDED.metadata, record_status=EXCLUDED.record_status,
                 last_verified_at=EXCLUDED.last_verified_at
               RETURNING slug, name, entity_type, region, record_status, updated_at""",
            data["slug"], data["entity_type"], data["name"], data["developer"], data["region"],
            data["country"], data["description"], data["official_url"], data["github_url"],
            data["api_docs_url"], data["research_url"], data["partnership_url"], data["categories"],
            data["modalities"], data["weights_access"], data["licence_name"], data["licence_url"],
            data["commercial_use_status"], data["availability"], data["evidence_status"],
            json.dumps(data["source_records"]), json.dumps(data["metadata"]), data["record_status"],
            data["last_verified_at"],
        )
    return {"item": _record(row), "accepted": True}


@router.post("/seed", status_code=status.HTTP_202_ACCEPTED)
async def seed_catalogue(
    request: Request,
    x_oriom7_registry_token: str | None = Header(default=None),
):
    _ingestion_auth(x_oriom7_registry_token)
    pool = await _pool(request)
    seed_path = Path(__file__).parent / "data" / "global_ai_seed.json"
    if not seed_path.exists():
        raise HTTPException(status_code=503, detail="Curated seed catalogue is not installed.")
    records = json.loads(seed_path.read_text(encoding="utf-8"))
    accepted = 0
    async with pool.acquire() as con:
        async with con.transaction():
            for raw in records:
                payload = RegistryEntityInput.model_validate(raw)
                data = payload.model_dump(mode="json")
                await con.execute(
                    """INSERT INTO global_ai_registry_entities
                       (slug, entity_type, name, developer, region, country, description,
                        official_url, github_url, api_docs_url, research_url, partnership_url,
                        categories, modalities, weights_access, licence_name, licence_url,
                        commercial_use_status, availability, evidence_status, source_records,
                        metadata, record_status, last_verified_at)
                       VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19,$20,$21::jsonb,$22::jsonb,$23,$24)
                       ON CONFLICT(slug) DO NOTHING""",
                    data["slug"], data["entity_type"], data["name"], data["developer"], data["region"],
                    data["country"], data["description"], data["official_url"], data["github_url"],
                    data["api_docs_url"], data["research_url"], data["partnership_url"], data["categories"],
                    data["modalities"], data["weights_access"], data["licence_name"], data["licence_url"],
                    data["commercial_use_status"], data["availability"], data["evidence_status"],
                    json.dumps(data["source_records"]), json.dumps(data["metadata"]), data["record_status"],
                    data["last_verified_at"],
                )
                accepted += 1
    return {"seed_records_processed": accepted, "target": 500, "note": "Seed import is idempotent; existing slugs are preserved."}
