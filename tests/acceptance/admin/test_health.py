"""Acceptance tests for REQ-029 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-029")
@pending
def test_req029_c1_administrator_lists_notifications_status_failed() -> None:
    """REQ-029 criterion 1: WHEN an administrator lists notifications with `status=failed` THE SYSTEM SHALL return failed deliveries with the provider error."""
    raise NotImplementedError


@pytest.mark.req("REQ-029")
@pending
def test_req029_c2_get_v1_health_called() -> None:
    """REQ-029 criterion 2: WHEN `GET /v1/health` is called THE SYSTEM SHALL respond 200 with database and worker status and no personal data."""
    raise NotImplementedError
