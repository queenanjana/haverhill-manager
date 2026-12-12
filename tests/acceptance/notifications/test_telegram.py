"""Acceptance tests for REQ-034 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-034")
@pending
def test_req034_c1_starts_linking() -> None:
    """REQ-034 criterion 1: WHEN a user starts linking THE SYSTEM SHALL give a one-time link to the bot that expires after 15 minutes, and SHALL link the chat when the user presses Start."""
    raise NotImplementedError


@pytest.mark.req("REQ-034")
@pending
def test_req034_c2_reminder_due_linked_telegram_enabled() -> None:
    """REQ-034 criterion 2: WHEN a reminder is due for a linked user with Telegram enabled THE SYSTEM SHALL send it to their chat with Done and Snooze 10 min buttons."""
    raise NotImplementedError


@pytest.mark.req("REQ-034")
@pending
def test_req034_c3_presses_done() -> None:
    """REQ-034 criterion 3: WHEN the user presses Done THE SYSTEM SHALL complete the occurrence as that user, applying the same permission checks as the app."""
    raise NotImplementedError
