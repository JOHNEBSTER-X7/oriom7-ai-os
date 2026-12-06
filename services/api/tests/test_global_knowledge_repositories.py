from fastapi import FastAPI
from fastapi.testclient import TestClient
from global_knowledge_repositories import router

def client():
    app=FastAPI()
    app.include_router(router)
    return TestClient(app)

def test_accessibility_contract_is_explicitly_non_executing():
    c=client()
    # Authentication dependency is deliberately not bypassed.
    assert c.get("/v1/global-knowledge/accessibility-contract").status_code == 401

def test_language_tags_and_country_codes_are_validated():
    from global_knowledge_repositories import LanguageCatalogCreate, CountryCatalogCreate
    from pydantic import ValidationError
    try:
        CountryCatalogCreate(country_code="GBR",country_name="United Kingdom")
        assert False
    except ValidationError:
        pass
    try:
        LanguageCatalogCreate(language_tag="x"*36,language_name="Example")
        assert False
    except ValidationError:
        pass

def test_source_candidate_requires_documented_rights_basis():
    from global_knowledge_repositories import SourceCandidateCreate
    from pydantic import ValidationError
    try:
        SourceCandidateCreate(repository_key="business_registry",source_name="Registry",
            source_url="https://example.org",rights_basis="short")
        assert False
    except ValidationError:
        pass
