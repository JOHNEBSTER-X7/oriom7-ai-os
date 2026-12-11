import os
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from catalog import ResourceInput, router


def test_resource_requires_https_url():
    with pytest.raises(ValueError):
        ResourceInput(resource_type="research_paper",title="Paper",canonical_url="http://example.org/paper",provider_id="openalex")


def test_resource_rejects_full_text_payload():
    with pytest.raises(ValueError):
        ResourceInput(resource_type="research_paper",title="Paper",canonical_url="https://example.org/paper",provider_id="openalex",source_payload={"full_text":"not allowed"})


def test_resource_rejects_unknown_resource_type():
    with pytest.raises(ValueError):
        ResourceInput(resource_type="made_up",title="Item",canonical_url="https://example.org/item",provider_id="openalex")


def test_resource_validates_access_status():
    with pytest.raises(ValueError):
        ResourceInput(resource_type="dataset",title="Dataset",canonical_url="https://example.org/data",provider_id="zenodo",access_status="free_everything")


def test_catalog_import_requires_operator_token(monkeypatch):
    monkeypatch.setenv("ORIOM7_INGESTION_TOKEN","catalog-secret")
    app=FastAPI()
    app.include_router(router)
    response=TestClient(app).post("/v1/catalog/resources/import",json={"resources":[{"resource_type":"research_paper","title":"A paper","canonical_url":"https://example.org/paper","provider_id":"openalex"}]})
    assert response.status_code==401
