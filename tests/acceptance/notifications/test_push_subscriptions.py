"""Acceptance tests for REQ-020 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-020")
@pending
def test_req020_c1_client_registers_push_subscription() -> None:
    """REQ-020 criterion 1: WHEN a client registers a push subscription THE SYSTEM SHALL store it for the signed-in user and use it for push reminders."""
    raise NotImplementedError


@pytest.mark.req("REQ-020")
@pending
def test_req020_c2_push_service_reports_subscription_gone_404() -> None:
    """REQ-020 criterion 2: WHEN the push service reports a subscription gone (404 or 410) THE SYSTEM SHALL delete it."""
    raise NotImplementedError
