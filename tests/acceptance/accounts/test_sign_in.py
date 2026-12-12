"""Acceptance tests for REQ-004 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-004")
@pending
def test_req004_c1_submits_correct_identifier_password() -> None:
    """REQ-004 criterion 1: WHEN a user submits a correct identifier and password THE SYSTEM SHALL send a 6-digit code valid for 10 minutes to the user's second-factor channel and respond 202 without starting a session."""
    raise NotImplementedError


@pytest.mark.req("REQ-004")
@pending
def test_req004_c2_submits_correct_code_before_expires() -> None:
    """REQ-004 criterion 2: WHEN the user submits the correct code before it expires THE SYSTEM SHALL start a session and respond 200 with the user's profile."""
    raise NotImplementedError


@pytest.mark.req("REQ-004")
@pending
def test_req004_c3_wrong_identifier_password_submitted() -> None:
    """REQ-004 criterion 3: WHEN a wrong identifier or password is submitted THE SYSTEM SHALL respond 401 with the same problem detail whether or not the account exists."""
    raise NotImplementedError


@pytest.mark.req("REQ-004")
@pending
def test_req004_c4_code_wrong_5_times() -> None:
    """REQ-004 criterion 4: WHEN a code is wrong 5 times THE SYSTEM SHALL invalidate that challenge."""
    raise NotImplementedError


@pytest.mark.req("REQ-004")
@pending
def test_req004_c5_turns_trust_device_sign() -> None:
    """REQ-004 criterion 5: WHEN the user turns on "trust this device" at sign-in THE SYSTEM SHALL skip the code on that device for up to 30 days (admin-configurable, never more than 30)."""
    raise NotImplementedError


@pytest.mark.req("REQ-004")
@pending
def test_req004_c6_30_days_passed_since_last_entered() -> None:
    """REQ-004 criterion 6: WHEN 30 days have passed since a user last entered a password and code on a device THE SYSTEM SHALL require a full sign-in there, trusted or not."""
    raise NotImplementedError
