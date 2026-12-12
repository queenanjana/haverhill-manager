"""Acceptance tests for REQ-012 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-012")
@pending
def test_req012_c1_creates_item() -> None:
    """REQ-012 criterion 1: WHEN a user creates an item THE SYSTEM SHALL require `type` to be `task`, `event` or `reminder`, plus a title, a start and at least one assigned member, and SHALL respond 201 with a `Location` header."""
    raise NotImplementedError


@pytest.mark.req("REQ-012")
@pending
def test_req012_c2_member_creates_item_kind_assigned_only() -> None:
    """REQ-012 criterion 2: WHEN a `member` creates an item of any kind assigned only to their own profile THE SYSTEM SHALL accept it with every option (recurrence, reminders, notes, duration), and SHALL respond 403 for an item assigned to anyone else."""
    raise NotImplementedError


@pytest.mark.req("REQ-012")
@pending
def test_req012_c3_member_edits_deletes_item() -> None:
    """REQ-012 criterion 3: WHEN a `member` edits or deletes an item THE SYSTEM SHALL allow it only for items they created; guardians and admins may edit or delete any item, including those kids created, and may add more items for any member."""
    raise NotImplementedError


@pytest.mark.req("REQ-012")
@pending
def test_req012_c4_item_updated_stale_if_match_etag() -> None:
    """REQ-012 criterion 4: WHEN an item is updated with a stale `If-Match` ETag THE SYSTEM SHALL respond 412."""
    raise NotImplementedError


@pytest.mark.req("REQ-012")
@pending
def test_req012_c5_item_deleted() -> None:
    """REQ-012 criterion 5: WHEN an item is deleted THE SYSTEM SHALL archive it and its linked items, remove their future occurrences and keep past ones."""
    raise NotImplementedError
