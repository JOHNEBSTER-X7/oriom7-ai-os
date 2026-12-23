"""Rights-aware prompts.chat connector. Imported content is inert and never auto-executed."""
from __future__ import annotations
import hashlib, hmac, json, os, re
from datetime import datetime, timezone
from typing import Any
import httpx
from fastapi import APIRouter, Header, HTTPException, Query, Request, Depends
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/prompt-sources", tags=["prompt-intelligence"])
ENDPOINT = "https://prompts.chat/api/mcp"
DOCS = "https://prompts.chat/docs/api"
REPO = "https://github.com/f/prompts.chat"
LICENSE = "CC0-1.0"
LICENSE_EVIDENCE = "https://github.com/f/prompts.chat/blob/main/LICENSE"

class PromptSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=2, max_length=300)
    limit: int = Field(default=10, ge=1, le=50)
    cursor: str | None = Field(default=None, max_length=500)
    category: str | None = Field(default=None, max_length=100)
    tag: str | None = Field(default=None, max_length=100)
    prompt_type: str | None = Field(default=None, pattern="^(TEXT|STRUCTURED|IMAGE|VIDEO|AUDIO)$")

class PromptImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt_ids: list[str] = Field(min_length=1, max_length=50)
    review_status: str = Field(default="pending", pattern="^(pending|quarantined)$")

def get_pool(request: Request):
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail={"code":"database_not_configured"})
    return pool

def extract_result(payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("error"):
        raise HTTPException(status_code=502, detail={"code":"prompt_source_rpc_error"})
    result = payload.get("result") or {}
    structured = result.get("structuredContent")
    if isinstance(structured, dict):
        return structured
    for block in result.get("content", []):
        if block.get("type") == "text":
            try:
                value = json.loads(block.get("text", ""))
                if isinstance(value, dict):
                    return value
            except (TypeError, ValueError):
                pass
    return result if isinstance(result, dict) else {}

async def mcp_call(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    body = {"jsonrpc":"2.0", "id":1, "method":method}
    if params is not None:
        body["params"] = params
    headers = {"Content-Type":"application/json", "Accept":"application/json, text/event-stream", "User-Agent":"ORIOM7-PromptSource/1.0"}
    key = os.getenv("PROMPTS_CHAT_API_KEY")
    if key:
        headers["PROMPTS_API_KEY"] = key
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0), follow_redirects=False) as client:
            response = await client.post(ENDPOINT, json=body, headers=headers)
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail={"code":"prompt_source_timeout"}) from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail={"code":"prompt_source_http_error","status":exc.response.status_code}) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=502, detail={"code":"prompt_source_unavailable"}) from exc

async def search_public(payload: PromptSearchRequest) -> dict[str, Any]:
    args: dict[str, Any] = {"query":payload.query, "limit":payload.limit}
    if payload.cursor: args["cursor"] = payload.cursor
    if payload.category: args["category"] = payload.category
    if payload.tag: args["tag"] = payload.tag
    if payload.prompt_type: args["type"] = payload.prompt_type
    return extract_result(await mcp_call("tools/call", {"name":"search_prompts","arguments":args}))

def normalise_prompt(item: dict[str, Any]) -> dict[str, Any]:
    prompt_id = str(item.get("id") or item.get("promptId") or "").strip()
    title = str(item.get("title") or "Untitled prompt").strip()[:200]
    content = item.get("originalContent") or item.get("content") or item.get("prompt") or ""
    if isinstance(content, list):
        content = "\n".join(str(part.get("text","")) for part in content if isinstance(part,dict))
    content = str(content).strip()[:100000]
    if not prompt_id or not content:
        raise ValueError("Prompt record is missing a stable ID or content")
    raw_tags = item.get("tags") or []
    tags = [str(tag).strip()[:80] for tag in raw_tags if str(tag).strip()][:30] if isinstance(raw_tags,list) else []
    url = str(item.get("link") or f"https://prompts.chat/prompts/{prompt_id}")
    if not url.startswith("https://prompts.chat/"):
        url = f"https://prompts.chat/prompts/{prompt_id}"
    return {
      "external_prompt_id":prompt_id, "title":title or "Untitled prompt",
      "description":str(item.get("description") or "")[:2000], "content":content,
      "content_hash":hashlib.sha256(content.encode("utf-8")).hexdigest(),
      "author":str(item.get("author") or "")[:200] or None,
      "category":str(item.get("category") or "")[:100] or None,
      "tags":tags, "prompt_type":str(item.get("type") or "TEXT")[:30], "source_url":url
    }

