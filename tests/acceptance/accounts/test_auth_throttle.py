"""Acceptance tests for REQ-009 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-009")
@pending
def test_req009_c1_identifier_address_exceeds_10_failed_sign() -> None:
    """REQ-009 criterion 1: WHEN an identifier or address exceeds 10 failed sign-ins in 15 minutes THE SYSTEM SHALL respond 429 with `Retry-After`."""
    raise NotImplementedError


@pytest.mark.req("REQ-009")
@pending
def test_req009_c2_more_5_codes_requested_one_hour() -> None:
    """REQ-009 criterion 2: WHEN more than 5 codes are requested for one user in an hour THE SYSTEM SHALL respond 429."""
    raise NotImplementedError
