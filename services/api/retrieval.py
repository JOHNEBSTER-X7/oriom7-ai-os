"""Permission-aware first-party lexical retrieval and search API."""
from __future__ import annotations

import asyncio
from contextvars import ContextVar
import hashlib
import logging
import os
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Protocol
from urllib.parse import urlsplit

import httpx

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from accessibility import authenticated_subject
from language_intelligence import normalize_language_tag, profile_query

router = APIRouter(prefix="/v1", tags=["search"])


@dataclass(frozen=True)
class SearchResult:
    source_id: str
    title: str
    canonical_url: str
    snippet: str
    provider: str
    source_type: str
    fetched_at: datetime
    published_at: datetime | None
    language: str | None
    score: float


class SearchIndex(Protocol):
    async def search(self, query: str, limit: int, language: str | None = None) -> list[SearchResult]: ...


class ExternalSearchProvider(Protocol):
    """Contract for approved external search adapters; not a live provider."""
    name: str

    async def search(self, query: str, limit: int, language: str | None = None) -> list[SearchResult]: ...


class PostgresLexicalIndex:
    """PostgreSQL full-text retrieval over documents admitted to the owned index."""

    def __init__(self, pool):
        self.pool = pool

    async def search(self, query: str, limit: int, language: str | None = None) -> list[SearchResult]:
        sql = """
            SELECT document_id::text AS source_id,
                   title,
                   canonical_url,
                   ts_headline('simple', body_text, websearch_to_tsquery('simple', $1),
                     'MaxFragments=2,MaxWords=35,MinWords=12,StartSel=<mark>,StopSel=</mark>') AS snippet,
                   provider,
                   fetched_at,
                   published_at,
                   language,
                   ts_rank(search_vector, websearch_to_tsquery('simple', $1)) AS score
            FROM search_documents
            WHERE deleted_at IS NULL
              AND index_status = 'indexed'
              AND rights_basis IS NOT NULL AND btrim(rights_basis) <> ''
              AND robots_status IN ('allowed', 'not_applicable')
              AND search_vector @@ websearch_to_tsquery('simple', $1)
              AND (NOT $4::boolean OR $3::text IS NULL OR language = $3 OR split_part(language, '-', 1) = split_part($3, '-', 1))
            ORDER BY score DESC, fetched_at DESC
            LIMIT $2
        """
        async with self.pool.acquire() as connection:
            rows = await connection.fetch(sql, query, limit, language, os.getenv("ORIOM7_LEXICAL_LANGUAGE_FILTER", "false").lower() == "true")
        return [
            SearchResult(
                source_id=row["source_id"],
                title=row["title"],
                canonical_url=row["canonical_url"],
                snippet=row["snippet"],
                provider=row["provider"] or "oriom7_index",
                source_type="oriom7_index",
                fetched_at=row["fetched_at"],
                published_at=row["published_at"],
                language=row["language"],
                score=float(row["score"]),
            )
            for row in rows
        ]


class RetrievalService:
    """Run independent retrieval paths concurrently with bounded failure isolation."""

    def __init__(self, owned_index: SearchIndex | None, external_providers: list[ExternalSearchProvider] | None = None, semantic_index: SearchIndex | None = None, provider_timeout_seconds: float = 12.0):
        self.owned_index = owned_index
        self.external_providers = external_providers or []
        self.semantic_index = semantic_index
        self.provider_timeout_seconds = max(0.1, provider_timeout_seconds)
        self._last_failures = _search_failures

    @property
    def last_failures(self) -> list[str]:
        return self._last_failures.get()

    async def search(self, query: str, limit: int, language: str | None = None, include_owned: bool = True, include_external: bool = False) -> list[SearchResult]:
        tasks: list[tuple[str, object]] = []
        if include_owned and self.owned_index is not None:
            tasks.append(("oriom7_index", self.owned_index.search(query, limit, language)))
        if include_owned and self.semantic_index is not None:
            tasks.append(("semantic_index", self.semantic_index.search(query, limit, language)))
        if include_external:
            for provider in self.external_providers:
                tasks.append((provider.name, provider.search(query, limit, language)))
        self._last_failures.set([])
        if not tasks:
            return []
        outcomes = await asyncio.gather(*[
            asyncio.wait_for(coro, timeout=self.provider_timeout_seconds)
            for _, coro in tasks
        ], return_exceptions=True)
        ranked_lists: list[list[SearchResult]] = []
        for (name, _), outcome in zip(tasks, outcomes):
            if isinstance(outcome, BaseException):
                self._last_failures.set([*self._last_failures.get(), name])
                logger.warning("search_source_failed", extra={
                    "event": "search_source_failed", "source": name,
                    "failure_type": type(outcome).__name__,
                })
                continue
            ranked_lists.append(outcome)
        scores: dict[str, float] = {}
        representatives: dict[str, SearchResult] = {}
        for ranked in ranked_lists:
            ordered = sorted(ranked, key=lambda item: item.score, reverse=True)
            for rank, item in enumerate(ordered, start=1):
                scores[item.canonical_url] = scores.get(item.canonical_url, 0.0) + 1.0 / (60 + rank)
                if item.canonical_url not in representatives:
                    representatives[item.canonical_url] = item
        preferred_language = normalize_language_tag(language)
        fused = []
        for url, item in representatives.items():
            score = scores[url]
            # Language preference is a gentle tie-breaker, never a cross-language gate.
            if preferred_language and item.language:
                if item.language.lower() == preferred_language.lower():
                    score *= 1.08
                elif item.language.split("-", 1)[0].lower() == preferred_language.split("-", 1)[0].lower():
                    score *= 1.04
            fused.append(replace(item, score=score))
        return sorted(fused, key=lambda item: item.score, reverse=True)[:limit]

