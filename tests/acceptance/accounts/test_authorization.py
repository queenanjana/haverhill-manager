"""Acceptance tests for REQ-007 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-007")
@pending
def test_req007_c1_requests_object_outside_role_s_access() -> None:
    """REQ-007 criterion 1: WHEN a user requests an object outside their role's access THE SYSTEM SHALL respond 404 for reads and 403 for writes to objects they can see."""
    raise NotImplementedError


@pytest.mark.req("REQ-007")
@pending
def test_req007_c2_member_requests_occurrences() -> None:
    """REQ-007 criterion 2: WHEN a `member` requests occurrences THE SYSTEM SHALL return only those assigned to their own member profile or to members they watch."""
    raise NotImplementedError


@pytest.mark.req("REQ-007")
@pending
def test_req007_c3_non_admin_requests_v1_admin_endpoint() -> None:
    """REQ-007 criterion 3: WHEN a non-admin requests any `/v1/admin/` endpoint THE SYSTEM SHALL respond 403."""
    raise NotImplementedError
