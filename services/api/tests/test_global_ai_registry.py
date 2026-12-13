from pydantic import ValidationError
import pytest

from global_ai_registry import RegistryEntityInput


def valid_record():
    return {
        "slug": "test-model",
        "entity_type": "model",
        "name": "Test Model",
        "region": "International",
        "description": "A test foundation model record for validating the ORIOM7 registry contract.",
        "official_url": "https://example.org/model",
        "source_records": [{"url": "https://example.org/model", "source_type": "official"}],
        "weights_access": "unknown",
        "commercial_use_status": "unknown",
    }


def test_registry_record_accepts_unknown_licence_as_unknown():
    record = RegistryEntityInput.model_validate(valid_record())
    assert record.weights_access == "unknown"
    assert record.commercial_use_status == "unknown"


def test_registry_record_rejects_non_https_official_url():
    value = valid_record()
    value["official_url"] = "http://example.org/model"
    with pytest.raises(ValidationError):
        RegistryEntityInput.model_validate(value)


def test_registry_record_rejects_unverified_source_without_https():
    value = valid_record()
    value["source_records"] = [{"url": "http://example.org/model"}]
    with pytest.raises(ValidationError):
        RegistryEntityInput.model_validate(value)


def test_registry_record_rejects_unknown_weights_label():
    value = valid_record()
    value["weights_access"] = "source-available"
    with pytest.raises(ValidationError):
        RegistryEntityInput.model_validate(value)
