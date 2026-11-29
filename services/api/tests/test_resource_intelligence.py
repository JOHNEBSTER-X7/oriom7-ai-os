import pytest

from resource_intelligence import NVIDIA_FEED_URL, parse_nvidia_feed


def test_parse_nvidia_feed_extracts_metadata_and_product_tags():
    payload = [{
        "title": "Build a RAG pipeline",
        "excerpt": "An overview of retrieval augmented generation.",
        "content_type": "Blog",
        "products": ["NeMo", "NIM"],
        "learning_levels": ["Intermediate"],
        "featured": True,
        "created_at": 1721722500,
        "links": [{"url": "https://developer.nvidia.com/blog/example#section", "text": "Learn more"}],
    }]
    items = parse_nvidia_feed(payload)
    assert len(items) == 1
    item = items[0]
    assert item["title"] == "Build a RAG pipeline"
    assert item["products"] == ["NeMo", "NIM"]
    assert item["resource_type"] == "Blog"
    assert item["featured"] is True
    assert item["canonical_url"] == "https://developer.nvidia.com/blog/example"
    assert item["rights_status"] == "metadata_only"
    assert item["source_feed_url"] == NVIDIA_FEED_URL


def test_parser_deduplicates_links_and_records():
    payload = [
        {"title": "Same item", "links": [{"url": "https://developer.nvidia.com/x"}, {"url": "https://developer.nvidia.com/x#top"}]},
        {"title": "Same item revised", "links": [{"url": "https://developer.nvidia.com/x"}]},
    ]
    items = parse_nvidia_feed(payload)
    assert len(items) == 1
    assert items[0]["title"] == "Same item revised"


def test_parser_rejects_unsafe_resource_urls():
    payload = [{
        "title": "Unsafe links",
        "links": [
            {"url": "javascript:alert(1)"},
            {"url": "file:///etc/passwd"},
            {"url": "https://user:pass@example.com/private"},
            {"url": "https://example.com:8443/private"},
        ],
    }]
    assert parse_nvidia_feed(payload) == []


def test_parser_accepts_wrapped_feed_shape():
    payload = {"items": [{"title": "Wrapped", "links": [{"url": "https://example.org/item"}]}]}
    assert parse_nvidia_feed(payload)[0]["title"] == "Wrapped"


def test_parser_rejects_invalid_top_level_shape():
    with pytest.raises(ValueError):
        parse_nvidia_feed({"unexpected": "shape"})


def test_parser_enforces_record_limit():
    from resource_intelligence import MAX_RECORDS
    with pytest.raises(ValueError):
        parse_nvidia_feed([{}] * (MAX_RECORDS + 1))


def test_scanner_endpoint_requires_operator_token(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from resource_intelligence import router

    monkeypatch.setenv("ORIOM7_RESOURCE_SCANNER_TOKEN", "scanner-secret")
    app = FastAPI()
    app.include_router(router)
    response = TestClient(app).get("/v1/resource-intelligence/resources")
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "resource_scanner_unauthorised"


def test_scanner_fails_closed_when_token_not_configured(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from resource_intelligence import router

    monkeypatch.delenv("ORIOM7_RESOURCE_SCANNER_TOKEN", raising=False)
    app = FastAPI()
    app.include_router(router)
    response = TestClient(app).get(
        "/v1/resource-intelligence/resources",
        headers={"X-ORIOM7-RESOURCE-SCANNER-TOKEN": "anything"},
    )
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "resource_scanner_not_configured"
