"""Acceptance tests for REQ-040 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-040")
@pending
def test_req040_c1_task_created() -> None:
    """REQ-040 criterion 1: WHEN a task is created THE SYSTEM SHALL create a linked calendar event with the task's start, duration and recurrence, and a linked reminder at the task's start (or the reminders given in the request)."""
    raise NotImplementedError


@pytest.mark.req("REQ-040")
@pending
def test_req040_c2_task_s_schedule_changes() -> None:
    """REQ-040 criterion 2: WHEN a task's schedule changes THE SYSTEM SHALL apply the same change to its linked event and reminders."""
    raise NotImplementedError


@pytest.mark.req("REQ-040")
@pending
def test_req040_c3_task_occurrence_completed_skipped() -> None:
    """REQ-040 criterion 3: WHEN a task occurrence is completed or skipped THE SYSTEM SHALL stop its linked reminders for that occurrence and show the status on the calendar event."""
    raise NotImplementedError


@pytest.mark.req("REQ-040")
@pending
def test_req040_c4_including_member_own_task_creates_task() -> None:
    """REQ-040 criterion 4: WHEN any user, including a member for their own task, creates a task THE SYSTEM SHALL set `counts_for_rewards` to true; only a guardian or admin can turn it off."""
    raise NotImplementedError


@pytest.mark.req("REQ-040")
@pending
def test_req040_c5_edits_linked_event_s_time_directly() -> None:
    """REQ-040 criterion 5: WHEN a user edits a linked event's time directly THE SYSTEM SHALL respond 409 and point to the task, because the task owns the schedule."""
    raise NotImplementedError
