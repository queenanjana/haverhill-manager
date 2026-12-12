"""Acceptance tests for REQ-038 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-038")
@pending
def test_req038_c1_household_local_day_ends_every_counting() -> None:
    """REQ-038 criterion 1: WHEN a household-local day ends and every counting task occurrence due that day for a member was done that day THE SYSTEM SHALL add the daily reward (default +10) to that member's points."""
    raise NotImplementedError


@pytest.mark.req("REQ-038")
@pending
def test_req038_c2_household_local_week_monday_sunday_ends() -> None:
    """REQ-038 criterion 2: WHEN a household-local week (Monday to Sunday) ends and every counting task occurrence due that week for a member is done THE SYSTEM SHALL add the weekly reward (default +20)."""
    raise NotImplementedError


@pytest.mark.req("REQ-038")
@pending
def test_req038_c3_week_ends() -> None:
    """REQ-038 criterion 3: WHEN a week ends THE SYSTEM SHALL subtract the missed penalty (default 5) for each counting task occurrence of that member still `missed` or `pending`."""
    raise NotImplementedError


@pytest.mark.req("REQ-038")
@pending
def test_req038_c4_member_had_no_counting_task_occurrences() -> None:
    """REQ-038 criterion 4: WHEN a member had no counting task occurrences in a day or week THE SYSTEM SHALL award nothing for that period."""
    raise NotImplementedError


@pytest.mark.req("REQ-038")
@pending
def test_req038_c5_guardian_skips_task_occurrence() -> None:
    """REQ-038 criterion 5: WHEN a guardian skips a task occurrence THE SYSTEM SHALL treat it as excused (not counted), and WHEN a member skips one THE SYSTEM SHALL treat it as not done."""
    raise NotImplementedError


@pytest.mark.req("REQ-038")
@pending
def test_req038_c6_period_been_evaluated() -> None:
    """REQ-038 criterion 6: WHEN a period has been evaluated THE SYSTEM SHALL not evaluate it again, so later completions do not change its points."""
    raise NotImplementedError
