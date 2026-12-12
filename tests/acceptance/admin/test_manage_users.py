"""Acceptance tests for REQ-025 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-025")
@pending
def test_req025_c1_administrator_disables() -> None:
    """REQ-025 criterion 1: WHEN an administrator disables a user THE SYSTEM SHALL end the user's sessions and refuse their sign-in."""
    raise NotImplementedError


@pytest.mark.req("REQ-025")
@pending
def test_req025_c2_administrator_would_remove_last_active_administrator() -> None:
    """REQ-025 criterion 2: WHEN an administrator would remove the last active administrator THE SYSTEM SHALL respond 409."""
    raise NotImplementedError
