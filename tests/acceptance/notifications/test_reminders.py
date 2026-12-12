"""Acceptance tests for REQ-018 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-018")
@pending
def test_req018_c1_reminder_s_send_time_arrives_still() -> None:
    """REQ-018 criterion 1: WHEN a reminder's send time arrives and it is still relevant (its task occurrence is pending, its event is not cancelled, or it is standalone and unacknowledged) THE SYSTEM SHALL send it on each channel the recipient has enabled within 60 seconds."""
    raise NotImplementedError


@pytest.mark.req("REQ-018")
@pending
def test_req018_c2_reminder_repeat_every_minutes() -> None:
    """REQ-018 criterion 2: WHEN a reminder has `repeat_every_minutes` THE SYSTEM SHALL repeat it until its task is completed or skipped, it is acknowledged, or `repeat_max` is reached."""
    raise NotImplementedError


@pytest.mark.req("REQ-018")
@pending
def test_req018_c3_delivery_fails() -> None:
    """REQ-018 criterion 3: WHEN a delivery fails THE SYSTEM SHALL retry up to 3 times with backoff and record the failure."""
    raise NotImplementedError
