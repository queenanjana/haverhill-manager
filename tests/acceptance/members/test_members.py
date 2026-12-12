"""Acceptance tests for REQ-011 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-011")
@pending
def test_req011_c1_guardian_creates_member_display_name_colour() -> None:
    """REQ-011 criterion 1: WHEN a guardian creates a member with a display name and colour THE SYSTEM SHALL return it with a UUID."""
    raise NotImplementedError


@pytest.mark.req("REQ-011")
@pending
def test_req011_c2_member_history_deleted() -> None:
    """REQ-011 criterion 2: WHEN a member with history is deleted THE SYSTEM SHALL archive it instead, keeping its history in reports."""
    raise NotImplementedError


@pytest.mark.req("REQ-011")
@pending
def test_req011_c3_member_no_linked_account() -> None:
    """REQ-011 criterion 3: WHEN a member has no linked account THE SYSTEM SHALL send that member's reminders to its watchers."""
    raise NotImplementedError
