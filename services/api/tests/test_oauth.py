import pytest
from fastapi import HTTPException
from oauth import _hash, _validate_redirects, SCOPES, TOKEN_TTL_SECONDS

def test_oauth_secret_hash_is_pepper_bound(monkeypatch):
    monkeypatch.setenv("ORIOM7_OAUTH_SECRET_PEPPER","first-pepper")
    first=_hash("client-secret")
    assert first==_hash("client-secret")
    monkeypatch.setenv("ORIOM7_OAUTH_SECRET_PEPPER","second-pepper")
    assert first!=_hash("client-secret")

def test_oauth_scope_allowlist_is_explicit():
    assert "prompt:read" in SCOPES
    assert "admin" not in SCOPES

def test_redirect_uri_requires_https_except_loopback():
    _validate_redirects(["https://app.example.com/oauth/callback","http://localhost:3000/callback"])
    with pytest.raises(HTTPException):
        _validate_redirects(["http://app.example.com/callback"])

def test_access_token_ttl_is_fifteen_minutes():
    assert TOKEN_TTL_SECONDS==900
