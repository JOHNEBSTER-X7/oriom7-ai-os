"""Minimal ORIOM7 Developer API client (Python 3.10+, stdlib only)."""
from __future__ import annotations
import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

class Oriom7Client:
    def __init__(self, api_key: str, base_url: str = "https://api.oriom7.com"):
        if not api_key:
            raise ValueError("api_key is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def request(self, path: str, method: str = "GET", body: dict | None = None):
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode()
        req = Request(self.base_url + path, data=data, headers=headers, method=method)
        try:
            with urlopen(req, timeout=30) as response:
                return json.loads(response.read().decode())
        except HTTPError as exc:
            payload = exc.read().decode(errors="replace")
            raise RuntimeError(f"ORIOM7 API error {exc.code}: {payload}") from exc

    def search_prompts(self, query: str, **options):
        params = urlencode({"q": query, **options})
        return self.request(f"/v1/prompt-catalogue/search?{params}")

    def get_prompt(self, record_id: str):
        from urllib.parse import quote
        return self.request(f"/v1/prompt-catalogue/{quote(record_id, safe='')}")
