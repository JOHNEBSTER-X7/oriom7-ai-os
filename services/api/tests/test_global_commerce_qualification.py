from global_commerce_qualification import EvidenceCreate, score_evidence
from pydantic import ValidationError
import pytest

def ev(kind, grade="first_party", polarity="supports"):
    return {"evidence_type":kind,"source_grade":grade,"polarity":polarity}

def test_manufacturer_needs_multiple_role_signals():
    result=score_evidence([ev("manufacturer_capability"),ev("factory_or_facility")],"manufacturer")
    assert result["role_status"]=="evidence_supported" and result["role_score"]>0

def test_authorisation_requires_first_party_or_registry_source():
    secondary=score_evidence([ev("authorisation","reputable_third_party")],"authorised_distributor")
    direct=score_evidence([ev("authorisation","first_party")],"authorised_distributor")
    assert secondary["authorisation_evidence_status"]=="unverified"
    assert direct["authorisation_evidence_status"]=="evidence_supported"

def test_buyer_signals_are_scored_separately():
    result=score_evidence([ev("data_centre_capacity"),ev("gpu_or_ai_deployment")],"buyer")
    assert result["buyer_likelihood"]=="strong_signals"

def test_contradictions_surface_conflict():
    result=score_evidence([ev("manufacturer_capability"),ev("factory_or_facility","first_party","contradicts")],"manufacturer")
    assert result["role_status"]=="conflicted"

def test_evidence_schema_rejects_unknown_fields_and_short_findings():
    with pytest.raises(ValidationError):
        EvidenceCreate(evidence_type="authorisation",source_grade="first_party",polarity="supports",source_url="https://example.com",observed_at="2026-12-06T00:00:00Z",finding="ok",dispatch=True)

def test_evidence_requires_source_and_finding():
    payload=EvidenceCreate(evidence_type="company_registry",source_grade="regulator_or_registry",polarity="supports",source_url="https://example.com/register",observed_at="2026-12-06T00:00:00Z",finding="Company registration record lists the legal entity.")
    assert payload.evidence_type=="company_registry"
