"""Acceptance tests for REQ-034 (SPEC-001): one test per acceptance criterion. Telegram is a staging double of
the Bot API; the app's bot service long-polls it like the real one."""

# Change history
# 2026-12-13T12:15:00.000Z SPEC-002 (REQ-034): test bug, the app behaves as documented: c1 failed by 0.08 s because the test machine clock runs behind staging; now allows 5 s of skew.
#   Approved by: 223433117+queenanjana@users.noreply.github.com (chat, 2026-12-13T12:09:38.000Z).

import random
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    agenda,
    create_item,
    create_member,
    in_hours,
    member_account,
    new_client,
    of_item,
    save_channels,
    set_clock,
    sign_in,
    telegram_answers,
    telegram_messages,
    telegram_update,
    wait_for,
)


def press_start(chat_id: int, link_url: str) -> None:
    code = link_url.split("start=", 1)[1]
    telegram_update({"message": {"message_id": 1, "text": f"/start {code}", "chat": {"id": chat_id, "type": "private"},
                                 "from": {"id": chat_id, "is_bot": False, "first_name": "Maya"}}})  # fmt: skip


def linked_kid(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> tuple[dict[str, Any], Account, int]:
    member = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, member["id"])
    chat_id = random.randint(10**8, 10**9)  # noqa: S311  # a test chat id, not a secret
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        link = c.post("/v1/me/telegram-links", json={})
        assert link.status_code == 201, link.text
        press_start(chat_id, link.json()["link_url"])
        wait_for(lambda: c.get("/v1/me").json()["telegram_linked"], timeout=60)
        save_channels(c, ["telegram"])
    return member, kid, chat_id


def press(chat_id: int, data: str) -> str:
    callback_id = str(random.randint(10**8, 10**9))  # noqa: S311
    telegram_update({"callback_query": {"id": callback_id, "data": data, "from": {"id": chat_id, "is_bot": False, "first_name": "Maya"},
                                        "message": {"message_id": 2, "chat": {"id": chat_id, "type": "private"}}}})  # fmt: skip
    answer: dict[str, Any] = wait_for(
        lambda: [a for a in telegram_answers() if a["callback_query_id"] == callback_id], timeout=60
    )[0]
    return str(answer.get("text", ""))


@pytest.mark.req("REQ-034")
@pytest.mark.spec("SPEC-001")
def test_req034_c1_starts_linking(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-034 criterion 1: WHEN a user starts linking THE SYSTEM SHALL give a one-time link to the bot that expires after 15 minutes, and SHALL link the chat when the user presses Start."""
    member, kid, chat_id = linked_kid(base_url, admin_client, admin_account)
    assert wait_for(lambda: telegram_messages(chat_id), timeout=30)  # the bot confirms in the chat
    sam = member_account(base_url, admin_account, create_member(admin_client, "Sam")["id"], label="sam")
    with new_client(base_url) as c:
        assert sign_in(c, sam).status_code == 200
        link = c.post("/v1/me/telegram-links", json={}).json()
        assert link["link_url"].startswith("https://t.me/") and link["linked"] is False
        lifetime = datetime.fromisoformat(link["expires_at"].replace("Z", "+00:00")) - datetime.now(UTC)
        assert timedelta(minutes=14) < lifetime <= timedelta(minutes=15, seconds=5)  # allows for clock skew
        try:
            set_clock(base_url, 16 * 60)
            press_start(chat_id + 1, link["link_url"])
            wait_for(lambda: telegram_messages(chat_id + 1), timeout=60)  # the bot answers, but does not link
            assert c.get("/v1/me").json()["telegram_linked"] is False
        finally:
            set_clock(base_url, 0)
        again = c.post("/v1/me/telegram-links", json={}).json()
        press_start(chat_id + 2, again["link_url"])
        wait_for(lambda: c.get("/v1/me").json()["telegram_linked"], timeout=60)
        press_start(chat_id + 3, again["link_url"])  # one-time: the used link links nothing else
        wait_for(lambda: telegram_messages(chat_id + 3), timeout=60)
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        assert c.get("/v1/me").json()["telegram_linked"] is True
    _ = member


@pytest.mark.req("REQ-034")
@pytest.mark.spec("SPEC-001")
def test_req034_c2_reminder_due_linked_user_telegram(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-034 criterion 2: WHEN a reminder is due for a linked user with Telegram enabled THE SYSTEM SHALL send it to their chat with Done and Snooze 10 min buttons."""
    member, _kid, chat_id = linked_kid(base_url, admin_client, admin_account)
    title = f"Trumpet practice {member['id'][-6:]}"
    create_item(
        admin_client, type="task", title=title, start_at=in_hours(40 / 3600), assignee_member_ids=[member["id"]]
    )
    sent = wait_for(lambda: [m for m in telegram_messages(chat_id) if title in str(m.get("text"))])[0]
    buttons = sent["reply_markup"]["inline_keyboard"][0]
    assert [b["text"] for b in buttons] == ["Done", "Snooze 10 min"]
    assert "/occurrences/" in sent["text"]


@pytest.mark.req("REQ-034")
@pytest.mark.spec("SPEC-001")
def test_req034_c3_user_presses_done(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-034 criterion 3: WHEN the user presses Done THE SYSTEM SHALL complete the occurrence as that user, applying the same permission checks as the app."""
    member, kid, chat_id = linked_kid(base_url, admin_client, admin_account)
    sibling = create_member(admin_client, "Sam")
    title = f"Dishes {member['id'][-6:]}"
    own = create_item(
        admin_client, type="task", title=title, start_at=in_hours(40 / 3600), assignee_member_ids=[member["id"]]
    )
    theirs = create_item(
        admin_client, type="task", title="Not yours", start_at=in_hours(2), assignee_member_ids=[sibling["id"]]
    )
    sent = wait_for(lambda: [m for m in telegram_messages(chat_id) if title in str(m.get("text"))])[0]
    done = sent["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
    assert press(chat_id, done).startswith("Done")
    rows = agenda(admin_client, member_id=member["id"])
    occurrence = of_item(rows, own["id"])[0]
    assert occurrence["status"] == "done" and occurrence["completed_by"] == kid.user_id
    other = of_item(agenda(admin_client, member_id=sibling["id"]), theirs["id"])[0]
    press(chat_id, "done:" + other["id"])
    assert of_item(agenda(admin_client, member_id=sibling["id"]), theirs["id"])[0]["status"] == "pending"
