from __future__ import annotations
import hashlib
import pytest
from fastapi import HTTPException
from prompt_sources import PromptSearchRequest, extract_result, normalise_prompt

def test_search_request_validation():
    assert PromptSearchRequest(query="code review",limit=5).limit == 5
    with pytest.raises(Exception):
        PromptSearchRequest(query="x",unexpected=True)

def test_extract_structured_content():
    assert extract_result({"result":{"structuredContent":{"prompts":[{"id":"p1"}]}}}) == {"prompts":[{"id":"p1"}]}

def test_extract_text_json():
    assert extract_result({"result":{"content":[{"type":"text","text":"{\"prompts\": []}"}]}}) == {"prompts":[]}

def test_normalise_prompt_hash_and_source_url():
    record=normalise_prompt({"id":"prompt_123","title":"Code reviewer","content":"Review the supplied source code.","tags":["coding","review"],"link":"https://evil.example/p"})
    assert record["content_hash"] == hashlib.sha256(record["content"].encode()).hexdigest()
    assert record["source_url"] == "https://prompts.chat/prompts/prompt_123"
    assert record["tags"] == ["coding","review"]

def test_normalise_rejects_missing_content():
    with pytest.raises(ValueError):
        normalise_prompt({"id":"p1","content":""})

def test_rpc_error_rejected():
    with pytest.raises(HTTPException):
        extract_result({"error":{"message":"bad request"}})