class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=10, ge=1, le=50)
    language: str | None = Field(default=None, max_length=35)
    sources: list[str] = Field(default_factory=lambda: ["oriom7_index"], max_length=2)

    @field_validator("language")
    @classmethod
    def validate_language(cls, value):
        return normalize_language_tag(value)

    @field_validator("sources")
    @classmethod
    def validate_sources(cls, value):
        allowed = {"oriom7_index", "external"}
        if not value or any(source not in allowed for source in value):
            raise ValueError("sources must contain oriom7_index and/or external")
        return list(dict.fromkeys(value))


@router.post("/search")
async def search(
    payload: SearchRequest,
    request: Request,
    subject: str = Depends(authenticated_subject),
) -> dict:
    service: RetrievalService | None = getattr(request.app.state, "retrieval_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail={
            "code": "search_index_not_configured",
            "message": "The ORIOM7 search index is not configured.",
        })
    query_profile = profile_query(
        payload.query, payload.language, getattr(request.app.state, "language_detector", None)
    )
    try:
        results = await service.search(
            query_profile.normalized_query, payload.limit,
            query_profile.requested_language or (query_profile.detected_language if (query_profile.language_confidence or 0) >= 0.70 else None),
            include_owned="oriom7_index" in payload.sources,
            include_external="external" in payload.sources,
        )
    except ExternalSearchUnavailable:
        raise HTTPException(status_code=502, detail={
            "code": "external_search_unavailable",
            "message": "An explicitly requested external search provider is unavailable.",
        })
    unavailable_sources = []
    if "external" in payload.sources and not service.external_providers:
        unavailable_sources.append("external")
    if "oriom7_index" in payload.sources and service.owned_index is None:
        unavailable_sources.append("oriom7_index")
    failed_sources = list(service.last_failures)
    return {
        "query": query_profile.normalized_query,
        "language_profile": {
            "requested_language": query_profile.requested_language,
            "detected_script": query_profile.detected_script,
            "script_distribution": query_profile.script_distribution,
            "language_identified": query_profile.language_identified,
            "detected_language": query_profile.detected_language,
            "language_confidence": query_profile.language_confidence,
        },
        "status": "partial" if unavailable_sources or failed_sources else "completed",
        "unavailable_sources": unavailable_sources,
        "failed_sources": failed_sources,
        "results": [
            {
                "id": result.source_id,
                "title": result.title,
                "url": result.canonical_url,
                "snippet": result.snippet,
                "source_type": result.source_type,
                "provider": result.provider,
                "retrieved_at": result.fetched_at.isoformat(),
                "published_at": result.published_at.isoformat() if result.published_at else None,
                "language": result.language,
                "score": result.score,
            }
            for result in results
        ],
        "external_search_configured": bool(service.external_providers),
    }

logger = logging.getLogger("oriom7.search")
_search_failures: ContextVar[list[str]] = ContextVar("oriom7_search_failures", default=[])


class ExternalSearchUnavailable(Exception):
    pass


class SerpApiGoogleSearch:
    """Optional Google web-results adapter using the SerpApi search endpoint.

    Results are transient retrieval candidates. This adapter does not crawl,
    persist, or claim ownership of third-party page content.
    """

    name = "serpapi_google"

    def __init__(self, api_key: str, country: str = "gb", timeout_seconds: float = 15.0):
        self.api_key = api_key
        self.country = country.lower()
        self.timeout_seconds = timeout_seconds

    async def search(self, query: str, limit: int, language: str | None = None) -> list[SearchResult]:
        params = {
            "engine": "google",
            "q": query,
            "api_key": self.api_key,
            "num": min(limit, 20),
            "gl": self.country,
            "output": "json",
        }
        if language:
            params["hl"] = language.lower()
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.get("https://serpapi.com/search.json", params=params)
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError("External search response must be a JSON object")
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("external_search_provider_failed", extra={"provider": self.name})
            raise ExternalSearchUnavailable(self.name) from exc

        metadata = data.get("search_metadata") or {}
        if not isinstance(metadata, dict) or data.get("error") or metadata.get("status") not in (None, "Success"):
            logger.warning("external_search_provider_failed", extra={"provider": self.name})
            raise ExternalSearchUnavailable(self.name)

        organic_results = data.get("organic_results") or []
        if not isinstance(organic_results, list):
            raise ExternalSearchUnavailable(self.name)
        fetched_at = datetime.now(timezone.utc)
        results = []
        for position, item in enumerate(organic_results[:limit], start=1):
            if not isinstance(item, dict):
                continue
            title = item.get("title")
            url = item.get("link")
            if not isinstance(title, str) or not title.strip() or not isinstance(url, str):
                continue
            parsed = urlsplit(url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                continue
            snippet = item.get("snippet") or ""
            fingerprint = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
            results.append(SearchResult(
                source_id=f"serpapi-{fingerprint}",
                title=title.strip(),
                canonical_url=url,
                snippet=snippet[:2000] if isinstance(snippet, str) else "",
                provider=self.name,
                source_type="external",
                fetched_at=fetched_at,
                published_at=None,
                language=language,
                score=1.0 / position,
            ))
        return results


def build_external_search_providers_from_env() -> list[ExternalSearchProvider]:
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        return []
    return [SerpApiGoogleSearch(api_key, os.getenv("ORIOM7_SEARCH_COUNTRY", "gb"))]
