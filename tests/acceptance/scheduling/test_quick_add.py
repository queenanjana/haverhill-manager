"""Acceptance tests for REQ-036 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-036")
@pending
def test_req036_c1_member_opens_quick_add() -> None:
    """REQ-036 criterion 1: WHEN a member opens quick add THE SYSTEM SHALL ask only for kind, title, time, repeat preset and optional end date, with sensible defaults (reminder, today, next whole hour, once)."""
    raise NotImplementedError


@pytest.mark.req("REQ-036")
@pending
def test_req036_c2_member_saves_quick_task() -> None:
    """REQ-036 criterion 2: WHEN a member saves a quick task THE SYSTEM SHALL create it for their own profile with its linked event and reminder, counting toward rewards."""
    raise NotImplementedError


@pytest.mark.req("REQ-036")
@pending
def test_req036_c3_member_opens_one_own_items() -> None:
    """REQ-036 criterion 3: WHEN a member opens one of their own items THE SYSTEM SHALL let them change any of its settings in the full editor."""
    raise NotImplementedError


@pytest.mark.req("REQ-036")
@pending
def test_req036_c4_guardian_changes_deletes_item_kid_created() -> None:
    """REQ-036 criterion 4: WHEN a guardian changes or deletes an item a kid created THE SYSTEM SHALL notify the kid of the change."""
    raise NotImplementedError
