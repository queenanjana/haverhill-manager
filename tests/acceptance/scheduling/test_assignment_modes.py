"""Acceptance tests for REQ-014 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-014")
@pending
def test_req014_c1_task_uses_rotate() -> None:
    """REQ-014 criterion 1: WHEN a task uses `rotate` THE SYSTEM SHALL assign successive occurrences to the next assignee in order."""
    raise NotImplementedError


@pytest.mark.req("REQ-014")
@pending
def test_req014_c2_task_uses_one_assignee_completes() -> None:
    """REQ-014 criterion 2: WHEN a task uses `any` and one assignee completes it THE SYSTEM SHALL mark it done for all."""
    raise NotImplementedError
