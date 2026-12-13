"""Acceptance tests for REQ-027 (SPEC-001): one test per acceptance criterion."""

# Change history
# 2026-12-13T12:15:00.000Z SPEC-002 (REQ-027): test bug, the app behaves as documented: c1 kept the oldest event per action of a newest-first list, so it compared the older of two invitations; now keeps the newest.
#   Approved by: 223433117+queenanjana@users.noreply.github.com (chat, 2026-12-13T12:09:38.000Z).

import uuid
from datetime import datetime
from typing import Any

import httpx
import pytest

from tests.acceptance.conftest import Account, audit, create_account, invite, new_client, sign_in, start_sign_in

pytestmark = pytest.mark.usefixtures("restore_settings")


@pytest.mark.req("REQ-027")
@pytest.mark.spec("SPEC-001")
def test_req027_c1_sign_failed_sign_invitation_role_change(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-027 criterion 1: WHEN a sign-in, failed sign-in, invitation, role change, password change or settings change happens THE SYSTEM SHALL record actor, action, target, address and time."""
    parent = create_account(base_url, admin_account, "guardian", "dad")
    with new_client(base_url) as c:
        wrong = Account(email=parent.email, password="not the password", user_id=parent.user_id)
        assert start_sign_in(c, wrong).status_code == 401
        assert sign_in(c, parent).status_code == 200
        new_password = "a new acceptance passphrase " + uuid.uuid4().hex[:8]
        changed = c.put("/v1/me/password", json={"current_password": parent.password, "new_password": new_password})
        assert changed.status_code == 204, changed.text
    _, _, invitation = invite(admin_client, "member", "kid")
    assert admin_client.patch(f"/v1/admin/users/{parent.user_id}", json={"role": "member"}).status_code == 200
    assert admin_client.patch("/v1/admin/settings", json={"backup_time": "03:17"}).status_code == 200

    mine: dict[str, dict[str, Any]] = {}
    theirs: dict[str, dict[str, Any]] = {}
    for events, actor in ((mine, admin_account.user_id), (theirs, parent.user_id)):
        for event in audit(admin_client, actor_user_id=actor):  # newest first: keep each action's latest
            events.setdefault(event["action"], event)
    expected = [
        (theirs, "auth.sign_in", parent.user_id),
        (theirs, "auth.sign_in_failed", parent.user_id),
        (theirs, "user.password_changed", parent.user_id),
        (mine, "invitation.created", invitation["id"]),
        (mine, "user.role_changed", parent.user_id),
        (mine, "settings.changed", None),
    ]
    for events, action, target in expected:
        event = events[action]
        assert event["target_id"] == target, action
        assert event["ip"], action
        assert datetime.fromisoformat(event["created_at"].replace("Z", "+00:00")).tzinfo is not None
        assert event["created_at"].endswith("Z") and len(event["created_at"]) == 24
    assert mine["user.role_changed"]["metadata"] == {"old": "guardian", "new": "member"}
    assert "password" not in str(theirs).lower().replace("password_changed", "")


@pytest.mark.req("REQ-027")
@pytest.mark.spec("SPEC-001")
def test_req027_c2_administrator_lists_audit_events(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-027 criterion 2: WHEN an administrator lists audit events THE SYSTEM SHALL return them newest first, filterable by action and actor."""
    for _ in range(2):
        with new_client(base_url) as c:
            assert sign_in(c, admin_account).status_code == 200
    rows = audit(admin_client)
    stamps = [r["created_at"] for r in rows]
    assert stamps == sorted(stamps, reverse=True)
    signins = audit(admin_client, action="auth.sign_in", actor_user_id=admin_account.user_id)
    assert len(signins) == 4  # accepting the setup link, the fixture's sign-in and the two above
    assert {(r["action"], r["actor_user_id"]) for r in signins} == {("auth.sign_in", admin_account.user_id)}
    with new_client(base_url) as c:
        assert sign_in(c, create_account(base_url, admin_account, "member", "kid")).status_code == 200
        assert c.get("/v1/admin/audit-events").status_code == 403
