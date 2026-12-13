"""Acceptance tests for REQ-033 (SPEC-001): one test per acceptance criterion."""

# Change history
# 2026-12-13T12:15:00.000Z SPEC-002 (REQ-033): test bug, the app behaves as documented: c2 read the occurrence title at the top level; it is item.title.
#   Approved by: 223433117+queenanjana@users.noreply.github.com (chat, 2026-12-13T12:09:38.000Z).

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    create_item,
    create_member,
    in_hours,
    member_account,
    new_client,
    ntfy_messages,
    save_channels,
    setting,
    sign_in,
    wait_for,
)


@pytest.mark.req("REQ-033")
@pytest.mark.spec("SPEC-001")
def test_req033_c1_enables_ntfy(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-033 criterion 1: WHEN a user enables ntfy THE SYSTEM SHALL give them a private topic and a subscribe link or QR code."""
    first = admin_client.post("/v1/me/ntfy-subscriptions", json={"platform": "ntfy_app"})
    second = admin_client.post("/v1/me/ntfy-subscriptions", json={"platform": "ntfy_app"})
    assert first.status_code == 201 and second.status_code in (200, 201), first.text
    topic = first.json()["topic"]
    assert len(topic) >= 32  # unguessable: the topic name is what keeps it private
    assert first.json()["subscribe_url"] == f"{setting('NTFY_URL')}/{topic}"
    listed = admin_client.get("/v1/me/ntfy-subscriptions").json()["data"]
    assert topic in [s["topic"] for s in listed]
    with httpx.Client(verify=False, timeout=15.0) as anyone:  # noqa: S501  # staging's internal CA
        published = anyone.post(f"{setting('NTFY_URL')}/{topic}", content=b"spoofed")
    assert published.status_code in (401, 403)  # only the app may publish


@pytest.mark.req("REQ-033")
@pytest.mark.spec("SPEC-001")
def test_req033_c2_reminder_due_user_ntfy_enabled(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-033 criterion 2: WHEN a reminder is due for a user with ntfy enabled THE SYSTEM SHALL publish it to their topic with the title, time and a link that opens the occurrence."""
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        url = c.post("/v1/me/ntfy-subscriptions", json={"platform": "ntfy_app"}).json()["subscribe_url"]
        save_channels(c, ["ntfy"])
    title = f"Feed the cat {member['id'][-6:]}"
    create_item(
        admin_client, type="reminder", title=title, start_at=in_hours(40 / 3600), assignee_member_ids=[member["id"]]
    )
    message = wait_for(lambda: [m for m in ntfy_messages(url) if m.get("title") == title])[0]
    assert message["click"].startswith(base_url + "/occurrences/")
    assert any(ch.isdigit() for ch in message["message"])  # the time, in the user's zone
    page = admin_client.get("/v1/occurrences/" + message["click"].rsplit("/", 1)[1])
    assert page.status_code == 200 and page.json()["item"]["title"] == title
