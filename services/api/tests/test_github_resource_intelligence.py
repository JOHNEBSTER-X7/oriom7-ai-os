import pytest

from github_resource_intelligence import (
    GITHUB_ORGANISATIONS,
    parse_github_repositories,
)


def _repo(**overrides):
    row = {
        "id": 123,
        "node_id": "R_123",
        "name": "cuda-samples",
        "full_name": "NVIDIA/cuda-samples",
        "html_url": "https://github.com/NVIDIA/cuda-samples",
        "description": "CUDA examples",
        "private": False,
        "owner": {"login": "NVIDIA"},
        "topics": ["cuda", "gpu"],
        "language": "C++",
        "default_branch": "master",
        "archived": False,
        "disabled": False,
        "fork": False,
        "stargazers_count": 100,
        "forks_count": 20,
        "open_issues_count": 3,
        "pushed_at": "2026-11-20T12:00:00Z",
        "license": {"spdx_id": "BSD-3-Clause", "name": "BSD 3-Clause"},
    }
    row.update(overrides)
    return row


def test_parser_extracts_metadata_only_repository_record():
    item = parse_github_repositories([_repo()], "NVIDIA")[0]
    assert item["provider"] == "github_nvidia"
    assert item["canonical_url"] == "https://github.com/NVIDIA/cuda-samples"
    assert item["resource_type"] == "GitHub Repository"
    assert item["products"] == ["cuda", "gpu"]
    assert item["metadata"]["language"] == "C++"
    assert item["metadata"]["license_spdx_id"] == "BSD-3-Clause"
    assert item["rights_status"] == "metadata_only"
    assert item["metadata"]["stargazers_count"] == 100


def test_parser_ignores_private_and_wrong_owner_records():
    private = _repo(private=True)
    wrong_owner = _repo(owner={"login": "someone-else"})
    assert parse_github_repositories([private, wrong_owner], "NVIDIA") == []


def test_parser_rejects_noncanonical_or_unsafe_repository_urls():
    unsafe = _repo(html_url="https://user:pass@github.com/NVIDIA/cuda-samples")
    wrong_host = _repo(html_url="https://github.example/NVIDIA/cuda-samples")
    assert parse_github_repositories([unsafe, wrong_host], "NVIDIA") == []


def test_parser_rejects_unapproved_organisation():
    with pytest.raises(ValueError):
        parse_github_repositories([_repo()], "some-random-org")


def test_parser_rejects_non_array_and_oversized_page():
    with pytest.raises(ValueError):
        parse_github_repositories({}, "NVIDIA")
    with pytest.raises(ValueError):
        parse_github_repositories([{}] * 101, "NVIDIA")


def test_nvlabs_is_kept_as_a_separate_provider():
    row = _repo(
        name="some-project",
        full_name="NVlabs/some-project",
        html_url="https://github.com/NVlabs/some-project",
        owner={"login": "NVlabs"},
    )
    item = parse_github_repositories([row], "NVlabs")[0]
    assert item["provider"] == "github_nvlabs"
    assert item["metadata"]["owner"] == "NVlabs"


def test_github_scan_requires_operator_token(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from github_resource_intelligence import router

    monkeypatch.setenv("ORIOM7_RESOURCE_SCANNER_TOKEN", "scanner-secret")
    app = FastAPI()
    app.include_router(router)
    response = TestClient(app).post("/v1/resource-intelligence/github/scan")
    assert response.status_code == 401
