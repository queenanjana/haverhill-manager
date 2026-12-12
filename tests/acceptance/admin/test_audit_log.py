"""Acceptance tests for REQ-027 (SPEC-001).

Pending until SPEC-001 is implemented; one test per acceptance criterion.
"""

import pytest

pending = pytest.mark.skip(reason="SPEC-001 not implemented")


@pytest.mark.req("REQ-027")
@pending
def test_req027_c1_sign_failed_sign_invitation_role_change() -> None:
    """REQ-027 criterion 1: WHEN a sign-in, failed sign-in, invitation, role change, password change or settings change happens THE SYSTEM SHALL record actor, action, target, address and time."""
    raise NotImplementedError


@pytest.mark.req("REQ-027")
@pending
def test_req027_c2_administrator_lists_audit_events() -> None:
    """REQ-027 criterion 2: WHEN an administrator lists audit events THE SYSTEM SHALL return them newest first, filterable by action and actor."""
    raise NotImplementedError
