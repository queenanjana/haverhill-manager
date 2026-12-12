"""Acceptance tests for REQ-026 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-026")
@pending
def test_req026_c1_administrator_changes_household_time_zone() -> None:
    """REQ-026 criterion 1: WHEN an administrator changes the household time zone THE SYSTEM SHALL regenerate future pending occurrences."""
    raise NotImplementedError


@pytest.mark.req("REQ-026")
@pending
def test_req026_c2_administrator_sends_test_message() -> None:
    """REQ-026 criterion 2: WHEN an administrator sends a test message THE SYSTEM SHALL report delivery success or the provider's error."""
    raise NotImplementedError
