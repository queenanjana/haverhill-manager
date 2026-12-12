"""Acceptance tests for REQ-041 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-041")
@pending
def test_req041_c1_event_created_reminders() -> None:
    """REQ-041 criterion 1: WHEN an event is created with reminders THE SYSTEM SHALL create one linked reminder per entry, each at its offset before the event (e.g. 1 day, 1 hour)."""
    raise NotImplementedError


@pytest.mark.req("REQ-041")
@pending
def test_req041_c2_event_occurrence_cancelled() -> None:
    """REQ-041 criterion 2: WHEN an event occurrence is cancelled THE SYSTEM SHALL cancel its reminders for that occurrence."""
    raise NotImplementedError


@pytest.mark.req("REQ-041")
@pending
def test_req041_c3_events_reported() -> None:
    """REQ-041 criterion 3: WHEN events are reported THE SYSTEM SHALL exclude them from completion reports and rewards."""
    raise NotImplementedError
