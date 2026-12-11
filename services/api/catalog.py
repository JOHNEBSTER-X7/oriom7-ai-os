"""ORIOM7 metadata-first universal technology and academic catalogue API."""
from __future__ import annotations

import asyncio
import os
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote, urlsplit
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from accessibility import authenticated_subject
from ingestion import get_pool, require_ingestion_token

router = APIRouter(prefix="/v1/catalog", tags=["technology-catalogue"])

ALLOWED_ACCESS = {"open_access", "open_licence", "metadata_only", "licensed_access", "subscription_access", "restricted", "unknown", "withdrawn"}
ALLOWED_RESOURCE_TYPES = {
    "programming_language", "language_specification", "compiler", "framework", "library",
    "source_repository", "software_product", "api", "sdk", "research_paper", "journal",
    "book", "thesis", "dataset", "model", "benchmark", "patent", "standard",
    "technical_documentation", "course", "tutorial", "simulator", "ide",
    "hardware_component", "processor", "development_board", "sensor", "instrument",
    "supplier", "company", "university", "laboratory", "researcher", "research_project",
    "grant", "conference", "community", "technology_transfer_opportunity"
}
ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV_LOCK_ID = 741902611


class ResourceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resource_type: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=1, max_length=1000)
    summary: str | None = Field(default=None, max_length=12000)
    canonical_url: str = Field(min_length=9, max_length=3000)
    provider_id: str = Field(min_length=2, max_length=80)
    provider_record_id: str | None = Field(default=None, max_length=500)
    language: str | None = Field(default=None, max_length=35)
    published_at: datetime | None = None
    access_status: str = "unknown"
    licence_or_rights_basis: str | None = Field(default=None, max_length=2000)
    attribution: str | None = Field(default=None, max_length=2000)
    domain_ids: list[str] = Field(default_factory=list, max_length=20)
    identifiers: dict[str, str] = Field(default_factory=dict)
    source_payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("resource_type")
    @classmethod
    def valid_resource_type(cls, value: str) -> str:
        if value not in ALLOWED_RESOURCE_TYPES:
            raise ValueError("Unsupported resource_type")
        return value

    @field_validator("canonical_url")
    @classmethod
    def valid_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("canonical_url must be an HTTPS URL without credentials")
        if parsed.port not in (None, 443):
            raise ValueError("Only standard HTTPS URLs are accepted")
        return value

    @field_validator("access_status")
    @classmethod
    def valid_access_status(cls, value: str) -> str:
        if value not in ALLOWED_ACCESS:
            raise ValueError("Unsupported access_status")
        return value

    @field_validator("domain_ids")
    @classmethod
    def unique_domains(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("domain_ids must be unique")
        return value

    @field_validator("source_payload")
    @classmethod
    def bounded_payload(cls, value: dict[str, Any]) -> dict[str, Any]:
        if len(str(value)) > 20000:
            raise ValueError("source_payload exceeds 20,000 characters")
        forbidden = {"full_text", "body_text", "html", "raw_document", "document_content"}
        def contains_forbidden(item: Any) -> bool:
            if isinstance(item, dict):
                return any(str(key).lower() in forbidden or contains_forbidden(child)
                           for key, child in item.items())
            if isinstance(item, list):
                return any(contains_forbidden(child) for child in item)
            return False
        if contains_forbidden(value):
            raise ValueError("Full-text content is not accepted by the metadata catalogue")
        return value


class ResourceBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resources: list[ResourceInput] = Field(min_length=1, max_length=100)


def _text(node: ET.Element, tag: str) -> str | None:
    child = node.find(ATOM + tag)
    return " ".join("".join(child.itertext()).split()) if child is not None else None


def parse_arxiv_feed(xml_text: str) -> list[dict[str, Any]]:
    """Parse descriptive Atom metadata only; never retrieves paper files."""
    root = ET.fromstring(xml_text)
    results = []
    for entry in root.findall(ATOM + "entry"):
        article_url = _text(entry, "id")
        title = _text(entry, "title")
        if not article_url or not title or not article_url.startswith("http"):
            continue
        authors = [
            _text(author, "name") for author in entry.findall(ATOM + "author")
            if _text(author, "name")
        ]
        categories = [
            item.attrib.get("term") for item in entry.findall("{http://www.w3.org/2005/Atom}category")
            if item.attrib.get("term")
        ]
        published = _text(entry, "published")
        results.append({
            "resource_type": "research_paper",
            "title": title[:1000],
            "summary": (_text(entry, "summary") or "")[:12000] or None,
            "canonical_url": article_url.replace("http://", "https://", 1),
            "provider_id": "arxiv",
            "provider_record_id": article_url.rsplit("/", 1)[-1],
            "published_at": published,
            "access_status": "metadata_only",
            "licence_or_rights_basis": "arXiv descriptive metadata is made available under CC0 1.0; article-content rights remain with the respective rights holders.",
            "attribution": "arXiv",
            "source_payload": {"authors": authors, "categories": categories},
        })
    return results


def normalise_crossref_item(item: dict[str, Any]) -> dict[str, Any] | None:
    doi = item.get("DOI")
    titles = item.get("title") or []
    title = titles[0] if titles else None
    if not doi or not title:
        return None
    authors = []
    for author in item.get("author") or []:
        name = " ".join(part for part in [author.get("given"), author.get("family")] if part)
        if name:
            authors.append(name[:300])
    date_parts = (
        item.get("published", {}).get("date-parts")
        or item.get("published-print", {}).get("date-parts")
        or item.get("published-online", {}).get("date-parts")
        or []
    )
    published_at = None
    if date_parts and date_parts[0]:
        parts = date_parts[0]
        try:
            published_at = datetime(int(parts[0]), int(parts[1]) if len(parts) > 1 else 1,
                                    int(parts[2]) if len(parts) > 2 else 1, tzinfo=timezone.utc).isoformat()
        except (ValueError, TypeError):
            published_at = None
    return {
        "resource_type": "research_paper",
        "title": str(title)[:1000],
        "summary": None,
        "canonical_url": "https://doi.org/" + quote(str(doi), safe="/"),
        "provider_id": "crossref",
        "provider_record_id": str(doi),
        "published_at": published_at,
        "access_status": "metadata_only",
        "licence_or_rights_basis": "Crossref bibliographic metadata; full-text and abstract reuse rights are not implied.",
        "attribution": "Crossref",
        "source_payload": {
            "authors": authors,
            "container_title": (item.get("container-title") or [])[:5],
            "publisher": item.get("publisher"),
            "work_type": item.get("type"),
            "subjects": (item.get("subject") or [])[:30],
        },
    }


async def _arxiv_request_with_global_throttle(pool, params: dict[str, Any]) -> str:
    """Serialize arXiv API calls across ORIOM7 instances sharing the database."""
    async with pool.acquire() as connection:
        locked = False
        try:
            await connection.execute("SELECT pg_advisory_lock($1)", ARXIV_LOCK_ID)
            locked = True
            row = await connection.fetchrow(
                "SELECT last_request_at FROM external_api_rate_limits WHERE provider_id='arxiv'"
            )
            if row and row["last_request_at"]:
                elapsed = (datetime.now(timezone.utc) - row["last_request_at"]).total_seconds()
                if elapsed < 3.1:
                    await asyncio.sleep(3.1 - elapsed)
            await connection.execute(
                """INSERT INTO external_api_rate_limits(provider_id,last_request_at)
                   VALUES('arxiv',NOW())
                   ON CONFLICT(provider_id) DO UPDATE SET last_request_at=NOW()"""
            )
            async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=8.0), follow_redirects=False,
                                         headers={"User-Agent": "ORIOM7 academic discovery/1.0"}) as client:
                response = await client.get("https://export.arxiv.org/api/query", params=params)
                response.raise_for_status()
                if len(response.content) > 2_000_000:
                    raise HTTPException(status_code=502, detail={"code": "arxiv_response_too_large"})
                return response.text
        except httpx.TimeoutException as exc:
            raise HTTPException(status_code=504, detail={"code": "arxiv_timeout"}) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail={"code": "arxiv_provider_error"}) from exc
        finally:
            if locked:
                await connection.execute("SELECT pg_advisory_unlock($1)", ARXIV_LOCK_ID)


