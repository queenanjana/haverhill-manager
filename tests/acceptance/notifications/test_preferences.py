"""Acceptance tests for REQ-019 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-019")
@pending
def test_req019_c1_reminder_falls_within_recipient_s_quiet() -> None:
    """REQ-019 criterion 1: WHEN a reminder falls within the recipient's quiet hours and the item is not marked urgent THE SYSTEM SHALL send it when quiet hours end."""
    raise NotImplementedError


@pytest.mark.req("REQ-019")
@pending
def test_req019_c2_turns_channel_off() -> None:
    """REQ-019 criterion 2: WHEN a user turns a channel off THE SYSTEM SHALL stop using it for that user."""
    raise NotImplementedError
