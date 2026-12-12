"""Acceptance tests for REQ-033 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-033")
@pending
def test_req033_c1_enables_ntfy() -> None:
    """REQ-033 criterion 1: WHEN a user enables ntfy THE SYSTEM SHALL give them a private topic and a subscribe link or QR code."""
    raise NotImplementedError


@pytest.mark.req("REQ-033")
@pending
def test_req033_c2_reminder_due_ntfy_enabled() -> None:
    """REQ-033 criterion 2: WHEN a reminder is due for a user with ntfy enabled THE SYSTEM SHALL publish it to their topic with the title, time and a link that opens the occurrence."""
    raise NotImplementedError
