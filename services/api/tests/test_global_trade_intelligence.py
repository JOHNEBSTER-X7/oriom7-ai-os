from decimal import Decimal
import pytest
from pydantic import ValidationError
from global_trade_intelligence import (
    CHECK_KEYS, FreightQuoteCreate, TradeDocumentCreate, calculate_freight_total,
    calculate_readiness, validate_trade_document,
)


def test_freight_quote_total_adds_operator_supplied_components():
    result = calculate_freight_total({
        "currency": "USD", "base_freight": Decimal("1200.00"),
        "surcharges": Decimal("125.50"), "insurance": Decimal("40"),
        "handling": Decimal("35.25"),
    })
    assert result["total"] == "1400.75"
    assert result["currency"] == "USD"
    assert result["estimate_only"] is True


def test_freight_quote_rejects_negative_costs_and_bad_currency():
    with pytest.raises(ValidationError):
        FreightQuoteCreate(provider_name="Carrier Ltd", currency="USD", base_freight=-1)
    with pytest.raises(ValidationError):
        FreightQuoteCreate(provider_name="Carrier Ltd", currency="USDX", base_freight=10)


def test_trade_document_calculates_line_totals_and_preserves_manual_hs_code():
    payload = TradeDocumentCreate(
        document_type="pro_forma_invoice", seller_name="Seller Ltd", buyer_name="Buyer Ltd",
        currency="USD", origin_country="CN", destination_country="GB",
        line_items=[
            {"sku":"GPU-01","description":"GPU server","quantity":"2","unit_price":"4500",
             "hs_code":"847150","country_of_origin":"CN"},
            {"description":"Rack","quantity":"1","unit_price":"800"}
        ])
    result = validate_trade_document(payload)
    assert result["goods_total"] == "9800.00"
    assert result["line_items"][0]["line_total"] == "9000.00"
    assert result["line_items"][0]["hs_code"] == "847150"
    assert "not been classified or verified" in result["notice"]


def test_trade_document_rejects_zero_quantity_and_bad_origin_code():
    with pytest.raises(ValidationError):
        TradeDocumentCreate(
            document_type="packing_list", seller_name="Seller Ltd", buyer_name="Buyer Ltd",
            currency="USD", origin_country="CN", destination_country="GB",
            line_items=[{"description":"Part","quantity":"0"}])
    with pytest.raises(ValidationError):
        TradeDocumentCreate(
            document_type="packing_list", seller_name="Seller Ltd", buyer_name="Buyer Ltd",
            currency="USD", origin_country="CN", destination_country="GB",
            line_items=[{"description":"Part","quantity":"1","country_of_origin":"CHN"}])


def test_readiness_requires_all_prechecks_and_never_authorises_transaction():
    checks = [{"check_key": key, "status": "pending"} for key in CHECK_KEYS]
    initial = calculate_readiness(checks)
    assert initial["status"] == "preparation"
    assert initial["transaction_authorised"] is False
    checks = [{"check_key": key, "status": ("complete" if key != "human_approval" else "pending")}
              for key in CHECK_KEYS]
    ready = calculate_readiness(checks)
    assert ready["status"] == "ready_for_human_review"
    assert ready["human_approval_recorded"] is False
    assert ready["transaction_authorised"] is False


def test_readiness_surfaces_blockers_and_not_applicable_as_closed():
    checks = [{"check_key": key, "status": "not_applicable"} for key in CHECK_KEYS]
    checks[0]["status"] = "needs_review"
    result = calculate_readiness(checks)
    assert result["status"] == "blocked"
    assert result["needs_review"] == ["hs_classification_review"]
