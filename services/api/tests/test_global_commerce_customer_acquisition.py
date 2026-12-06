from decimal import Decimal
from global_commerce_customer_acquisition import segment_buyer, forecast_by_currency

def test_buyer_segments_require_recorded_evidence():
    assert segment_buyer(None)["segment"]=="unassessed"
    assert segment_buyer({"buyer_likelihood_score":45,"buyer_signal_count":2,"buyer_likelihood":"strong_signals"})["segment"]=="strong_demand_signals"
    assert segment_buyer({"buyer_likelihood_score":20,"buyer_signal_count":1})["segment"]=="developing_demand_signals"

def test_forecast_keeps_currencies_separate_and_applies_stage_weights():
    result=forecast_by_currency([
      {"currency":"USD","stage":"negotiation","estimated_value":"10000"},
      {"currency":"USD","stage":"identified","estimated_value":"20000"},
      {"currency":"GBP","stage":"won","estimated_value":"5000"}])
    assert result["USD"]["pipeline_value"]=="30000.00"
    assert result["USD"]["weighted_value"]=="8000.00"
    assert result["GBP"]["weighted_value"]=="5000.00"
