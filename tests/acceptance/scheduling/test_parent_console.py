"""Acceptance tests for REQ-037 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-037")
@pending
def test_req037_c1_guardian_opens_console() -> None:
    """REQ-037 criterion 1: WHEN a guardian opens the console THE SYSTEM SHALL show Members, Schedules, Rewards and Reports, and hide System."""
    raise NotImplementedError


@pytest.mark.req("REQ-037")
@pending
def test_req037_c2_admin_opens_console() -> None:
    """REQ-037 criterion 2: WHEN an admin opens the console THE SYSTEM SHALL also show System."""
    raise NotImplementedError


@pytest.mark.req("REQ-037")
@pending
def test_req037_c3_member_opens_console_address() -> None:
    """REQ-037 criterion 3: WHEN a member opens a console address THE SYSTEM SHALL show their own Today view instead."""
    raise NotImplementedError
