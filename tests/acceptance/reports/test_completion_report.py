"""Acceptance tests for REQ-021 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-021")
@pending
def test_req021_c1_requests_completion_report_range_interval() -> None:
    """REQ-021 criterion 1: WHEN a user requests a completion report for a range and interval THE SYSTEM SHALL return one bucket per interval per group, including empty buckets."""
    raise NotImplementedError


@pytest.mark.req("REQ-021")
@pending
def test_req021_c2_member_requests_report() -> None:
    """REQ-021 criterion 2: WHEN a `member` requests a report THE SYSTEM SHALL include only their own and watched members' data."""
    raise NotImplementedError
