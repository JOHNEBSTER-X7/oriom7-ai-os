"""Read-only discovery connectors for Hugging Face datasets and Agent Skills.

Only catalogue metadata/frontmatter is persisted. Dataset rows and skill bodies are
never copied by these discovery endpoints; licences are evidence, not permission
for downstream redistribution or execution.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/prompt-discovery", tags=["prompt-discovery"])
HF_API = "https://huggingface.co/api"
HF_DATASETS = "https://huggingface.co/datasets"
GITHUB_API = "https://api.github.com"
USER_AGENT = "ORIOM7-PromptDiscovery/1.0"

SKILL_REPOSITORIES = [
    {"owner": "anthropics", "repo": "skills"},
    {"owner": "openai", "repo": "skills"},
    {"owner": "github", "repo": "awesome-copilot"},
]

class DatasetSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=2, max_length=200)
    limit: int = Field(default=20, ge=1, le=100)
    sort: str = Field(default="downloads", pattern="^(downloads|likes|lastModified)$")

class DatasetInspectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dataset_id: str = Field(min_length=3, max_length=200, pattern=r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
    revision: str | None = Field(default=None, max_length=128)

def _hf_headers() -> dict[str, str]:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    token = os.getenv("HF_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers

def _github_headers() -> dict[str, str]:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers

def _http_error(exc: Exception, source: str) -> HTTPException:
    if isinstance(exc, httpx.TimeoutException):
        return HTTPException(504, detail={"code": f"{source}_timeout"})
    if isinstance(exc, httpx.HTTPStatusError):
        return HTTPException(502, detail={"code": f"{source}_upstream_error",
                                           "status": exc.response.status_code})
    return HTTPException(502, detail={"code": f"{source}_unavailable"})

def parse_dataset_card_frontmatter(markdown: str) -> dict[str, Any]:
    """Extract YAML frontmatter without evaluating YAML or trusting its content."""
    if not markdown.startswith("---"):
        return {}
    parts = markdown.split("---", 2)
    if len(parts) < 3:
        return {}
    block = parts[1]
    values: dict[str, Any] = {}
    current_list: str | None = None
    for line in block.splitlines():
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*?)\s*$", line)
        if match:
            key, value = match.groups()
            current_list = None
            if value:
                values[key] = value.strip().strip('"').strip("'")
            else:
                values[key] = []
                current_list = key
        elif current_list and (item := re.match(r"^\s+-\s+(.+?)\s*$", line)):
            values[current_list].append(item.group(1).strip().strip('"').strip("'"))
    return values

def parse_skill_frontmatter(markdown: str) -> dict[str, str] | None:
    if not markdown.startswith("---"):
        return None
    parts = markdown.split("---", 2)
    if len(parts) < 3:
        return None
    fields: dict[str, str] = {}
    for line in parts[1].splitlines():
        match = re.match(r"^(name|description):\s*(.*?)\s*$", line)
        if match:
            fields[match.group(1)] = match.group(2).strip().strip('"').strip("'")
    if not fields.get("name") or not fields.get("description"):
        return None
    fields["name"] = fields["name"][:100]
    fields["description"] = fields["description"][:1000]
    return fields

async def _persist_dataset_metadata(request: Request, record: dict[str, Any]) -> None:
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(503, detail={"code": "database_not_configured"})
    async with pool.acquire() as conn:
        await conn.execute(
            """INSERT INTO prompt_source_datasets
               (dataset_id,revision,author,description,license_id,license_evidence_url,
                tags,card_metadata,source_url,provenance,review_status)
               VALUES ($1,$2,$3,$4,$5,$6,$7::jsonb,$8::jsonb,$9,$10::jsonb,$11)
               ON CONFLICT (dataset_id) DO UPDATE SET
                 revision=EXCLUDED.revision,author=EXCLUDED.author,description=EXCLUDED.description,
                 license_id=EXCLUDED.license_id,license_evidence_url=EXCLUDED.license_evidence_url,
                 tags=EXCLUDED.tags,card_metadata=EXCLUDED.card_metadata,source_url=EXCLUDED.source_url,
                 provenance=EXCLUDED.provenance,review_status=EXCLUDED.review_status,updated_at=NOW()""",
            record["dataset_id"], record.get("revision"), record.get("author"),
            record.get("description") or "", record.get("license_id"),
            record.get("license_evidence_url"), json.dumps(record.get("tags") or []),
            json.dumps(record.get("card_metadata") or {}), record["source_url"],
            json.dumps(record["provenance"]), record["review_status"],
        )

@router.post("/huggingface/datasets/search")
async def search_hf_datasets(payload: DatasetSearchRequest,
                             _subject: str = Depends(authenticated_subject)):
    params = {"search": payload.query, "limit": payload.limit,
              "sort": payload.sort, "direction": "-1"}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20, connect=5), follow_redirects=False) as client:
            response = await client.get(f"{HF_API}/datasets", params=params, headers=_hf_headers())
            response.raise_for_status()
            rows = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise _http_error(exc, "huggingface") from exc
    output = []
    for row in rows if isinstance(rows, list) else []:
        dataset_id = str(row.get("id") or "")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", dataset_id):
            continue
        card = row.get("cardData") if isinstance(row.get("cardData"), dict) else {}
        license_id = card.get("license")
        output.append({
            "dataset_id": dataset_id, "author": row.get("author"),
            "description": row.get("description") or card.get("description"),
            "downloads": row.get("downloads"), "likes": row.get("likes"),
            "last_modified": row.get("lastModified"), "revision": row.get("sha"),
            "license_id": license_id, "license_verified": bool(license_id),
            "tags": row.get("tags") or card.get("tags") or [],
            "source_url": f"{HF_DATASETS}/{quote(dataset_id, safe='/')}",
            "ingestion_policy": "metadata_only_until_license_and_dataset_scope_reviewed"
        })
    return {"source": "huggingface", "count": len(output), "datasets": output,
            "content_rows_fetched": False}

@router.post("/huggingface/datasets/inspect")
async def inspect_hf_dataset(payload: DatasetInspectRequest, request: Request,
                             _subject: str = Depends(authenticated_subject)):
    dataset_id = payload.dataset_id
    encoded_id = quote(dataset_id, safe="/")
    params = {"revision": payload.revision} if payload.revision else {}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20, connect=5), follow_redirects=False) as client:
            info_response = await client.get(f"{HF_API}/datasets/{encoded_id}", params=params, headers=_hf_headers())
            info_response.raise_for_status()
            info = info_response.json()
            revision = str(info.get("sha") or payload.revision or "")
            card_url = f"https://huggingface.co/datasets/{encoded_id}/raw/{quote(revision or 'main', safe='')}/README.md"
            card_response = await client.get(card_url, headers={"User-Agent": USER_AGENT})
            card_text = card_response.text if card_response.status_code == 200 else ""
    except (httpx.HTTPError, ValueError) as exc:
        raise _http_error(exc, "huggingface") from exc
    card_data = info.get("cardData") if isinstance(info.get("cardData"), dict) else {}
    frontmatter = parse_dataset_card_frontmatter(card_text)
    license_id = card_data.get("license") or frontmatter.get("license")
    record = {
        "dataset_id": dataset_id, "revision": revision or None,
        "author": info.get("author"), "description": info.get("description") or card_data.get("description") or "",
        "license_id": license_id,
        "license_evidence_url": f"https://huggingface.co/datasets/{encoded_id}/blob/{quote(revision or 'main', safe='')}/README.md" if license_id else None,
        "tags": info.get("tags") or card_data.get("tags") or [],
        "card_metadata": {"card_data": card_data, "frontmatter": frontmatter,
                          "gated": info.get("gated"), "private": info.get("private"),
                          "siblings": [s.get("rfilename") for s in info.get("siblings", [])[:100]
                                       if isinstance(s, dict)]},
        "source_url": f"{HF_DATASETS}/{encoded_id}",
        "review_status": "pending" if license_id else "quarantined",
        "provenance": {"source": "huggingface", "api": f"{HF_API}/datasets/{encoded_id}",
                       "retrieved_at": datetime.now(timezone.utc).isoformat(),
                       "revision": revision or None, "metadata_only": True}
    }
    await _persist_dataset_metadata(request, record)
    return {"dataset": record, "metadata_saved": True,
            "content_rows_fetched": False,
            "eligibility": "review_required" if license_id else "quarantined_missing_license",
            "note": "Dataset licence metadata is evidence to review, not automatic permission to redistribute its rows."}

@router.get("/agent-skills/catalogue")
async def discover_agent_skills(request: Request, _subject: str = Depends(authenticated_subject)):
    results = []
    headers = _github_headers()
    async with httpx.AsyncClient(timeout=httpx.Timeout(25, connect=5), follow_redirects=False) as client:
        for source in SKILL_REPOSITORIES:
            repo = f"{source['owner']}/{source['repo']}"
            try:
                meta_response = await client.get(f"{GITHUB_API}/repos/{repo}", headers=headers)
                meta_response.raise_for_status()
                meta = meta_response.json()
                branch = meta.get("default_branch") or "main"
                branch_response = await client.get(f"{GITHUB_API}/repos/{repo}/branches/{quote(branch, safe='')}", headers=headers)
                branch_response.raise_for_status()
                commit_sha = branch_response.json().get("commit", {}).get("sha")
                if not commit_sha:
                    raise ValueError("Missing immutable branch commit")
                tree_response = await client.get(f"{GITHUB_API}/repos/{repo}/git/trees/{commit_sha}?recursive=1", headers=headers)
                tree_response.raise_for_status()
                tree = tree_response.json()
            except (httpx.HTTPError, ValueError) as exc:
                results.append({"repository": repo, "status": "unavailable", "skills": []})
                continue
            if tree.get("truncated"):
                results.append({"repository": repo, "revision": commit_sha, "status": "truncated", "skills": []})
                continue
            skill_paths = [entry for entry in tree.get("tree", [])
                           if entry.get("type") == "blob" and entry.get("path", "").split("/")[-1] == "SKILL.md"][:300]
            skills = []
            for entry in skill_paths:
                path = entry["path"]
                raw_url = f"https://raw.githubusercontent.com/{source['owner']}/{source['repo']}/{commit_sha}/{quote(path, safe='/')}"
                try:
                    raw_response = await client.get(raw_url, headers={"User-Agent": USER_AGENT})
                    raw_response.raise_for_status()
                    frontmatter = parse_skill_frontmatter(raw_response.text[:20000])
                except (httpx.HTTPError, ValueError):
                    frontmatter = None
                if not frontmatter:
                    continue
                skill_record = {
                    "name": frontmatter["name"], "description": frontmatter["description"],
                    "repository": repo, "path": path, "revision": commit_sha,
                    "blob_sha": entry.get("sha"),
                    "source_url": f"https://github.com/{repo}/blob/{commit_sha}/{quote(path, safe='/')}",
                    "content_fetched_for_frontmatter_only": True,
                    "skill_body_persisted": False,
                    "license_status": "repository_and_file_scope_review_required"
                }
                skills.append(skill_record)
                pool = getattr(request.app.state, "database_pool", None)
                if pool is not None:
                    async with pool.acquire() as conn:
                        await conn.execute(
                            """INSERT INTO prompt_source_skills
                               (repository,path,revision,skill_name,description,blob_sha,source_url,review_status)
                               VALUES ($1,$2,$3,$4,$5,$6,$7,'pending')
                               ON CONFLICT (repository,path) DO UPDATE SET
                                 revision=EXCLUDED.revision,skill_name=EXCLUDED.skill_name,
                                 description=EXCLUDED.description,blob_sha=EXCLUDED.blob_sha,
                                 source_url=EXCLUDED.source_url,updated_at=NOW()""",
                            repo, path, commit_sha, frontmatter["name"], frontmatter["description"],
                            entry.get("sha"), skill_record["source_url"])
            results.append({"repository": repo, "revision": commit_sha,
                            "repository_license": meta.get("license", {}).get("spdx_id") if isinstance(meta.get("license"), dict) else None,
                            "status": "indexed", "skill_count": len(skills), "skills": skills})
    return {"repositories": results, "skill_body_copied": False,
            "note": "Only SKILL.md name/description frontmatter is returned. Skill instructions are not persisted or executed."}
