from datetime import date
import pytest
from pydantic import ValidationError

from growth_engine import ArrMovementCreate, OpportunityCreate, SegmentCreate

def test_segment_score_is_bounded():
    assert SegmentCreate(name="Enterprise AI", icp_score=88).icp_score == 88
    with pytest.raises(ValidationError):
        SegmentCreate(name="Enterprise AI", icp_score=101)

def test_opportunity_rejects_invalid_stage():
    with pytest.raises(ValidationError):
        OpportunityCreate(account_name="Acme", title="AI workflow", stage="won")

def test_arr_movement_requires_positive_amount_and_source_reference():
    item = ArrMovementCreate(
        account_name="Acme", event_type="new", currency="USD",
        amount_minor=1200000, effective_date=date(2026, 12, 1),
        source_reference="contract-001"
    )
    assert item.amount_minor == 1200000
    with pytest.raises(ValidationError):
        ArrMovementCreate(
            account_name="Acme", event_type="new", currency="USD",
            amount_minor=0, effective_date=date(2026, 12, 1),
            source_reference="contract-001"
        )

def test_arr_movement_rejects_one_off_fee_event_type():
    with pytest.raises(ValidationError):
        ArrMovementCreate(
            account_name="Acme", event_type="setup_fee", currency="USD",
            amount_minor=10000, effective_date=date(2026, 12, 1),
            source_reference="setup-001"
        )
