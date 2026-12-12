"""Acceptance tests for REQ-042 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-042")
@pending
def test_req042_c1_standalone_reminder_s_time_arrives() -> None:
    """REQ-042 criterion 1: WHEN a standalone reminder's time arrives THE SYSTEM SHALL notify its member on their channels."""
    raise NotImplementedError


@pytest.mark.req("REQ-042")
@pending
def test_req042_c2_member_acknowledges() -> None:
    """REQ-042 criterion 2: WHEN the member acknowledges it THE SYSTEM SHALL stop repeats for that occurrence and mark it `acknowledged`."""
    raise NotImplementedError


@pytest.mark.req("REQ-042")
@pending
def test_req042_c3_reminder_occurrence_never_acknowledged() -> None:
    """REQ-042 criterion 3: WHEN a reminder occurrence is never acknowledged THE SYSTEM SHALL mark it `expired` after its repeats end, with no reward penalty."""
    raise NotImplementedError
