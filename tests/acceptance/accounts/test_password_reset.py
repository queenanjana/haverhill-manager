"""Acceptance tests for REQ-006 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-006")
@pending
def test_req006_c1_reset_requested_identifier() -> None:
    """REQ-006 criterion 1: WHEN a reset is requested for any identifier THE SYSTEM SHALL respond 202 and, only if the account exists and is active, send a code."""
    raise NotImplementedError


@pytest.mark.req("REQ-006")
@pending
def test_req006_c2_correct_code_valid_new_password_submitted() -> None:
    """REQ-006 criterion 2: WHEN the correct code and a valid new password are submitted THE SYSTEM SHALL change the password and end all of the user's sessions and trusted devices."""
    raise NotImplementedError
