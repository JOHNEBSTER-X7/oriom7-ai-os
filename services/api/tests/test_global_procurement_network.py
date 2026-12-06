from decimal import Decimal
import pytest
from pydantic import ValidationError
from global_procurement_network import (
    ProcurementOpportunityCreate, RecurringPlanCreate, SupplierResponseCreate,
    compare_supplier_responses,
)


def test_procurement_value_requires_currency_pair():
    with pytest.raises(ValidationError):
        ProcurementOpportunityCreate(
            buyer_name="Public Authority", country_code="GB", title="Supply of compute",
            category="IT hardware", source_url="https://example.gov/tender/1",
            estimated_value="100000")
    with pytest.raises(ValidationError):
        ProcurementOpportunityCreate(
            buyer_name="Public Authority", country_code="GB", title="Supply of compute",
            category="IT hardware", source_url="https://example.gov/tender/1",
            estimated_value="100000", currency="USDX")


def test_tender_deadline_cannot_precede_publication():
    with pytest.raises(ValidationError):
        ProcurementOpportunityCreate(
            buyer_name="Public Authority", country_code="GB", title="Supply of compute",
            category="IT hardware", source_url="https://example.gov/tender/1",
            published_at="2026-05-10T10:00:00Z",
            submission_deadline="2026-05-09T10:00:00Z")


def test_recurring_procurement_value_requires_currency_pair():
    with pytest.raises(ValidationError):
        RecurringPlanCreate(
            buyer_prospect_id="00000000-0000-0000-0000-000000000001",
            name="Annual server refresh", category="IT hardware", cadence="annually",
            estimated_value="250000")


def test_supplier_response_quote_requires_currency_pair():
    with pytest.raises(ValidationError):
        SupplierResponseCreate(
            supplier_prospect_id="00000000-0000-0000-0000-000000000001",
            quoted_value="50000")


def test_comparison_ranks_price_and_delivery_within_currency_only():
    result = compare_supplier_responses([
        {"response_id":"a","supplier_prospect_id":"s1","supplier_name":"Supplier A",
         "quoted_value":"10000","currency":"USD","delivery_days":30,"response_status":"bid_preparation"},
        {"response_id":"b","supplier_prospect_id":"s2","supplier_name":"Supplier B",
         "quoted_value":"12000","currency":"USD","delivery_days":15,"response_status":"bid_preparation"},
        {"response_id":"c","supplier_prospect_id":"s3","supplier_name":"Supplier C",
         "quoted_value":"8000","currency":"GBP","delivery_days":45,"response_status":"bid_preparation"},
        {"response_id":"d","supplier_prospect_id":"s4","supplier_name":"Supplier D",
         "quoted_value":None,"currency":None,"delivery_days":20,"response_status":"research_candidate"},
    ])
    usd = result["by_currency"]["USD"]
    assert usd[0]["response_id"] == "b"
    assert usd[0]["comparison_score"] == 90.0
    assert "GBP" in result["by_currency"]
    assert any("Currencies are not converted" in item for item in result["limitations"])


def test_comparison_ignores_missing_price_and_keeps_currency_buckets_separate():
    result = compare_supplier_responses([
        {"response_id":"a","supplier_prospect_id":"s1","supplier_name":"Supplier A",
         "quoted_value":None,"currency":None,"delivery_days":5},
        {"response_id":"b","supplier_prospect_id":"s2","supplier_name":"Supplier B",
         "quoted_value":"100","currency":"EUR","delivery_days":None},
    ])
    assert list(result["by_currency"]) == ["EUR"]
    assert result["by_currency"]["EUR"][0]["comparison_score"] == 60.0
