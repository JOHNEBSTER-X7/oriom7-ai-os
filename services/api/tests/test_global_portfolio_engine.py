from decimal import Decimal
import pytest

from global_portfolio_engine import BusinessUnitCreate, MarketEntryCreate, CapacityPlanCreate

def test_business_unit_accepts_supported_model():
    item = BusinessUnitCreate(name="AI Platform", sector="Technology", business_model="saas")
    assert item.business_model == "saas"

def test_business_unit_rejects_unknown_model():
    with pytest.raises(ValueError):
        BusinessUnitCreate(name="AI Platform", sector="Technology", business_model="magic")

def test_market_sizes_require_som_not_greater_than_sam():
    item = MarketEntryCreate(unit_id="00000000-0000-0000-0000-000000000001",
        country_code="GB", industry="Software", tam=Decimal("1000"),
        sam=Decimal("500"), som=Decimal("100"))
    item.validate_market_sizes()
    with pytest.raises(ValueError):
        bad = MarketEntryCreate(unit_id="00000000-0000-0000-0000-000000000001",
            country_code="GB", industry="Software", tam=Decimal("100"),
            sam=Decimal("500"), som=Decimal("100"))
        bad.validate_market_sizes()

def test_capacity_inputs_are_non_negative():
    with pytest.raises(ValueError):
        CapacityPlanCreate(unit_id="00000000-0000-0000-0000-000000000001",
            name="Compute expansion", target_date="2030-01-01", workforce_fte=-1)
