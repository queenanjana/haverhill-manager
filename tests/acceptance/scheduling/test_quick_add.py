"""Acceptance tests for REQ-036 (SPEC-001): one test per acceptance criterion (QuickAdd and ItemEditor screens
through Playwright, the rest through the API)."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    browser_page,
    create_item,
    create_member,
    emails_to,
    in_hours,
    latest_email_text,
    member_account,
    new_client,
    sign_in,
)

HOUSEHOLD = ZoneInfo("America/Edmonton")


@pytest.mark.req("REQ-036")
@pytest.mark.spec("SPEC-001")
def test_req036_c1_member_opens_quick_add(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-036 criterion 1: WHEN a member opens quick add THE SYSTEM SHALL ask only for kind, title, time, repeat preset and optional end date, with sensible defaults (reminder, today, next whole hour, once)."""
    kid = member_account(base_url, admin_account, create_member(admin_client, "Maya")["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        with browser_page(base_url, c) as page:
            page.goto("/")
            page.get_by_role("link", name="+ Add").click()
            form = page.get_by_role("form", name="Quick add")
            form.wait_for()
            names = {n for n in form.locator("input, select, textarea").evaluate_all("els => els.map(e => e.name)")}
            assert names == {"type", "title", "start_at", "repeat"}
            assert form.get_by_label("Reminder").is_checked()
            assert form.locator("select[name=repeat]").input_value() == "once"
            local_now = datetime.now(HOUSEHOLD)
            expected = (local_now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)).strftime(
                "%Y-%m-%dT%H:%M"
            )
            assert form.locator("input[name=start_at]").input_value() == expected
            form.locator("select[name=repeat]").select_option("daily")
            names = {n for n in form.locator("input, select").evaluate_all("els => els.map(e => e.name)")}
            assert names == {"type", "title", "start_at", "repeat", "rrule_until"}  # the optional end date


@pytest.mark.req("REQ-036")
@pytest.mark.spec("SPEC-001")
def test_req036_c2_member_saves_quick_task(base_url: str, admin_client: httpx.Client, admin_account: Account) -> None:
    """REQ-036 criterion 2: WHEN a member saves a quick task THE SYSTEM SHALL create it for their own profile with its linked event and reminder, counting toward rewards."""
    own = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, own["id"])
    title = f"Study for the science test {own['id'][-6:]}"
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        with browser_page(base_url, c) as page:
            page.goto("/add")
            form = page.get_by_role("form", name="Quick add")
            form.get_by_label("Task").check()
            form.get_by_label("Title").fill(title)
            form.locator("select[name=repeat]").select_option("school_days")
            form.get_by_role("button", name="Add").click()
            page.get_by_role("heading", name="Today").wait_for()
        items = [i for i in c.get("/v1/items").json()["data"] if i["title"] == title]
    assert len(items) == 1
    task = items[0]
    assert task["type"] == "task" and task["assignee_member_ids"] == [own["id"]] and task["created_by"] == kid.user_id
    assert task["rrule"] == "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR" and task["counts_for_rewards"] is True
    assert task["linked_event_id"] and len(task["reminders"]) == 1
    event = admin_client.get(f"/v1/items/{task['linked_event_id']}").json()
    assert event["type"] == "event" and event["rrule"] == task["rrule"]


@pytest.mark.req("REQ-036")
@pytest.mark.spec("SPEC-001")
def test_req036_c3_member_opens_one_own_items(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-036 criterion 3: WHEN a member opens one of their own items THE SYSTEM SHALL let them change any of its settings in the full editor."""
    own = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, own["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        task = create_item(c, type="task", title="Violin", start_at=in_hours(3), assignee_member_ids=[own["id"]])
        with browser_page(base_url, c) as page:
            page.goto(f"/items/{task['id']}")
            form = page.get_by_role("form", name="Edit item")
            form.wait_for()
            for label in (
                "Title",
                "Duration in minutes",
                "Repeat",
                "Notes",
                "Minutes allowed after the start before it counts as missed",
            ):
                assert form.get_by_label(label).is_editable(), label
            assert form.get_by_role("group", name="Reminders").is_visible()
            form.get_by_label("Title").fill("Violin practice")
            form.get_by_label("Duration in minutes").fill("25")
            form.locator("select[name=repeat]").select_option("daily")
            form.get_by_label("Notes").fill("Scales first")
            form.get_by_role("button", name="Save changes").click()
            page.get_by_role("heading", name="Today").wait_for()
        changed = c.get(f"/v1/items/{task['id']}").json()
    assert changed["title"] == "Violin practice" and changed["duration_minutes"] == 25
    assert changed["rrule"] == "FREQ=DAILY" and changed["notes"] == "Scales first"


@pytest.mark.req("REQ-036")
@pytest.mark.spec("SPEC-001")
def test_req036_c4_guardian_changes_deletes_item_kid_created(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-036 criterion 4: WHEN a guardian changes or deletes an item a kid created THE SYSTEM SHALL notify the kid of the change."""
    own = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, own["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        item = create_item(c, type="reminder", title="Call Ana", start_at=in_hours(3), assignee_member_ids=[own["id"]])
    before = len(emails_to(kid.email))
    changed = admin_client.patch(
        f"/v1/items/{item['id']}", json={"title": "Call Ana tonight"}, headers={"If-Match": '"1"'}
    )
    assert changed.status_code == 200
    text = latest_email_text(kid.email, after=before)
    assert "changed" in text and "Call Ana tonight" in text
    assert admin_client.delete(f"/v1/items/{item['id']}").status_code == 204
    text = latest_email_text(kid.email, after=before + 1)
    assert "deleted" in text and "Call Ana tonight" in text
