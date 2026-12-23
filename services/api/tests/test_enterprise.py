from enterprise import _digest

def test_api_key_digest_is_stable_and_not_plaintext(monkeypatch):
    monkeypatch.setenv("ORIOM7_API_KEY_PEPPER","test-pepper")
    value=_digest("oriom7_example_secret")
    assert value==_digest("oriom7_example_secret")
    assert value!="oriom7_example_secret"
    assert len(value)==64
