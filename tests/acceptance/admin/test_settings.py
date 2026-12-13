"""Acceptance tests for REQ-026 (SPEC-001): one test per acceptance criterion."""

import random
from datetime import datetime, timedelta
from typing import Any

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    create_item,
    create_member,
    emails_to,
    in_hours,
    latest_email_text,
    link_telegram,
    stamp,
    unique_email,
)

pytestmark = pytest.mark.usefixtures("restore_settings")


def future(c: httpx.Client, item_id: str) -> list[dict[str, Any]]:
    params = {"from": in_hours(0), "to": in_hours(24 * 14), "item_id": item_id}
    rows: list[dict[str, Any]] = c.get("/v1/occurrences", params=params).json()["data"]
    return rows


@pytest.mark.req("REQ-026")
@pytest.mark.spec("SPEC-001")
def test_req026_c1_administrator_changes_household_time_zone(admin_client: httpx.Client) -> None:
    """REQ-026 criterion 1: WHEN an administrator changes the household time zone THE SYSTEM SHALL regenerate future pending occurrences."""
    member = create_member(admin_client, "Maya")
    start = datetime.fromisoformat(in_hours(2)) - timedelta(days=1)
    item = create_item(
        admin_client, type="reminder", title="Vitamins", start_at=stamp(start), rrule="FREQ=DAILY",
        assignee_member_ids=[member["id"]],
    )  # fmt: skip
    before = future(admin_client, item["id"])
    assert len(before) >= 14
    changed = admin_client.patch("/v1/admin/settings", json={"household_timezone": "America/Toronto"})
    assert changed.status_code == 200, changed.text
    assert changed.json()["household_timezone"] == "America/Toronto"
    after = future(admin_client, item["id"])
    assert {o["id"] for o in after}.isdisjoint({o["id"] for o in before})  # rebuilt, not kept
    assert [o["scheduled_at"] for o in after] == [o["scheduled_at"] for o in before]  # no clock change in range
    invalid = admin_client.patch("/v1/admin/settings", json={"household_timezone": "Mars/Olympus_Mons"})
    assert invalid.status_code == 422


@pytest.mark.req("REQ-026")
@pytest.mark.spec("SPEC-001")
def test_req026_c2_administrator_sends_test_message(admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-026 criterion 2: WHEN an administrator sends a test message THE SYSTEM SHALL report delivery success or the provider's error."""
    address = unique_email("test-message")
    before = len(emails_to(address))
    sent = admin_client.post("/v1/admin/test-messages", json={"channel": "email", "destination": address})
    assert sent.status_code == 200, sent.text
    assert sent.json()["delivered"] is True and sent.json()["error"] is None
    assert "this channel works" in latest_email_text(address, before)
    link_telegram(admin_client, -random.randint(10**8, 10**9))  # noqa: S311  # the double fails chats below 0
    refused = admin_client.post(
        "/v1/admin/test-messages", json={"channel": "telegram", "destination": admin_account.user_id}
    )
    assert refused.status_code == 200, refused.text
    assert refused.json()["delivered"] is False
    assert "Bad Gateway" in str(refused.json()["error"])
    settings = admin_client.get("/v1/admin/settings").json()
    secrets = ("SMS_GATEWAY_TOKEN", "TELEGRAM_BOT_TOKEN", "VAPID_PRIVATE_KEY", "password", "token")
    assert not any(s.lower() in str(settings).lower() for s in secrets)
