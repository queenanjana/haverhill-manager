"""Acceptance tests for REQ-003 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-003")
@pending
def test_req003_c1_invitee_opens_valid_invitation_link() -> None:
    """REQ-003 criterion 1: WHEN an invitee opens a valid invitation link THE SYSTEM SHALL show the household name, role and masked destination."""
    raise NotImplementedError


@pytest.mark.req("REQ-003")
@pending
def test_req003_c2_invitee_submits_password_least_12_characters() -> None:
    """REQ-003 criterion 2: WHEN an invitee submits a password of at least 12 characters that is not on the breached-password list THE SYSTEM SHALL send a verification code to the invited destination."""
    raise NotImplementedError


@pytest.mark.req("REQ-003")
@pending
def test_req003_c3_invitee_enters_correct_code() -> None:
    """REQ-003 criterion 3: WHEN the invitee enters the correct code THE SYSTEM SHALL activate the account, mark the invitation accepted and sign the invitee in."""
    raise NotImplementedError


@pytest.mark.req("REQ-003")
@pending
def test_req003_c4_expired_revoked_used_invitation_link_opened() -> None:
    """REQ-003 criterion 4: WHEN an expired, revoked or used invitation link is opened THE SYSTEM SHALL respond 410 with a problem detail."""
    raise NotImplementedError
