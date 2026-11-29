"""Rights-aware public resource discovery for ORIOM7.

The first connector ingests NVIDIA's publicly exposed Agent Knowledge Foundation
JSON feed as metadata only. Resource links are catalogued, never fetched by this
connector. This avoids turning untrusted feed URLs into a crawler.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import ipaddress
import json
import os
import socket
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import httpx
from fastapi import APIRouter, Header, HTTPException, Request

router = APIRouter(prefix="/v1/resource-intelligence", tags=["resource-intelligence"])

NVIDIA_FEED_URL = "https://developer.nvidia.com/search-data/ll_rag.json"
NVIDIA_HOST = "developer.nvidia.com"
USER_AGENT = "ORIOM7ResourceBot/1.0 (+https://github.com/JOHNEBSTER-X7/oriom7-ai-os)"
MAX_FEED_BYTES = 5_000_000
MAX_RECORDS = 20_000


def require_scanner_token(request: Request, supplied: str | None) -> None:
    expected = os.getenv("ORIOM7_RESOURCE_SCANNER_TOKEN")
    if not expected:
        raise HTTPException(status_code=503, detail={"code": "resource_scanner_not_configured"})
    if not supplied or not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail={"code": "resource_scanner_unauthorised"})


def _safe_resource_url(value: object) -> str | None:
    """Accept a metadata URL without ever fetching it."""
    if not isinstance(value, str) or len(value) > 4096:
        return None
    try:
        parsed = urlsplit(value.strip())
        if parsed.scheme not in {"https", "http"} or not parsed.hostname:
            return None
        if parsed.username or parsed.password or parsed.port not in (None, 80, 443):
            return None
        return urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path or "/", parsed.query, ""))
    except ValueError:
        return None


def _extract_links(record: dict) -> list[tuple[str, str]]:
    links: list[tuple[str, str]] = []
    raw_links = record.get("links", [])
    if isinstance(raw_links, dict):
        raw_links = [raw_links]
    if not isinstance(raw_links, list):
        return links
    for item in raw_links[:20]:
        if isinstance(item, str):
            url, label = _safe_resource_url(item), "Resource"
        elif isinstance(item, dict):
            url = _safe_resource_url(item.get("url"))
            label = str(item.get("text") or item.get("label") or "Resource")[:200]
        else:
            continue
        if url and url not in {entry[0] for entry in links}:
            links.append((url, label))
    return links


def parse_nvidia_feed(payload: object) -> list[dict]:
    """Convert feed rows into safe, deduplicated resource metadata records."""
    if isinstance(payload, dict):
        rows = payload.get("items") or payload.get("results") or payload.get("data")
    else:
        rows = payload
    if not isinstance(rows, list):
        raise ValueError("NVIDIA feed must be a JSON array or contain an items/results/data array")
    if len(rows) > MAX_RECORDS:
        raise ValueError("NVIDIA feed exceeds the configured record limit")

    resources: dict[str, dict] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        title = str(row.get("title") or "").strip()[:1000]
        if not title:
            continue
        excerpt = str(row.get("excerpt") or row.get("description") or "").strip()[:5000]
        content_type = str(row.get("content_type") or row.get("type") or "NVIDIA resource")[:100]
        products = row.get("products") if isinstance(row.get("products"), list) else []
        levels = row.get("learning_levels") if isinstance(row.get("learning_levels"), list) else []
        products = [str(value)[:100] for value in products[:100] if isinstance(value, (str, int, float))]
        levels = [str(value)[:100] for value in levels[:20] if isinstance(value, (str, int, float))]
        created = row.get("created_at")
        published_at = None
        if isinstance(created, (int, float)) and not isinstance(created, bool) and 0 < created < 4_102_444_800:
            published_at = datetime.fromtimestamp(created, tz=timezone.utc)
        featured = row.get("featured") is True
        for url, link_label in _extract_links(row):
            record = {
                "provider": "nvidia",
                "canonical_url": url,
                "title": title,
                "description": excerpt,
                "resource_type": content_type,
                "products": products,
                "learning_levels": levels,
                "featured": featured,
                "link_label": link_label,
                "published_at": published_at,
                "rights_status": "metadata_only",
                "source_feed_url": NVIDIA_FEED_URL,
            }
            hashable = {key: (value.isoformat() if isinstance(value, datetime) else value)
                        for key, value in record.items()}
            record["source_record_hash"] = hashlib.sha256(
                json.dumps(hashable, sort_keys=True, ensure_ascii=False).encode("utf-8")
            ).hexdigest()
            resources[url] = record
    return list(resources.values())


async def _assert_public_dns(host: str) -> None:
    try:
        records = await asyncio.to_thread(socket.getaddrinfo, host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise HTTPException(status_code=502, detail={"code": "feed_dns_failed"}) from exc
    addresses = {record[4][0] for record in records}
    if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
        raise HTTPException(status_code=403, detail={"code": "feed_host_not_public"})


async def fetch_nvidia_feed() -> tuple[object, str]:
    """Fetch one fixed official JSON feed; redirects and arbitrary URLs are refused."""
    await _assert_public_dns(NVIDIA_HOST)
    timeout = httpx.Timeout(15.0, connect=5.0)
    async with httpx.AsyncClient(
        timeout=timeout, follow_redirects=False, trust_env=False,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    ) as client:
        robots_url = f"https://{NVIDIA_HOST}/robots.txt"
        try:
            async with client.stream("GET", robots_url) as robots:
                if robots.status_code not in (200, 404):
                    raise HTTPException(status_code=403, detail={"code": "feed_robots_unavailable"})
                robots_body = bytearray()
                if robots.status_code == 200:
                    async for chunk in robots.aiter_bytes():
                        robots_body.extend(chunk)
                        if len(robots_body) > 200_000:
                            raise HTTPException(status_code=413, detail={"code": "robots_file_too_large"})
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail={"code": "feed_robots_unavailable"}) from exc
        parser = RobotFileParser()
        parser.set_url(robots_url)
        parser.parse(bytes(robots_body).decode("utf-8", errors="replace").splitlines() if robots.status_code == 200 else [])
        if not parser.can_fetch(USER_AGENT, NVIDIA_FEED_URL):
            raise HTTPException(status_code=403, detail={"code": "feed_robots_disallowed"})
        try:
            async with client.stream("GET", NVIDIA_FEED_URL) as response:
                if 300 <= response.status_code < 400:
                    raise HTTPException(status_code=403, detail={"code": "feed_redirect_refused"})
                if response.status_code != 200:
                    raise HTTPException(status_code=502, detail={"code": "feed_http_error", "status": response.status_code})
                if "json" not in response.headers.get("content-type", "").lower():
                    raise HTTPException(status_code=415, detail={"code": "feed_not_json"})
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > MAX_FEED_BYTES:
                        raise HTTPException(status_code=413, detail={"code": "feed_too_large"})
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail={"code": "feed_fetch_failed"}) from exc
    try:
        return json.loads(body), hashlib.sha256(body).hexdigest()
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail={"code": "feed_invalid_json"}) from exc


@router.post("/nvidia/scan", status_code=200)
async def scan_nvidia_feed(
    request: Request,
    scanner_token: str | None = Header(default=None, alias="X-ORIOM7-RESOURCE-SCANNER-TOKEN"),
):
    """Import public NVIDIA feed metadata into the ORIOM7 resource registry."""
    require_scanner_token(request, scanner_token)
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail={"code": "database_not_configured"})
    payload, feed_hash = await fetch_nvidia_feed()
    try:
        resources = parse_nvidia_feed(payload)
    except ValueError as exc:
        raise HTTPException(status_code=502, detail={"code": "feed_schema_invalid", "message": str(exc)}) from exc

    inserted = updated = unchanged = 0
    async with pool.acquire() as connection:
        async with connection.transaction():
            for item in resources:
                old_hash = await connection.fetchval(
                    "SELECT source_record_hash FROM public_resource_catalog WHERE provider = 'nvidia' AND canonical_url = $1",
                    item["canonical_url"],
                )
                await connection.execute(
                    """INSERT INTO public_resource_catalog
                       (provider, canonical_url, title, description, resource_type,
                        products, learning_levels, featured, link_label, published_at,
                        rights_status, source_feed_url, source_record_hash)
                       VALUES ('nvidia', $1, $2, $3, $4, $5, $6, $7, $8, $9,
                               'metadata_only', $10, $11)
                       ON CONFLICT (provider, canonical_url) DO UPDATE SET
                         title = EXCLUDED.title,
                         description = EXCLUDED.description,
                         resource_type = EXCLUDED.resource_type,
                         products = EXCLUDED.products,
                         learning_levels = EXCLUDED.learning_levels,
                         featured = EXCLUDED.featured,
                         link_label = EXCLUDED.link_label,
                         published_at = EXCLUDED.published_at,
                         source_record_hash = EXCLUDED.source_record_hash,
                         last_seen_at = NOW(),
                         updated_at = NOW()""",
                    item["canonical_url"], item["title"], item["description"],
                    item["resource_type"], item["products"], item["learning_levels"],
                    item["featured"], item["link_label"], item["published_at"],
                    item["source_feed_url"], item["source_record_hash"],
                )
                if old_hash is None:
                    inserted += 1
                elif old_hash == item["source_record_hash"]:
                    unchanged += 1
                else:
                    updated += 1
            await connection.execute(
                """INSERT INTO public_resource_scan_runs
                   (provider, source_url, feed_hash, discovered_count, inserted_count,
                    updated_count, unchanged_count, completed_at)
                   VALUES ('nvidia', $1, $2, $3, $4, $5, $6, NOW())""",
                NVIDIA_FEED_URL, feed_hash, len(resources), inserted, updated, unchanged,
            )
    return {
        "provider": "nvidia",
        "source_url": NVIDIA_FEED_URL,
        "feed_hash": feed_hash,
        "discovered": len(resources),
        "inserted": inserted,
        "updated": updated,
        "unchanged": unchanged,
        "rights_status": "metadata_only",
        "note": "Resource URLs are catalogued as metadata only; linked pages, APIs, repositories and downloads are not fetched.",
    }


@router.get("/resources")
async def list_resources(
    request: Request,
    provider: str = "nvidia",
    resource_type: str | None = None,
    product: str | None = None,
    limit: int = 50,
    offset: int = 0,
    scanner_token: str | None = Header(default=None, alias="X-ORIOM7-RESOURCE-SCANNER-TOKEN"),
):
    """Return a bounded metadata catalogue; requires operator token in this first release."""
    require_scanner_token(request, scanner_token)
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail={"code": "database_not_configured"})
    limit = max(1, min(limit, 200))
    offset = max(0, min(offset, 100_000))
    async with pool.acquire() as connection:
        rows = await connection.fetch(
            """SELECT resource_id::text, provider, canonical_url, title, description,
                      resource_type, products, learning_levels, featured, link_label,
                      published_at, rights_status, first_seen_at, last_seen_at
               FROM public_resource_catalog
               WHERE provider = $1
                 AND ($2::text IS NULL OR resource_type = $2)
                 AND ($3::text IS NULL OR $3 = ANY(products))
               ORDER BY featured DESC, published_at DESC NULLS LAST, title
               LIMIT $4 OFFSET $5""",
            provider, resource_type, product, limit, offset,
        )
    return {"items": [dict(row) for row in rows], "limit": limit, "offset": offset}
