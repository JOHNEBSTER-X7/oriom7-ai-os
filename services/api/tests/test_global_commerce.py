from pydantic import ValidationError
import pytest
from global_commerce import ProspectCreate, OutreachDraftCreate, OutreachDecision

def test_prospect_requires_evidence_source_and_basis():
    payload = ProspectCreate(legal_name="Example Server Manufacturer",country_code="GB",organisation_role="manufacturer",source_url="https://example.com/about",source_basis="Official company website checked for this research purpose.")
    assert payload.country_code == "GB"
    assert payload.sectors == []

def test_prospect_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        ProspectCreate(legal_name="Example Ltd",country_code="GB",organisation_role="supplier",source_url="https://example.com",source_basis="Official company source.",send_email=True)

def test_prospect_rejects_invalid_country_code():
    with pytest.raises(ValidationError):
        ProspectCreate(legal_name="Example Ltd",country_code="gb",organisation_role="supplier",source_url="https://example.com",source_basis="Official company source.")

def test_outreach_decision_requires_rationale():
    with pytest.raises(ValidationError):
        OutreachDecision(decision="approve_for_manual_dispatch",rationale="ok")

def test_outreach_draft_has_no_dispatch_action():
    draft = OutreachDraftCreate(prospect_id="00000000-0000-0000-0000-000000000001",channel="email",purpose="Introduce DRAGO X and request a product catalogue.",subject="Supplier enquiry",body="Please share your server product catalogue and indicative lead times.")
    assert draft.channel == "email"
    assert not hasattr(draft,"send")
