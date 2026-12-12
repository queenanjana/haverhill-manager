"""Acceptance tests for REQ-010 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-010")
@pending
def test_req010_c1_changes_email_mobile_number() -> None:
    """REQ-010 criterion 1: WHEN a user changes their email or mobile number THE SYSTEM SHALL keep the old value until the new one is verified with a code."""
    raise NotImplementedError


@pytest.mark.req("REQ-010")
@pending
def test_req010_c2_changes_password() -> None:
    """REQ-010 criterion 2: WHEN a user changes their password THE SYSTEM SHALL require the current password and end their other sessions."""
    raise NotImplementedError


@pytest.mark.req("REQ-010")
@pending
def test_req010_c3_sets_preferred_time_zone_iana_name() -> None:
    """REQ-010 criterion 3: WHEN a user sets a preferred time zone (an IANA name such as `America/Edmonton`) THE SYSTEM SHALL show all times to that user in that zone, while storing and exchanging them in UTC."""
    raise NotImplementedError


@pytest.mark.req("REQ-010")
@pending
def test_req010_c4_not_chosen_time_zone() -> None:
    """REQ-010 criterion 4: WHEN a user has not chosen a time zone THE SYSTEM SHALL use the household time zone (default `America/Edmonton`, UTC-06:00 year-round since 2026-11-01)."""
    raise NotImplementedError
