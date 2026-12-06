from decimal import Decimal
import pytest
from pydantic import ValidationError
from global_commerce_operations import calculate_landed_cost, LandedCostInput, OpportunityStage, CHECKS

def test_landed_cost_includes_all_user_supplied_components_and_fx():
    result=calculate_landed_cost({"currency":"EUR","reporting_currency":"USD","fx_to_reporting":Decimal("1.1"),
      "unit_price":Decimal("100"),"quantity":Decimal("2"),"freight":Decimal("20"),
      "insurance":Decimal("5"),"duty":Decimal("10"),"taxes":Decimal("15"),
      "handling":Decimal("5"),"other_costs":Decimal("0")})
    assert result["source_currency_total"]=="255.00"
    assert result["reporting_currency_total"]=="280.50"
    assert result["landed_unit_cost"]=="140.2500"

def test_zero_or_negative_fx_is_rejected():
    with pytest.raises(ValidationError):
        LandedCostInput(currency="USD",fx_to_reporting=0,unit_price=1,quantity=1)

def test_pipeline_stage_is_constrained():
    with pytest.raises(ValidationError):
        OpportunityStage(stage="payment_sent",rationale="not a valid pipeline stage")

def test_due_diligence_checklist_covers_core_risk_areas():
    assert "sanctions_and_restricted_party_screening" in CHECKS
    assert "bank_account_independently_verified" in CHECKS
    assert "export_control_review" in CHECKS
