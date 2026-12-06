from global_commerce_matching import calculate_match, RequirementCreate, QuoteCreate
from pydantic import ValidationError
import pytest

def req(**kw):
    base={"direction":"find_supplier","sector":"GPU servers","target_roles":["manufacturer"],"preferred_countries":["GB"]}
    base.update(kw); return base

def prospect(**kw):
    base={"sectors":["GPU servers and AI infrastructure"],"organisation_role":"manufacturer","country_code":"GB"}
    base.update(kw); return base

def test_supplier_match_explains_sector_role_and_country():
    result=calculate_match(req(),prospect(),{"role_score":60,"role_status":"evidence_supported"})
    assert result["eligible"] is True and result["fit_score"]==94.0
    assert "sector_match" in result["reasons"]

def test_sector_mismatch_is_not_eligible_even_with_other_signals():
    result=calculate_match(req(),prospect(sectors=["office furniture"]),{"role_score":100})
    assert result["eligible"] is False and "sector_not_matched" in result["reasons"]

def test_buyer_matching_uses_buyer_role():
    result=calculate_match(req(direction="find_buyer",target_roles=["buyer"]),prospect(organisation_role="buyer"))
    assert result["eligible"] is True

def test_missing_country_preferences_do_not_penalise():
    result=calculate_match(req(preferred_countries=[]),prospect())
    assert result["eligible"] is True and "country_preference_match" in result["reasons"]

def test_requirement_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        RequirementCreate(venture="DRAGO X QUANT",name="GPU server sourcing",direction="find_supplier",sector="GPU servers",product_or_service="Rack-scale GPU compute",extra_field=True)

def test_quote_requires_currency_and_positive_price():
    with pytest.raises(ValidationError):
        QuoteCreate(currency="USD",unit_price=-1,lead_time="4 weeks")
