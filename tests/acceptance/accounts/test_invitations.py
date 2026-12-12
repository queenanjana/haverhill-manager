"""Acceptance tests for REQ-002 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-002")
@pending
def test_req002_c1_administrator_creates_invitation_email_address() -> None:
    """REQ-002 criterion 1: WHEN an administrator creates an invitation with an email address THE SYSTEM SHALL send an email containing a single-use link that expires after 72 hours."""
    raise NotImplementedError


@pytest.mark.req("REQ-002")
@pending
def test_req002_c2_administrator_creates_invitation_mobile_number() -> None:
    """REQ-002 criterion 2: WHEN an administrator creates an invitation with a mobile number THE SYSTEM SHALL send an SMS containing a single-use link that expires after 72 hours."""
    raise NotImplementedError


@pytest.mark.req("REQ-002")
@pending
def test_req002_c3_administrator_revokes_re_sends_invitation() -> None:
    """REQ-002 criterion 3: WHEN an administrator revokes or re-sends an invitation THE SYSTEM SHALL invalidate the previous link."""
    raise NotImplementedError


@pytest.mark.req("REQ-002")
@pending
def test_req002_c4_non_administrator_creates_invitation() -> None:
    """REQ-002 criterion 4: WHEN a non-administrator creates an invitation THE SYSTEM SHALL respond 403."""
    raise NotImplementedError
