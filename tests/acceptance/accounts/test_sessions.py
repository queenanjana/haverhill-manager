"""Acceptance tests for REQ-005 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-005")
@pending
def test_req005_c1_session_idle_14_days_30_days() -> None:
    """REQ-005 criterion 1: WHEN a session is idle for 14 days or is 30 days old THE SYSTEM SHALL end it, so every user signs in fully at least every 30 days."""
    raise NotImplementedError


@pytest.mark.req("REQ-005")
@pending
def test_req005_c2_signs_out() -> None:
    """REQ-005 criterion 2: WHEN a user signs out THE SYSTEM SHALL end the session and respond 204."""
    raise NotImplementedError


@pytest.mark.req("REQ-005")
@pending
def test_req005_c3_request_without_valid_session_reaches_protected() -> None:
    """REQ-005 criterion 3: WHEN a request without a valid session reaches a protected endpoint THE SYSTEM SHALL respond 401."""
    raise NotImplementedError
