from global_commerce_discovery import build_discovery_query, DiscoveryRequest
from pydantic import ValidationError
import pytest

def test_country_and_role_query_is_specific():
    q = build_discovery_query("GB","GPU servers","manufacturer")
    assert "GPU servers" in q
    assert "manufacturer factory" in q
    assert "United Kingdom" in q
    assert "official website" in q

def test_china_query_uses_simplified_chinese_by_default():
    q = build_discovery_query("CN","semiconductor components","oem_odm")
    assert "China" in q
    assert "Simplified Chinese" in q

def test_discovery_request_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        DiscoveryRequest(country_code="GB",sector="servers",target_role="manufacturer",send_message=True)

def test_discovery_request_caps_result_count():
    with pytest.raises(ValidationError):
        DiscoveryRequest(country_code="GB",sector="servers",target_role="manufacturer",limit=100)
