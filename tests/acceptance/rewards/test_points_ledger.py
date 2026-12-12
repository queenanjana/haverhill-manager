"""Acceptance tests for REQ-039 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-039")
@pending
def test_req039_c1_requests_balances() -> None:
    """REQ-039 criterion 1: WHEN a user requests balances THE SYSTEM SHALL return each visible member's current balance and this week's earned and lost points."""
    raise NotImplementedError


@pytest.mark.req("REQ-039")
@pending
def test_req039_c2_guardian_adds_adjustment_redemption_note() -> None:
    """REQ-039 criterion 2: WHEN a guardian adds an adjustment or redemption with a note THE SYSTEM SHALL record it in the ledger and update the balance."""
    raise NotImplementedError


@pytest.mark.req("REQ-039")
@pending
def test_req039_c3_member_tries_add_ledger_entry() -> None:
    """REQ-039 criterion 3: WHEN a member tries to add a ledger entry THE SYSTEM SHALL respond 403."""
    raise NotImplementedError


@pytest.mark.req("REQ-039")
@pending
def test_req039_c4_member_earns_loses_points() -> None:
    """REQ-039 criterion 4: WHEN a member earns or loses points THE SYSTEM SHALL notify them with the reason."""
    raise NotImplementedError
