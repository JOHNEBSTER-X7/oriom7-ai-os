from decimal import Decimal
import pytest

from global_scale_engine import calculate_scenario, ScenarioCreate

def test_trillion_scale_cagr_is_calculated():
    result = calculate_scenario(Decimal("1000000000"), Decimal("1000000000000"), 20)
    assert result["status"] == "calculable"
    assert Decimal(result["required_cagr_percent"]) > 0
    assert len(result["annual_path"]) == 21

def test_zero_baseline_does_not_invent_cagr():
    result = calculate_scenario(Decimal("0"), Decimal("50000000000000"), 30)
    assert result["status"] == "baseline_required"
    assert result["required_cagr_percent"] is None

def test_metric_types_are_separate():
    with pytest.raises(ValueError):
        ScenarioCreate(name="Global scenario", metric="arr_gmv", baseline_amount=0,
                       target_amount=100, horizon_years=10,
                       baseline_date="2026-01-01", target_date="2036-01-01")

def test_target_cannot_be_below_baseline():
    with pytest.raises(ValueError):
        calculate_scenario(Decimal("100"), Decimal("99"), 5)
