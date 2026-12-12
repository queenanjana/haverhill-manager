"""Acceptance tests for REQ-013 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-013")
@pending
def test_req013_c1_item_saved_without_recurrence() -> None:
    """REQ-013 criterion 1: WHEN an item is saved without a recurrence THE SYSTEM SHALL create exactly one occurrence."""
    raise NotImplementedError


@pytest.mark.req("REQ-013")
@pending
def test_req013_c2_item_recurrence_frequency_minutely_hourly_daily() -> None:
    """REQ-013 criterion 2: WHEN an item has a recurrence with frequency minutely, hourly, daily, weekly or monthly THE SYSTEM SHALL create occurrences for the next 60 days and extend the window daily."""
    raise NotImplementedError


@pytest.mark.req("REQ-013")
@pending
def test_req013_c3_minutely_recurrence_interval_under_5_minutes() -> None:
    """REQ-013 criterion 3: WHEN a minutely recurrence has an interval under 5 minutes THE SYSTEM SHALL respond 422."""
    raise NotImplementedError


@pytest.mark.req("REQ-013")
@pending
def test_req013_c4_recurring_item_s_rule_start_changes() -> None:
    """REQ-013 criterion 4: WHEN a recurring item's rule or start changes THE SYSTEM SHALL regenerate future pending occurrences and leave completed, skipped, acknowledged and past ones unchanged."""
    raise NotImplementedError


@pytest.mark.req("REQ-013")
@pending
def test_req013_c5_household_time_zone_observes_daylight_saving() -> None:
    """REQ-013 criterion 5: WHEN the household time zone observes daylight saving THE SYSTEM SHALL keep occurrences at the same local time."""
    raise NotImplementedError
