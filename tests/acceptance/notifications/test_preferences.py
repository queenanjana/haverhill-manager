"""Acceptance tests for REQ-019 (SPEC-001): one test per acceptance criterion."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    create_item,
    create_member,
    emails_after,
    in_hours,
    member_account,
    new_client,
    save_channels,
    sign_in,
    wait_for,
)

HOUSEHOLD = ZoneInfo("America/Edmonton")
SOON = 40 / 3600


def titled(address: str, since: datetime, title: str) -> list[dict[str, object]]:
    return [m for m in emails_after(address, since) if m["Subject"] == title]


@pytest.mark.req("REQ-019")
@pytest.mark.spec("SPEC-001")
def test_req019_c1_reminder_falls_within_recipient_s_quiet(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-019 criterion 1: WHEN a reminder falls within the recipient's quiet hours and the item is not marked urgent THE SYSTEM SHALL send it when quiet hours end."""
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    local_now = datetime.now(HOUSEHOLD)
    quiet_end = (local_now + timedelta(minutes=3)).replace(second=0, microsecond=0)
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        save_channels(
            c,
            ["email"],
            quiet_start=(local_now - timedelta(hours=1)).strftime("%H:%M"),
            quiet_end=quiet_end.strftime("%H:%M"),
        )
    since = datetime.now(UTC)
    tag = member["id"][-6:]
    for title, urgent in ((f"Quiet {tag}", False), (f"Urgent {tag}", True)):
        create_item(
            admin_client,
            type="reminder",
            title=title,
            start_at=in_hours(SOON),
            urgent=urgent,
            assignee_member_ids=[member["id"]],
        )
    wait_for(lambda: titled(kid.email, since, f"Urgent {tag}"))
    assert titled(kid.email, since, f"Quiet {tag}") == []
    held = wait_for(lambda: titled(kid.email, since, f"Quiet {tag}"), timeout=300)[0]
    assert datetime.fromisoformat(str(held["Created"]).replace("Z", "+00:00")) >= quiet_end.astimezone(UTC)


@pytest.mark.req("REQ-019")
@pytest.mark.spec("SPEC-001")
def test_req019_c2_turns_channel_off(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-019 criterion 2: WHEN a user turns a channel off THE SYSTEM SHALL stop using it for that user."""
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    since = datetime.now(UTC)
    tag = member["id"][-6:]
    create_item(
        admin_client, type="reminder", title=f"On {tag}", start_at=in_hours(SOON), assignee_member_ids=[member["id"]]
    )
    wait_for(lambda: titled(kid.email, since, f"On {tag}"))
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        save_channels(c, [])
        assert c.get("/v1/me/notification-preferences").json()["channels_by_type"]["reminder"] == []
    start = in_hours(SOON)
    create_item(admin_client, type="reminder", title=f"Off {tag}", start_at=start, assignee_member_ids=[member["id"]])
    wait_for(lambda: datetime.now(UTC) > datetime.fromisoformat(start) + timedelta(seconds=90), timeout=180)
    assert titled(kid.email, since, f"Off {tag}") == []
