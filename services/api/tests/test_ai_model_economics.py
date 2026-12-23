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
    with pytest.raises(ValidationError):
        UsageCreate(provider_key="openai",model_id="test-model",request_count=1,successful_requests=2)

from ai_billing import InvoiceImport, InvoiceLineInput, RateCardCreate
from model_orchestration import AnthropicMessagesProvider, BedrockClaudeProvider, GeminiGenerateContentProvider, VertexGeminiProvider, build_orchestrator_from_env

def test_native_provider_adapters_are_available():
    assert AnthropicMessagesProvider.__name__ == "AnthropicMessagesProvider"
    assert GeminiGenerateContentProvider.__name__ == "GeminiGenerateContentProvider"
    assert BedrockClaudeProvider.__name__ == "BedrockClaudeProvider"
    assert VertexGeminiProvider.__name__ == "VertexGeminiProvider"

def test_rate_card_requires_non_negative_prices():
    with pytest.raises(ValidationError):
        RateCardCreate(provider_key="openai",model_id="model-x",input_cost_per_million=-1,
                       output_cost_per_million=1,effective_from=datetime.now(timezone.utc),source_label="provider pricing")

def test_invoice_import_rejects_line_total_mismatch():
    with pytest.raises(ValidationError):
        InvoiceImport(provider_key="openai",external_invoice_id="inv-1",currency="USD",
                      invoice_total_minor=100,lines=[InvoiceLineInput(description="model usage",amount_minor=99)])

def test_native_provider_configuration_is_opt_in(monkeypatch):
    monkeypatch.setenv("ORIOM7_NATIVE_PROVIDERS","anthropic,google_ai,aws_bedrock,google_vertex")
    monkeypatch.setenv("ANTHROPIC_API_KEY","test-anthropic")
    monkeypatch.setenv("ORIOM7_ANTHROPIC_MODEL","claude-test")
    monkeypatch.setenv("GOOGLE_API_KEY","test-google")
    monkeypatch.setenv("ORIOM7_GOOGLE_AI_MODEL","gemini-test")
    monkeypatch.setenv("ORIOM7_AWS_BEDROCK_MODEL","anthropic.claude-test")
    monkeypatch.setenv("ORIOM7_GOOGLE_VERTEX_MODEL","gemini-test")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT","oriom-test")
    monkeypatch.setenv("ORIOM7_MODEL_PRIMARY","anthropic")
    monkeypatch.setenv("ORIOM7_MODEL_FALLBACK","google_ai")
    orchestrator=build_orchestrator_from_env()
    assert [p.name for p in orchestrator.providers][:4] == ["anthropic","google_ai","aws_bedrock","google_vertex"]
