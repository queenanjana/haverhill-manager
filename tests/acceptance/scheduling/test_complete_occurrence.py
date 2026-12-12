"""Acceptance tests for REQ-016 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-016")
@pending
def test_req016_c1_allowed_completes_task_occurrence() -> None:
    """REQ-016 criterion 1: WHEN an allowed user completes a task occurrence THE SYSTEM SHALL record who completed it and when, and stop its reminders."""
    raise NotImplementedError


@pytest.mark.req("REQ-016")
@pending
def test_req016_c2_skips_task_occurrence_reason() -> None:
    """REQ-016 criterion 2: WHEN a user skips a task occurrence with a reason THE SYSTEM SHALL mark it `skipped`."""
    raise NotImplementedError


@pytest.mark.req("REQ-016")
@pending
def test_req016_c3_completion_undone_within_24_hours() -> None:
    """REQ-016 criterion 3: WHEN a completion is undone within 24 hours THE SYSTEM SHALL return the occurrence to `pending` or `missed`."""
    raise NotImplementedError


@pytest.mark.req("REQ-016")
@pending
def test_req016_c4_single_occurrence_rescheduled() -> None:
    """REQ-016 criterion 4: WHEN a single occurrence is rescheduled THE SYSTEM SHALL move it, and for a task its linked event and reminders, without changing the series."""
    raise NotImplementedError


@pytest.mark.req("REQ-016")
@pending
def test_req016_c5_someone_tries_complete_event_reminder_occurrence() -> None:
    """REQ-016 criterion 5: WHEN someone tries to complete an event or reminder occurrence THE SYSTEM SHALL respond 422."""
    raise NotImplementedError
