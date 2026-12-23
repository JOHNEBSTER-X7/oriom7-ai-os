import base64, hashlib, re
import pytest
from fastapi import HTTPException
from oauth import _hash, _validate_redirects, SCOPES, ACCESS_TTL, CODE_TTL_SECONDS, REFRESH_TTL_DAYS

def test_oauth_secret_hash_is_pepper_bound(monkeypatch):
    monkeypatch.setenv("ORIOM7_OAUTH_SECRET_PEPPER","first-pepper")
    first=_hash("client-secret")
    assert first==_hash("client-secret")
    monkeypatch.setenv("ORIOM7_OAUTH_SECRET_PEPPER","second-pepper")
    assert first!=_hash("client-secret")

def test_oauth_scope_allowlist_is_explicit():
    assert SCOPES=={"prompt:read"}

def test_redirect_uri_requires_https_except_loopback():
    _validate_redirects(["https://app.example.com/oauth/callback","http://localhost:3000/callback"])
    with pytest.raises(HTTPException):
        _validate_redirects(["http://app.example.com/callback"])

def test_pkce_s256_challenge_derivation():
    verifier="A"*43
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}",challenge)

def test_oauth_token_lifetimes_are_bounded():
    assert ACCESS_TTL==900
    assert CODE_TTL_SECONDS==300
    assert REFRESH_TTL_DAYS==30