@router.get("/discover/arxiv")
async def discover_arxiv(
    request: Request,
    q: str = Query(min_length=2, max_length=200),
    limit: int = Query(default=10, ge=1, le=20),
    subject: str = Depends(authenticated_subject),
):
    pool = get_pool(request)
    xml_text = await _arxiv_request_with_global_throttle(
        pool, {"search_query": f"all:{q}", "start": 0, "max_results": limit}
    )
    try:
        results = parse_arxiv_feed(xml_text)
    except ET.ParseError as exc:
        raise HTTPException(status_code=502, detail={"code": "arxiv_invalid_response"}) from exc
    return {"object": "academic_discovery_results", "provider": "arxiv",
            "count": len(results), "data": results,
            "rights_note": "Metadata only. Follow the arXiv record for article content and verify its individual licence."}


@router.get("/discover/crossref")
async def discover_crossref(
    request: Request,
    q: str = Query(min_length=2, max_length=200),
    limit: int = Query(default=10, ge=1, le=25),
    subject: str = Depends(authenticated_subject),
):
    pool = get_pool(request)
    async with pool.acquire() as connection:
        provider = await connection.fetchrow(
            "SELECT integration_status FROM resource_providers WHERE provider_id='crossref'"
        )
    if provider is None:
        raise HTTPException(status_code=503, detail={"code": "crossref_provider_not_registered"})
    headers = {"User-Agent": "ORIOM7 academic discovery/1.0"}
    mailto = os.getenv("ORIOM7_CROSSREF_MAILTO")
    if mailto:
        headers["User-Agent"] += f" (mailto:{mailto})"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0),
                                     follow_redirects=False, headers=headers) as client:
            response = await client.get(
                "https://api.crossref.org/works",
                params={"query": q, "rows": limit,
                        "select": "DOI,title,author,published,published-print,published-online,type,URL,container-title,publisher,subject"},
            )
            response.raise_for_status()
            payload = response.json()
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail={"code": "crossref_timeout"}) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=502, detail={"code": "crossref_provider_error"}) from exc
    items = payload.get("message", {}).get("items", []) if isinstance(payload, dict) else []
    results = [normalise_crossref_item(item) for item in items if isinstance(item, dict)]
    results = [item for item in results if item is not None]
    return {"object": "academic_discovery_results", "provider": "crossref",
            "count": len(results), "data": results,
            "rights_note": "Bibliographic metadata only. Full-text and abstract reuse rights are not implied."}



