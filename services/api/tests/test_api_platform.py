import hashlib,hmac
from api_platform import _digest,_required_scope,PLAN_LIMITS

def test_key_digest_is_pepper_bound(monkeypatch):
    monkeypatch.setenv("ORIOM7_API_KEY_PEPPER","one")
    a=_digest("oriom7_secret")
    monkeypatch.setenv("ORIOM7_API_KEY_PEPPER","two")
    assert a!=_digest("oriom7_secret")

def test_route_scope_mapping():
    assert _required_scope("/v1/prompt-evaluation/run","POST")=="evaluation:run"
    assert _required_scope("/v1/marketplace/listings","GET")=="marketplace:read"
    assert _required_scope("/v1/assistant/responses","POST")=="prompt:read"

def test_plan_quotas_are_explicit():
    assert PLAN_LIMITS["free"]==1000
    assert PLAN_LIMITS["enterprise"] is None
