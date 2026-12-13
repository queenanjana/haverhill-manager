"""Acceptance tests for REQ-011 (SPEC-001): one test per acceptance criterion."""

# Change history
# 2026-12-13T12:15:00.000Z SPEC-002 (REQ-011): test bug, the app behaves as documented: created the member with no colour, which REQ-011 c1 requires (422); now sends one.
#   Approved by: 223433117+queenanjana@users.noreply.github.com (chat, 2026-12-13T12:09:38.000Z).

import uuid
from datetime import UTC, datetime

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    create_account,
    create_item,
    create_member,
    emails_after,
    in_hours,
    sign_in,
    wait_for,
)


@pytest.mark.req("REQ-011")
@pytest.mark.spec("SPEC-001")
def test_req011_c1_guardian_creates_member_display_name_colour(
    base_url: str, client: httpx.Client, admin_account: Account
) -> None:
    """REQ-011 criterion 1: WHEN a guardian creates a member with a display name and colour THE SYSTEM SHALL return it with a UUID."""
    guardian = create_account(base_url, admin_account, "guardian", "mom")
    assert sign_in(client, guardian).status_code == 200
    response = client.post("/v1/members", json={"display_name": "Maya", "colour": "#7C3AED"})
    assert response.status_code == 201
    body = response.json()
    assert uuid.UUID(body["id"]) and body["display_name"] == "Maya" and body["colour"] == "#7C3AED"
    assert client.get(f"/v1/members/{body['id']}").status_code == 200


@pytest.mark.req("REQ-011")
@pytest.mark.spec("SPEC-001")
def test_req011_c2_member_history_deleted(admin_client: httpx.Client) -> None:
    """REQ-011 criterion 2: WHEN a member with history is deleted THE SYSTEM SHALL archive it instead, keeping its history in reports."""
    member = create_member(admin_client, "Sam")
    item = create_item(
        admin_client, type="task", title="Feed the cat", start_at=in_hours(-3), grace_minutes=0,
        assignee_member_ids=[member["id"]],
    )  # fmt: skip
    assert admin_client.delete(f"/v1/members/{member['id']}").status_code == 204
    archived = admin_client.get(f"/v1/members/{member['id']}")
    assert archived.status_code == 200 and archived.json()["archived_at"] is not None
    listed = [m["id"] for m in admin_client.get("/v1/members").json()["data"]]
    assert member["id"] not in listed
    history = admin_client.get(
        "/v1/occurrences", params={"from": in_hours(-24), "to": in_hours(1), "item_id": item["id"], "type": "task"}
    ).json()["data"]
    assert len(history) == 1 and history[0]["member"]["id"] == member["id"]


@pytest.mark.req("REQ-011")
@pytest.mark.spec("SPEC-001")
def test_req011_c3_member_no_linked_account(admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-011 criterion 3: WHEN a member has no linked account THE SYSTEM SHALL send that member's reminders to its watchers."""
    since = datetime.now(UTC)
    member = admin_client.post(
        "/v1/members", json={"display_name": "Baby Sam", "colour": "#7C3AED", "watcher_user_ids": [admin_account.user_id]}
    ).json()  # fmt: skip
    title = f"Bottle {member['id'][-6:]}"
    create_item(
        admin_client, type="reminder", title=title, start_at=in_hours(40 / 3600), assignee_member_ids=[member["id"]]
    )
    wait_for(lambda: [m for m in emails_after(admin_account.email, since) if m["Subject"] == title])