@router.post("/prompts/search")
async def search_prompts(payload: PromptSearchRequest, _subject: str = Depends(authenticated_subject)):
    result = await search_public(payload)
    prompts = result.get("prompts", [])
    return {"source":"prompts.chat","count":result.get("count",len(prompts) if isinstance(prompts,list) else 0),
            "prompts":prompts if isinstance(prompts,list) else [],"next_cursor":result.get("nextCursor"),
            "source_docs":DOCS,"imported":False}

@router.post("/prompts/import")
async def import_prompts(payload: PromptImportRequest, request: Request,
    ingestion_token: str | None = Header(default=None, alias="X-ORIOM7-INGESTION-TOKEN")):
    expected = os.getenv("ORIOM7_PROMPT_IMPORT_TOKEN")
    if not expected:
        raise HTTPException(status_code=503, detail={"code":"prompt_import_not_configured"})
    if not ingestion_token or not hmac.compare_digest(ingestion_token, expected):
        raise HTTPException(status_code=401, detail={"code":"prompt_import_unauthorised"})
    pool = get_pool(request)
    imported, rejected = [], []
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0), follow_redirects=False) as client:
        for prompt_id in dict.fromkeys(payload.prompt_ids):
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", prompt_id):
                rejected.append({"id":prompt_id,"reason":"invalid_prompt_id"}); continue
            try:
                response = await client.get(f"https://prompts.chat/api/prompts/{prompt_id}", headers={"User-Agent":"ORIOM7-PromptSource/1.0"})
                response.raise_for_status()
                item = response.json()
                if not isinstance(item,dict): raise ValueError("Unexpected prompt detail response")
                record = normalise_prompt(item)
            except (httpx.HTTPError, ValueError, TypeError):
                rejected.append({"id":prompt_id,"reason":"source_fetch_or_validation_failed"}); continue
            provenance = {"source":"prompts.chat","source_repository":REPO,"source_api":ENDPOINT,
              "retrieved_at":datetime.now(timezone.utc).isoformat(),"content_hash":record["content_hash"],
              "execution_policy":"inert_data_never_auto_execute"}
            async with pool.acquire() as connection:
                previous = await connection.fetchrow(
                    """SELECT title,content,content_hash FROM prompt_source_records
                       WHERE source_key='prompts.chat' AND external_prompt_id=$1""",
                    record["external_prompt_id"])
                if previous is None:
                    version_number = 1
                    await connection.execute(
                        """INSERT INTO prompt_source_versions
                           (source_key,external_prompt_id,version_number,content_hash,title,content,source_revision)
                           VALUES ('prompts.chat',$1,$2,$3,$4,$5,$6)
                           ON CONFLICT (source_key,external_prompt_id,content_hash) DO NOTHING""",
                        record["external_prompt_id"], version_number, record["content_hash"],
                        record["title"], record["content"], item.get("revision"))
                elif previous["content_hash"] != record["content_hash"]:
                    version_number = await connection.fetchval(
                        """SELECT COALESCE(MAX(version_number),0)+1 FROM prompt_source_versions
                           WHERE source_key='prompts.chat' AND external_prompt_id=$1""",
                        record["external_prompt_id"])
                    await connection.execute(
                        """INSERT INTO prompt_source_versions
                           (source_key,external_prompt_id,version_number,content_hash,title,content,source_revision)
                           VALUES ('prompts.chat',$1,$2,$3,$4,$5,$6)
                           ON CONFLICT (source_key,external_prompt_id,content_hash) DO NOTHING""",
                        record["external_prompt_id"], version_number, record["content_hash"],
                        record["title"], record["content"], item.get("revision"))
                row = await connection.fetchrow(
                  """INSERT INTO prompt_source_records
                     (source_key,external_prompt_id,title,description,content,content_hash,author,category,tags,prompt_type,
                      source_url,source_api_url,licence_id,licence_evidence_url,provenance,review_status)
                     VALUES ('prompts.chat',$1,$2,$3,$4,$5,$6,$7,$8::jsonb,$9,$10,$11,$12,$13,$14::jsonb,$15)
                     ON CONFLICT (source_key,external_prompt_id) DO UPDATE SET
                       title=EXCLUDED.title,description=EXCLUDED.description,content=EXCLUDED.content,
                       content_hash=EXCLUDED.content_hash,author=EXCLUDED.author,category=EXCLUDED.category,
                       tags=EXCLUDED.tags,prompt_type=EXCLUDED.prompt_type,source_url=EXCLUDED.source_url,
                       source_api_url=EXCLUDED.source_api_url,licence_id=EXCLUDED.licence_id,
                       licence_evidence_url=EXCLUDED.licence_evidence_url,provenance=EXCLUDED.provenance,
                       review_status=EXCLUDED.review_status,updated_at=NOW()
                     RETURNING record_id::text,external_prompt_id,content_hash,review_status""",
                  record["external_prompt_id"],record["title"],record["description"],record["content"],record["content_hash"],
                  record["author"],record["category"],json.dumps(record["tags"]),record["prompt_type"],record["source_url"],
                  f"https://prompts.chat/api/prompts/{prompt_id}",LICENSE,LICENSE_EVIDENCE,json.dumps(provenance),payload.review_status)
            imported.append(dict(row))
    return {"source":"prompts.chat","imported_count":len(imported),"rejected_count":len(rejected),
      "imported":imported,"rejected":rejected,"review_status":payload.review_status,
      "note":"Imported prompts are inert and pending human review; import does not grant execution approval."}