async def _provider_get_json(
    pool, provider_id: str, advisory_lock_id: int, min_interval: float,
    url: str, params: dict[str, Any], headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Rate-limit one provider across all API instances sharing the same PostgreSQL DB."""
    async with pool.acquire() as connection:
        locked = False
        try:
            await connection.fetchval("SELECT pg_advisory_lock($1)", advisory_lock_id)
            locked = True
            row = await connection.fetchrow(
                "SELECT last_request_at FROM external_api_rate_limits WHERE provider_id=$1",
                provider_id,
            )
            if row and row["last_request_at"]:
                elapsed = (datetime.now(timezone.utc) - row["last_request_at"]).total_seconds()
                if elapsed < min_interval:
                    await asyncio.sleep(min_interval - elapsed)
            await connection.execute(
                """INSERT INTO external_api_rate_limits(provider_id,last_request_at)
                   VALUES($1,NOW())
                   ON CONFLICT(provider_id) DO UPDATE SET last_request_at=NOW()""",
                provider_id,
            )
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(20.0, connect=8.0),
                follow_redirects=False,
                headers=headers or {"User-Agent": "ORIOM7 academic discovery/1.0"},
            ) as client:
                response = await client.get(url, params=params)
                if len(response.content) > 3_000_000:
                    raise HTTPException(status_code=502, detail={"code": f"{provider_id}_response_too_large"})
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After", "unknown")
                    raise HTTPException(
                        status_code=429,
                        detail={"code": f"{provider_id}_rate_limited", "retry_after": retry_after},
                        headers={"Retry-After": retry_after} if retry_after.isdigit() else None,
                    )
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict):
                    raise HTTPException(status_code=502, detail={"code": f"{provider_id}_invalid_response"})
                return payload
        except httpx.TimeoutException as exc:
            raise HTTPException(status_code=504, detail={"code": f"{provider_id}_timeout"}) from exc
        except httpx.HTTPStatusError as exc:
            raise HTTPException(status_code=502, detail={"code": f"{provider_id}_provider_error", "status": exc.response.status_code}) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail={"code": f"{provider_id}_provider_error"}) from exc
        except ValueError as exc:
            raise HTTPException(status_code=502, detail={"code": f"{provider_id}_invalid_json"}) from exc
        finally:
            if locked:
                await connection.fetchval("SELECT pg_advisory_unlock($1)", advisory_lock_id)


def normalise_openalex_work(item: dict[str, Any]) -> dict[str, Any] | None:
    work_id = item.get("id")
    title = item.get("title")
    if not work_id or not title:
        return None
    doi = item.get("doi")
    doi_value = doi.removeprefix("https://doi.org/") if isinstance(doi, str) else None
    authors = []
    for authorship in item.get("authorships") or []:
        author = authorship.get("author") or {}
        if author.get("display_name"):
            authors.append(author["display_name"][:300])
    primary = item.get("primary_location") or {}
    source = primary.get("source") or {}
    publication_date = item.get("publication_date")
    return {
        "resource_type": "research_paper",
        "title": str(title)[:1000],
        "summary": None,
        "canonical_url": work_id.replace("http://", "https://", 1),
        "provider_id": "openalex",
        "provider_record_id": work_id.rsplit("/", 1)[-1],
        "published_at": f"{publication_date}T00:00:00+00:00" if publication_date else None,
        "access_status": "metadata_only",
        "licence_or_rights_basis": "OpenAlex bibliographic metadata. Article and abstract reuse rights must be assessed separately.",
        "attribution": "OpenAlex",
        "source_payload": {
            "doi": doi_value,
            "authors": authors,
            "type": item.get("type"),
            "cited_by_count": item.get("cited_by_count"),
            "primary_source": source.get("display_name"),
            "is_oa": (item.get("open_access") or {}).get("is_oa"),
            "oa_status": (item.get("open_access") or {}).get("oa_status"),
        },
    }


def normalise_semantic_scholar_paper(item: dict[str, Any]) -> dict[str, Any] | None:
    paper_id = item.get("paperId")
    title = item.get("title")
    if not paper_id or not title:
        return None
    external = item.get("externalIds") or {}
    authors = [
        author.get("name", "")[:300]
        for author in (item.get("authors") or [])
        if author.get("name")
    ]
    publication_date = item.get("publicationDate")
    return {
        "resource_type": "research_paper",
        "title": str(title)[:1000],
        "summary": None,
        "canonical_url": item.get("url") or f"https://www.semanticscholar.org/paper/{paper_id}",
        "provider_id": "semantic_scholar",
        "provider_record_id": paper_id,
        "published_at": f"{publication_date}T00:00:00+00:00" if publication_date else (
            f"{item['year']}-01-01T00:00:00+00:00" if item.get("year") else None
        ),
        "access_status": "metadata_only",
        "licence_or_rights_basis": "Semantic Scholar bibliographic metadata. Linked article and abstract rights are separate.",
        "attribution": "Semantic Scholar",
        "source_payload": {
            "doi": external.get("DOI"),
            "arxiv_id": external.get("ArXiv"),
            "pubmed_id": external.get("PubMed"),
            "authors": authors,
            "venue": item.get("venue"),
            "citation_count": item.get("citationCount"),
            "reference_count": item.get("referenceCount"),
        },
    }


def normalise_pubmed_summary(uid: str, item: dict[str, Any]) -> dict[str, Any] | None:
    title = item.get("title")
    if not title:
        return None
    authors = [
        author.get("name", "")[:300]
        for author in (item.get("authors") or [])
        if author.get("name")
    ]
    doi = None
    for article_id in item.get("articleids") or []:
        if article_id.get("idtype") == "doi":
            doi = article_id.get("value")
            break
    pubdate = item.get("pubdate")
    return {
        "resource_type": "research_paper",
        "title": str(title).rstrip(".")[:1000],
        "summary": None,
        "canonical_url": f"https://pubmed.ncbi.nlm.nih.gov/{uid}/",
        "provider_id": "pubmed",
        "provider_record_id": str(uid),
        "published_at": None,
        "access_status": "metadata_only",
        "licence_or_rights_basis": "PubMed citation metadata. Abstract and article reuse rights must be assessed separately.",
        "attribution": "National Library of Medicine / PubMed",
        "source_payload": {
            "doi": doi,
            "authors": authors,
            "journal": item.get("fulljournalname") or item.get("source"),
            "publication_date_display": pubdate,
            "publication_types": item.get("pubtype", []),
            "language": item.get("lang", []),
        },
    }


@router.get("/discover/openalex")
async def discover_openalex(
    request: Request,
    q: str = Query(min_length=2, max_length=200),
    limit: int = Query(default=10, ge=1, le=25),
    subject: str = Depends(authenticated_subject),
):
    api_key = os.getenv("ORIOM7_OPENALEX_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail={"code": "openalex_api_key_not_configured"})
    pool = get_pool(request)
    payload = await _provider_get_json(
        pool, "openalex", 741902612, 0.25, "https://api.openalex.org/works",
        {"search": q, "per_page": limit, "api_key": api_key,
         "select": "id,doi,title,publication_date,type,authorships,cited_by_count,primary_location,open_access"},
    )
    results = [normalise_openalex_work(item) for item in payload.get("results", []) if isinstance(item, dict)]
    results = [item for item in results if item]
    return {"object": "academic_discovery_results", "provider": "openalex",
            "count": len(results), "data": results,
            "rights_note": "Bibliographic metadata only; open-access status does not itself establish a licence to redistribute article content."}


@router.get("/discover/semantic-scholar")
async def discover_semantic_scholar(
    request: Request,
    q: str = Query(min_length=2, max_length=200),
    limit: int = Query(default=10, ge=1, le=20),
    subject: str = Depends(authenticated_subject),
):
    pool = get_pool(request)
    api_key = os.getenv("ORIOM7_SEMANTIC_SCHOLAR_API_KEY")
    headers = {"User-Agent": "ORIOM7 academic discovery/1.0"}
    if api_key:
        headers["x-api-key"] = api_key
    payload = await _provider_get_json(
        pool, "semantic_scholar", 741902613, 1.05,
        "https://api.semanticscholar.org/graph/v1/paper/search",
        {"query": q, "limit": limit,
         "fields": "paperId,title,year,publicationDate,authors,externalIds,venue,citationCount,referenceCount,url"},
        headers,
    )
    results = [normalise_semantic_scholar_paper(item) for item in payload.get("data", []) if isinstance(item, dict)]
    results = [item for item in results if item]
    return {"object": "academic_discovery_results", "provider": "semantic_scholar",
            "count": len(results), "data": results,
            "rights_note": "Bibliographic metadata only; linked article and abstract rights are separate."}


@router.get("/discover/pubmed")
async def discover_pubmed(
    request: Request,
    q: str = Query(min_length=2, max_length=200),
    limit: int = Query(default=10, ge=1, le=25),
    subject: str = Depends(authenticated_subject),
):
    pool = get_pool(request)
    api_key = os.getenv("ORIOM7_NCBI_API_KEY")
    email = os.getenv("ORIOM7_NCBI_EMAIL")
    common = {"db": "pubmed", "tool": "ORIOM7"}
    if api_key:
        common["api_key"] = api_key
    if email:
        common["email"] = email
    search_payload = await _provider_get_json(
        pool, "pubmed", 741902614, 0.36 if not api_key else 0.12,
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
        {**common, "term": q, "retmode": "json", "retmax": limit, "sort": "relevance"},
    )
    ids = search_payload.get("esearchresult", {}).get("idlist", [])
    if not ids:
        return {"object": "academic_discovery_results", "provider": "pubmed", "count": 0, "data": [],
                "rights_note": "PubMed citation metadata only; abstract and article reuse rights are separate."}
    summary_payload = await _provider_get_json(
        pool, "pubmed", 741902614, 0.36 if not api_key else 0.12,
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
        {**common, "id": ",".join(ids), "retmode": "json"},
    )
    result_data = summary_payload.get("result", {})
    results = [
        normalise_pubmed_summary(uid, result_data[uid])
        for uid in result_data.get("uids", ids)
        if uid in result_data and isinstance(result_data[uid], dict)
    ]
    results = [item for item in results if item]
    return {"object": "academic_discovery_results", "provider": "pubmed",
            "count": len(results), "data": results,
            "rights_note": "PubMed citation metadata only; abstracts and article content are not copied."}


@router.get("/domains")
async def list_domains(
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = get_pool(request)
    async with pool.acquire() as connection:
        rows = await connection.fetch(
            """SELECT domain_id, name, record_status, taxonomy_version
               FROM technology_domains WHERE active = TRUE ORDER BY domain_id"""
        )
    return {"object": "technology_domain_list", "count": len(rows), "data": [dict(row) for row in rows]}


@router.get("/providers")
async def list_providers(
    request: Request,
    status: str | None = Query(default=None, pattern="^(proposed|terms_review|ready_for_implementation|implemented|tested|production_enabled|paused|retired)$"),
    subject: str = Depends(authenticated_subject),
):
    pool = get_pool(request)
    async with pool.acquire() as connection:
        rows = await connection.fetch(
            """SELECT provider_id,name,coverage,access_method,integration_status,
                      verification_status,official_url,api_documentation_url,enabled
               FROM resource_providers
               WHERE ($1::text IS NULL OR integration_status=$1)
               ORDER BY name""", status
        )
    return {"object": "resource_provider_list", "count": len(rows), "data": [dict(row) for row in rows]}


@router.get("/resources")
async def search_resources(
    request: Request,
    q: str | None = Query(default=None, max_length=300),
    resource_type: str | None = Query(default=None, max_length=80),
    domain_id: str | None = Query(default=None, pattern="^ORI-TEC-[0-9]{3}$"),
    provider_id: str | None = Query(default=None, max_length=80),
    access_status: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100000),
    subject: str = Depends(authenticated_subject),
):
    pool = get_pool(request)
    async with pool.acquire() as connection:
        rows = await connection.fetch(
            """SELECT DISTINCT r.resource_id::text AS resource_id,r.resource_type,r.title,
                      r.summary,r.canonical_url,r.provider_id,r.language,r.published_at,
                      r.access_status,r.licence_or_rights_basis,r.attribution,
                      r.verification_status,r.retrieved_at,
                      COALESCE(array_agg(DISTINCT d.domain_id) FILTER (WHERE d.domain_id IS NOT NULL),'{}') AS domain_ids
               FROM technology_resources r
               LEFT JOIN technology_resource_domains rd ON rd.resource_id=r.resource_id
               LEFT JOIN technology_domains d ON d.domain_id=rd.domain_id
               WHERE ($1::text IS NULL OR to_tsvector('simple',r.title || ' ' || coalesce(r.summary,'')) @@ plainto_tsquery('simple',$1))
                 AND ($2::text IS NULL OR r.resource_type=$2)
                 AND ($3::text IS NULL OR d.domain_id=$3)
                 AND ($4::text IS NULL OR r.provider_id=$4)
                 AND ($5::text IS NULL OR r.access_status=$5)
               GROUP BY r.resource_id
               ORDER BY r.retrieved_at DESC
               LIMIT $6 OFFSET $7""",
            q, resource_type, domain_id, provider_id, access_status, limit, offset
        )
    return {"object":"technology_resource_list","count":len(rows),"limit":limit,"offset":offset,"data":[dict(row) for row in rows]}


@router.get("/resources/{resource_id}")
async def get_resource(
    resource_id: UUID,
    request: Request,
    subject: str = Depends(authenticated_subject),
):
    pool = get_pool(request)
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            """SELECT r.resource_id::text AS resource_id,r.resource_type,r.title,r.summary,
                      r.canonical_url,r.provider_id,p.name AS provider_name,r.provider_record_id,
                      r.language,r.published_at,r.access_status,r.licence_or_rights_basis,
                      r.attribution,r.verification_status,r.source_payload,r.retrieved_at,
                      COALESCE(array_agg(DISTINCT d.domain_id) FILTER (WHERE d.domain_id IS NOT NULL),'{}') AS domain_ids
               FROM technology_resources r JOIN resource_providers p USING(provider_id)
               LEFT JOIN technology_resource_domains rd ON rd.resource_id=r.resource_id
               LEFT JOIN technology_domains d ON d.domain_id=rd.domain_id
               WHERE r.resource_id=$1 GROUP BY r.resource_id,p.name""", resource_id
        )
    if row is None:
        raise HTTPException(status_code=404, detail={"code":"resource_not_found"})
    return {"object":"technology_resource","data":dict(row)}


@router.post("/resources/import", status_code=201)
async def import_resources(
    payload: ResourceBatch,
    request: Request,
    ingestion_token: str | None = Header(default=None, alias="X-ORIOM7-INGESTION-TOKEN"),
):
    require_ingestion_token(request, ingestion_token)
    pool = get_pool(request)
    imported=[]
    async with pool.acquire() as connection:
        async with connection.transaction():
            for item in payload.resources:
                provider = await connection.fetchrow(
                    "SELECT provider_id FROM resource_providers WHERE provider_id=$1", item.provider_id
                )
                if provider is None:
                    raise HTTPException(status_code=422, detail={"code":"unknown_provider","provider_id":item.provider_id})
                if item.domain_ids:
                    found = await connection.fetch(
                        "SELECT domain_id FROM technology_domains WHERE domain_id=ANY($1::text[]) AND active=TRUE",
                        item.domain_ids
                    )
                    if len(found) != len(item.domain_ids):
                        raise HTTPException(status_code=422, detail={"code":"unknown_domain_id"})
                row = await connection.fetchrow(
                    """INSERT INTO technology_resources
                       (resource_type,title,summary,canonical_url,provider_id,provider_record_id,
                        language,published_at,access_status,licence_or_rights_basis,attribution,source_payload)
                       VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12::jsonb)
                       ON CONFLICT (provider_id,provider_record_id) DO UPDATE SET
                         resource_type=EXCLUDED.resource_type,title=EXCLUDED.title,
                         summary=EXCLUDED.summary,canonical_url=EXCLUDED.canonical_url,
                         language=EXCLUDED.language,published_at=EXCLUDED.published_at,
                         access_status=EXCLUDED.access_status,
                         licence_or_rights_basis=EXCLUDED.licence_or_rights_basis,
                         attribution=EXCLUDED.attribution,source_payload=EXCLUDED.source_payload,
                         retrieved_at=NOW(),updated_at=NOW()
                       RETURNING resource_id::text, title, provider_id""",
                    item.resource_type,item.title.strip(),item.summary,item.canonical_url,
                    item.provider_id,item.provider_record_id,item.language,item.published_at,
                    item.access_status,item.licence_or_rights_basis,item.attribution,
                    __import__("json").dumps(item.source_payload)
                )
                await connection.execute(
                    "DELETE FROM technology_resource_domains WHERE resource_id=$1::uuid",row["resource_id"]
                )
                if item.domain_ids:
                    for domain_id in item.domain_ids:
                        await connection.execute(
                            """INSERT INTO technology_resource_domains(resource_id,domain_id)
                               VALUES($1::uuid,$2) ON CONFLICT DO NOTHING""",row["resource_id"],domain_id
                        )
                for scheme, identifier in item.identifiers.items():
                    if not scheme.replace("_","").isalnum() or not scheme[0].isalpha() or len(scheme)>40:
                        raise HTTPException(status_code=422, detail={"code":"invalid_identifier_scheme"})
                    await connection.execute(
                        """INSERT INTO technology_resource_identifiers(resource_id,scheme,identifier)
                           VALUES($1::uuid,$2,$3) ON CONFLICT(scheme,identifier) DO NOTHING""",
                        row["resource_id"],scheme.lower(),identifier[:500]
                    )
                imported.append({"resource_id":row["resource_id"],"title":row["title"],"provider_id":row["provider_id"]})
    return {"object":"technology_resource_import","imported":len(imported),"data":imported}
