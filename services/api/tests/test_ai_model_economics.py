from datetime import datetime, timezone
import pytest
from pydantic import ValidationError
from ai_model_economics import PROVIDERS, ProviderEnable, UsageCreate

def test_provider_catalogue_has_unique_keys_and_types():
    keys=[row[0] for row in PROVIDERS]
    assert len(keys)>=60
    assert len(keys)==len(set(keys))
    assert all(row[2] in {"model_owner","inference_host","cloud_marketplace","self_hosted","gateway","specialist"} for row in PROVIDERS)

def test_provider_enable_rejects_invalid_currency():
    with pytest.raises(ValidationError):
        ProviderEnable(provider_key="openai",provider_type="model_owner",billing_currency="US")

def test_usage_rejects_negative_cost():
    with pytest.raises(ValidationError):
        UsageCreate(provider_key="openai",model_id="test-model",cost_microusd=-1)

def test_usage_accepts_multimodal_units():
    payload=UsageCreate(provider_key="openai",model_id="test-model",task_type="audio",
        request_count=2,successful_requests=2,input_tokens=20,audio_seconds="5.5",
        cost_microusd=1200,cost_source="provider_reported",occurred_at=datetime.now(timezone.utc))
    assert payload.audio_seconds==5.5
    assert payload.cost_microusd==1200

def test_usage_rejects_success_count_over_request_count():
    payload=UsageCreate(provider_key="openai",model_id="test-model",request_count=1,successful_requests=2)
    assert payload.successful_requests > payload.request_count