GITHUB_PROMPT_REPOSITORIES = [
    {"owner":"f","repo":"prompts.chat","license":"CC0-1.0","mode":"content_candidate"},
    {"owner":"ai-boost","repo":"awesome-prompts","license":"GPL-3.0","mode":"metadata_only"},
    {"owner":"promptslab","repo":"Awesome-Prompt-Engineering","license":"Apache-2.0","mode":"resource_metadata_only"},
]

@router.get("/github/catalogue")
async def github_catalogue(_subject: str = Depends(authenticated_subject)):
    """List candidate files from allow-listed public prompt repositories.

    This is metadata discovery only. GPL and linked third-party content is not
    copied into the ORIOM7 prompt library by this endpoint.
    """
    token = os.getenv("GITHUB_TOKEN")
    headers = {"Accept":"application/vnd.github+json","User-Agent":"ORIOM7-PromptSource/1.0","X-GitHub-Api-Version":"2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    output = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(20.0,connect=5.0),follow_redirects=False) as client:
        for source in GITHUB_PROMPT_REPOSITORIES:
            url = f"https://api.github.com/repos/{source['owner']}/{source['repo']}"
            try:
                response = await client.get(url,headers=headers)
                response.raise_for_status()
                repository_data = response.json()
                branch_name = repository_data.get("default_branch", "main")
                tree_response = await client.get(f"https://api.github.com/repos/{source['owner']}/{source['repo']}/git/trees/{branch_name}?recursive=1", headers=headers)
                tree_response.raise_for_status()
                data = tree_response.json()
            except (httpx.HTTPError,ValueError):
                output.append({"repository":f"{source['owner']}/{source['repo']}","status":"unavailable","files":[]})
                continue
            files = []
            for entry in data.get("tree",[]):
                path = str(entry.get("path",""))
                if entry.get("type") != "blob" or not path.lower().endswith((".md",".markdown",".csv",".json",".yaml",".yml")):
                    continue
                if any(part in path.lower() for part in ("/node_modules/","/vendor/","/dist/","/build/")):
                    continue
                files.append({"path":path,"sha":entry.get("sha"),"size":entry.get("size"),
                              "url":f"https://github.com/{source['owner']}/{source['repo']}/blob/HEAD/{path}"})
            output.append({"repository":f"{source['owner']}/{source['repo']}","declared_license":source["license"],
                           "ingestion_mode":source["mode"],"status":"indexed" if not data.get("truncated") else "truncated",
                           "truncated":bool(data.get("truncated")),"files":files[:500]})
    return {"repositories":output,"note":"Candidate file metadata only; file-level licences and linked-resource rights require verification before content ingestion."}


@router.post("/github/index")
async def index_github_catalogue(request: Request,
    ingestion_token: str | None = Header(default=None,alias="X-ORIOM7-INGESTION-TOKEN")):
    """Persist repository/file metadata only; no third-party file body is copied."""
    expected = os.getenv("ORIOM7_PROMPT_IMPORT_TOKEN")
    if not expected:
        raise HTTPException(status_code=503,detail={"code":"prompt_import_not_configured"})
    if not ingestion_token or not hmac.compare_digest(ingestion_token,expected):
        raise HTTPException(status_code=401,detail={"code":"prompt_import_unauthorised"})
    pool = get_pool(request)
    catalogue = await github_catalogue_for_import()
    indexed = 0
    async with pool.acquire() as connection:
        for source in catalogue:
            if source["status"] != "indexed":
                continue
            for item in source["files"]:
                await connection.execute(
                    """INSERT INTO prompt_source_resources
                       (repository,path,git_blob_sha,declared_license,ingestion_mode,source_url,metadata)
                       VALUES ($1,$2,$3,$4,$5,$6,$7::jsonb)
                       ON CONFLICT (repository,path) DO UPDATE SET
                         git_blob_sha=EXCLUDED.git_blob_sha,declared_license=EXCLUDED.declared_license,
                         ingestion_mode=EXCLUDED.ingestion_mode,source_url=EXCLUDED.source_url,
                         metadata=EXCLUDED.metadata,updated_at=NOW()""",
                    source["repository"],item["path"],item.get("sha"),source["declared_license"],
                    source["ingestion_mode"],item["url"],json.dumps({"size":item.get("size"),"indexed_at":datetime.now(timezone.utc).isoformat()}))
                indexed += 1
    return {"indexed_file_metadata":indexed,"repositories":len(catalogue),
            "content_copied":False,"note":"Metadata indexed only. File-level rights checks are required before any content import."}


async def github_catalogue_for_import():
    token = os.getenv("GITHUB_TOKEN")
    headers = {"Accept":"application/vnd.github+json","User-Agent":"ORIOM7-PromptSource/1.0","X-GitHub-Api-Version":"2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    output = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(20.0,connect=5.0),follow_redirects=False) as client:
        for source in GITHUB_PROMPT_REPOSITORIES:
            url = f"https://api.github.com/repos/{source['owner']}/{source['repo']}"
            try:
                response = await client.get(url,headers=headers)
                response.raise_for_status()
                repository_data = response.json()
                branch_name = repository_data.get("default_branch", "main")
                tree_response = await client.get(f"https://api.github.com/repos/{source['owner']}/{source['repo']}/git/trees/{branch_name}?recursive=1", headers=headers)
                tree_response.raise_for_status()
                data = tree_response.json()
            except (httpx.HTTPError,ValueError):
                output.append({"repository":f"{source['owner']}/{source['repo']}","status":"unavailable","files":[]})
                continue
            files = []
            for entry in data.get("tree",[]):
                path = str(entry.get("path",""))
                if entry.get("type") == "blob" and path.lower().endswith((".md",".markdown",".csv",".json",".yaml",".yml")):
                    files.append({"path":path,"sha":entry.get("sha"),"size":entry.get("size"),
                                  "url":f"https://github.com/{source['owner']}/{source['repo']}/blob/HEAD/{path}"})
            output.append({"repository":f"{source['owner']}/{source['repo']}","declared_license":source["license"],
                           "ingestion_mode":source["mode"],"status":"truncated" if data.get("truncated") else "indexed",
                           "files":files[:500]})
    return output
