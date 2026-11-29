"""Bounded, metadata-only GitHub catalogue for official NVIDIA organisations.

This connector uses only fixed GitHub REST API endpoints and never clones,
downloads, imports, or executes repository contents.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from datetime import datetime
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, Header, HTTPException, Request

from resource_intelligence import require_scanner_token

router = APIRouter(prefix="/v1/resource-intelligence/github", tags=["resource-intelligence"])

GITHUB_API = "https://api.github.com"
GITHUB_ORGANISATIONS = ("NVIDIA", "NVlabs")
GITHUB_API_VERSION = "2022-11-28"
MAX_PAGES_PER_ORG = 3
MAX_RESPONSE_BYTES = 2_000_000
MAX_REPOSITORIES = 300
USER_AGENT = "ORIOM7ResourceBot/1.0 (+https://github.com/JOHNEBSTER-X7/oriom7-ai-os)"


def _safe_github_repo_url(value: object, expected_full_name: str) -> str | None:
    if not isinstance(value, str) or len(value) > 2048:
        return None
    try:
        parsed = urlsplit(value)
        if (parsed.scheme != "https" or parsed.hostname != "github.com"
                or parsed.username or parsed.password or parsed.port not in (None, 443)
                or parsed.query or parsed.fragment):
            return None
        path = parsed.path.strip("/")
        if path.lower() != expected_full_name.lower():
            return None
        return f"https://github.com/{expected_full_name}"
    except ValueError:
        return None


def parse_github_repositories(payload: object, organisation: str) -> list[dict]:
    """Validate and normalize public repository metadata from one org page."""
    if organisation not in GITHUB_ORGANISATIONS:
        raise ValueError("GitHub organisation is not allowlisted")
    if not isinstance(payload, list):
        raise ValueError("GitHub repository response must be an array")
    if len(payload) > 100:
        raise ValueError("GitHub repository page exceeds 100 records")

    records: dict[str, dict] = {}
    for row in payload:
        if not isinstance(row, dict) or row.get("private") is True:
            continue
        owner = row.get("owner") if isinstance(row.get("owner"), dict) else {}
        if str(owner.get("login", "")).lower() != organisation.lower():
            continue
        full_name = row.get("full_name")
        if not isinstance(full_name, str) or not full_name.startswith(organisation + "/"):
            continue
        canonical_url = _safe_github_repo_url(row.get("html_url"), full_name)
        if not canonical_url:
            continue
        name = str(row.get("name") or full_name.split("/", 1)[1])[:200]
        description = str(row.get("description") or "")[:5000]
        topics = row.get("topics") if isinstance(row.get("topics"), list) else []
        topics = [str(topic)[:100] for topic in topics[:50] if isinstance(topic, str)]
        license_obj = row.get("license") if isinstance(row.get("license"), dict) else {}
        metadata = {
            "github_repository_id": row.get("id") if isinstance(row.get("id"), int) else None,
            "node_id": str(row.get("node_id") or "")[:200],
            "full_name": full_name[:300],
            "owner": organisation,
            "name": name,
            "homepage": str(row.get("homepage") or "")[:2048],
            "default_branch": str(row.get("default_branch") or "")[:200],
            "language": str(row.get("language") or "")[:100] or None,
            "topics": topics,
            "visibility": str(row.get("visibility") or "public")[:30],
            "archived": row.get("archived") is True,
            "disabled": row.get("disabled") is True,
            "fork": row.get("fork") is True,
            "created_at": row.get("created_at"),
            "updated_at": row.get("updated_at"),
            "pushed_at": row.get("pushed_at"),
            "stargazers_count": row.get("stargazers_count") if isinstance(row.get("stargazers_count"), int) else None,
            "forks_count": row.get("forks_count") if isinstance(row.get("forks_count"), int) else None,
            "open_issues_count": row.get("open_issues_count") if isinstance(row.get("open_issues_count"), int) else None,
            "license_spdx_id": str(license_obj.get("spdx_id") or "")[:100] or None,
            "license_name": str(license_obj.get("name") or "")[:200] or None,
            "license_url": str(license_obj.get("url") or "")[:2048] or None,
        }
        hash_input = json.dumps(
            {"canonical_url": canonical_url, "title": name, "description": description,
             "metadata": metadata}, sort_keys=True, ensure_ascii=False,
        ).encode("utf-8")
        records[canonical_url] = {
            "provider": "github_nvidia" if organisation == "NVIDIA" else "github_nvlabs",
            "canonical_url": canonical_url,
            "title": name,
            "description": description,
            "resource_type": "GitHub Repository",
            "products": topics,
            "learning_levels": [],
            "featured": False,
            "link_label": "Public repository",
            "published_at": _parse_timestamp(metadata["pushed_at"]),
            "rights_status": "metadata_only",
            "source_feed_url": f"{GITHUB_API}/orgs/{organisation}/repos",
            "source_record_hash": hashlib.sha256(hash_input).hexdigest(),
            "metadata": metadata,
        }
    return list(records.values())


def _parse_timestamp(value: object):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed
    except ValueError:
        return None


async def fetch_github_org_repositories(organisation: str, max_pages: int = MAX_PAGES_PER_ORG) -> tuple[list[dict], str]:
    """Fetch at most three public metadata pages from an allowlisted GitHub org."""
    if organisation not in GITHUB_ORGANISATIONS:
        raise HTTPException(status_code=400, detail={"code": "github_org_not_allowlisted"})
    max_pages = max(1, min(int(max_pages), MAX_PAGES_PER_ORG))
    token = os.getenv("ORIOM7_GITHUB_TOKEN")
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    timeout = httpx.Timeout(15.0, connect=5.0)
    records: dict[str, dict] = {}
    page_hashes: list[str] = []
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False, trust_env=False, headers=headers) as client:
        for page in range(1, max_pages + 1):
            url = f"{GITHUB_API}/orgs/{organisation}/repos?type=public&sort=updated&direction=desc&per_page=100&page={page}"
            try:
                async with client.stream("GET", url) as response:
                    if 300 <= response.status_code < 400:
                        raise HTTPException(status_code=502, detail={"code": "github_redirect_refused"})
                    if response.status_code in (403, 429):
                        raise HTTPException(status_code=429, detail={"code": "github_rate_limited", "retry_after": response.headers.get("Retry-After")})
                    if response.status_code != 200:
                        raise HTTPException(status_code=502, detail={"code": "github_api_error", "status": response.status_code})
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > MAX_RESPONSE_BYTES:
                            raise HTTPException(status_code=413, detail={"code": "github_page_too_large"})
            except httpx.HTTPError as exc:
                raise HTTPException(status_code=502, detail={"code": "github_fetch_failed"}) from exc
            page_hashes.append(hashlib.sha256(body).hexdigest())
            try:
                payload = json.loads(body)
                page_records = parse_github_repositories(payload, organisation)
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                raise HTTPException(status_code=502, detail={"code": "github_response_invalid"}) from exc
            for item in page_records:
                records[item["canonical_url"]] = item
            if not isinstance(payload, list) or len(payload) < 100 or len(records) >= MAX_REPOSITORIES:
                break
    digest = hashlib.sha256("|".join(page_hashes).encode("ascii")).hexdigest()
    return list(records.values())[:MAX_REPOSITORIES], digest


@router.post("/scan", status_code=200)
async def scan_github_repositories(
    request: Request,
    max_pages: int = 3,
    scanner_token: str | None = Header(default=None, alias="X-ORIOM7-RESOURCE-SCANNER-TOKEN"),
):
    """Catalogue bounded public metadata for NVIDIA and NVlabs repositories."""
    require_scanner_token(request, scanner_token)
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail={"code": "database_not_configured"})
    max_pages = max(1, min(max_pages, MAX_PAGES_PER_ORG))
    totals = {"discovered": 0, "inserted": 0, "updated": 0, "unchanged": 0}
    org_results = []
    async with pool.acquire() as connection:
        for organisation in GITHUB_ORGANISATIONS:
            resources, feed_hash = await fetch_github_org_repositories(organisation, max_pages)
            provider = "github_nvidia" if organisation == "NVIDIA" else "github_nvlabs"
            inserted = updated = unchanged = 0
            async with connection.transaction():
                for item in resources:
                    old_hash = await connection.fetchval(
                        "SELECT source_record_hash FROM public_resource_catalog WHERE provider = $1 AND canonical_url = $2",
                        provider, item["canonical_url"],
                    )
                    await connection.execute(
                        """INSERT INTO public_resource_catalog
                           (provider, canonical_url, title, description, resource_type, products,
                            learning_levels, featured, link_label, published_at, rights_status,
                            source_feed_url, source_record_hash, metadata)
                           VALUES ($1, $2, $3, $4, $5, $6, $7, FALSE, $8, $9,
                                   'metadata_only', $10, $11, $12::jsonb)
                           ON CONFLICT (provider, canonical_url) DO UPDATE SET
                             title = EXCLUDED.title, description = EXCLUDED.description,
                             resource_type = EXCLUDED.resource_type, products = EXCLUDED.products,
                             link_label = EXCLUDED.link_label, published_at = EXCLUDED.published_at,
                             source_feed_url = EXCLUDED.source_feed_url,
                             source_record_hash = EXCLUDED.source_record_hash,
                             metadata = EXCLUDED.metadata, last_seen_at = NOW(), updated_at = NOW()""",
                        provider, item["canonical_url"], item["title"], item["description"],
                        item["resource_type"], item["products"], item["learning_levels"],
                        item["link_label"], item["published_at"], item["source_feed_url"],
                        item["source_record_hash"], json.dumps(item["metadata"]),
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
                       VALUES ($1, $2, $3, $4, $5, $6, $7, NOW())""",
                    provider, f"{GITHUB_API}/orgs/{organisation}/repos", feed_hash,
                    len(resources), inserted, updated, unchanged,
                )
            org_results.append({"organisation": organisation, "provider": provider,
                                "discovered": len(resources), "inserted": inserted,
                                "updated": updated, "unchanged": unchanged})
            for key, value in (("discovered", len(resources)), ("inserted", inserted),
                               ("updated", updated), ("unchanged", unchanged)):
                totals[key] += value
    return {"source": GITHUB_API, "organisations": org_results, **totals,
            "rights_status": "metadata_only",
            "note": "Repository metadata only. No repository files, source code, releases or dependencies are downloaded or executed. SPDX labels are descriptive metadata, not a licence clearance."}
