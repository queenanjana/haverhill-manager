"""Acceptance tests for REQ-015 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-015")
@pending
def test_req015_c1_requests_occurrences_range() -> None:
    """REQ-015 criterion 1: WHEN a user requests occurrences for a range THE SYSTEM SHALL return those they may see, ordered by time, paginated by cursor."""
    raise NotImplementedError


@pytest.mark.req("REQ-015")
@pending
def test_req015_c2_task_occurrence_still_pending_after_due() -> None:
    """REQ-015 criterion 2: WHEN a task occurrence is still pending after its due time plus the task's grace period THE SYSTEM SHALL mark it `missed`."""
    raise NotImplementedError
