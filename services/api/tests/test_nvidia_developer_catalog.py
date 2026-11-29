from nvidia_developer_catalog import NVIDIA_DEVELOPER_CATALOG, build_seed_records


def test_seed_catalogue_contains_unique_official_urls_and_slugs():
    records = build_seed_records()
    urls = [item["canonical_url"] for item in records]
    slugs = [item["metadata"]["catalogue_slug"] for item in records]
    assert len(records) >= 15
    assert len(urls) == len(set(urls))
    assert len(slugs) == len(set(slugs))
    assert all(url.startswith("https://") for url in urls)


def test_seed_records_are_metadata_only_and_have_provenance():
    for item in build_seed_records():
        assert item["provider"] == "nvidia_developer"
        assert item["rights_status"] == "metadata_only"
        assert item["metadata"]["source_type"] == "curated_official_landing_page"
        assert item["metadata"]["verification_scope"] == "official_entry_point_only"
        assert len(item["source_record_hash"]) == 64


def test_catalogue_covers_api_sdk_models_and_physical_ai_entry_points():
    categories = {item["category"] for item in NVIDIA_DEVELOPER_CATALOG}
    assert "api_catalogue" in categories
    assert "sdk" in categories
    assert "hosted_api_catalogue" in categories
    assert "foundation_model_platform" in categories
    assert "robotics_sdk" in categories


def test_seed_endpoint_requires_operator_token(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from nvidia_developer_catalog import router

    monkeypatch.setenv("ORIOM7_RESOURCE_SCANNER_TOKEN", "scanner-secret")
    app = FastAPI()
    app.include_router(router)
    response = TestClient(app).post("/v1/resource-intelligence/nvidia/catalog/seed")
    assert response.status_code == 401
