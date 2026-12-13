"""Acceptance tests for REQ-040 (SPEC-001): one test per acceptance criterion."""

from datetime import datetime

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
    sign_in,
)


def minutes_between(a: str, b: str) -> int:
    return int((datetime.fromisoformat(a) - datetime.fromisoformat(b)).total_seconds() // 60)


@pytest.mark.req("REQ-040")
@pytest.mark.spec("SPEC-001")
def test_req040_c1_task_created(admin_client: httpx.Client) -> None:
    """REQ-040 criterion 1: WHEN a task is created THE SYSTEM SHALL create a linked calendar event with the task's start, duration and recurrence, and a linked reminder at the task's start (or the reminders given in the request)."""
    member = create_member(admin_client, "Maya")
    start = in_hours(5)
    default = create_item(
        admin_client,
        type="task",
        title="Dishes",
        start_at=start,
        duration_minutes=15,
        assignee_member_ids=[member["id"]],
    )
    event = admin_client.get(f"/v1/items/{default['linked_event_id']}").json()
    assert event["type"] == "event" and event["parent_item_id"] == default["id"]
    assert event["start_at"] == start and event["duration_minutes"] == 15 and event["rrule"] == default["rrule"]
    assert [r["offset_minutes"] for r in default["reminders"]] == [0]
    rows = agenda(admin_client, member_id=member["id"])
    task_occurrence = of_item(rows, default["id"])[0]
    reminder_occurrence = of_item(rows, default["reminders"][0]["id"])[0]
    assert reminder_occurrence["scheduled_at"] == task_occurrence["scheduled_at"] == start
    custom = create_item(
        admin_client, type="task", title="Practice", start_at=start, assignee_member_ids=[member["id"]],
        reminders=[{"offset_minutes": 30}, {"offset_minutes": 5}],
    )  # fmt: skip
    rows = agenda(admin_client, member_id=member["id"])
    gaps = sorted(minutes_between(start, of_item(rows, r["id"])[0]["scheduled_at"]) for r in custom["reminders"])
    assert gaps == [5, 30]


@pytest.mark.req("REQ-040")
@pytest.mark.spec("SPEC-001")
def test_req040_c2_task_s_schedule_changes(admin_client: httpx.Client) -> None:
    """REQ-040 criterion 2: WHEN a task's schedule changes THE SYSTEM SHALL apply the same change to its linked event and reminders."""
    member = create_member(admin_client, "Maya")
    task = create_item(
        admin_client, type="task", title="Dishes", start_at=in_hours(5), duration_minutes=10,
        assignee_member_ids=[member["id"]], reminders=[{"offset_minutes": 15}],
    )  # fmt: skip
    new_start = in_hours(8)
    changed = admin_client.patch(
        f"/v1/items/{task['id']}", json={"start_at": new_start, "duration_minutes": 25}, headers={"If-Match": '"1"'}
    )
    assert changed.status_code == 200
    event = admin_client.get(f"/v1/items/{task['linked_event_id']}").json()
    assert event["start_at"] == new_start and event["duration_minutes"] == 25
    rows = agenda(admin_client, member_id=member["id"])
    assert [o["scheduled_at"] for o in of_item(rows, task["linked_event_id"])] == [new_start]
    reminder = of_item(rows, task["reminders"][0]["id"])
    assert len(reminder) == 1 and minutes_between(new_start, reminder[0]["scheduled_at"]) == 15


@pytest.mark.req("REQ-040")
@pytest.mark.spec("SPEC-001")
def test_req040_c3_task_occurrence_completed_skipped(admin_client: httpx.Client) -> None:
    """REQ-040 criterion 3: WHEN a task occurrence is completed or skipped THE SYSTEM SHALL stop its linked reminders for that occurrence and show the status on the calendar event."""
    member = create_member(admin_client, "Maya")
    for action, status in (("completions", "done"), ("skips", "skipped")):
        task = create_item(
            admin_client, type="task", title=f"Chore {action}", start_at=in_hours(3), assignee_member_ids=[member["id"]]
        )
        rows = agenda(admin_client, member_id=member["id"])
        occurrence = of_item(rows, task["id"])[0]
        assert admin_client.post(f"/v1/occurrences/{occurrence['id']}/{action}", json={}).status_code == 201
        rows = agenda(admin_client, member_id=member["id"])
        reminder = of_item(rows, task["reminders"][0]["id"])[0]
        assert reminder["status"] != "pending" and reminder["can_acknowledge"] is False
        event = of_item(rows, task["linked_event_id"])[0]
        assert event["task_status"] == status


@pytest.mark.req("REQ-040")
@pytest.mark.spec("SPEC-001")
def test_req040_c4_including_member_own_task_creates_task(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-040 criterion 4: WHEN any user, including a member for their own task, creates a task THE SYSTEM SHALL set `counts_for_rewards` to true; only a guardian or admin can turn it off."""
    own = create_member(admin_client, "Maya")
    kid = member_account(base_url, admin_account, own["id"])
    with new_client(base_url) as c:
        assert sign_in(c, kid).status_code == 200
        mine = create_item(c, type="task", title="Homework", start_at=in_hours(2), assignee_member_ids=[own["id"]])
        assert mine["counts_for_rewards"] is True
        refused = c.patch(f"/v1/items/{mine['id']}", json={"counts_for_rewards": False}, headers={"If-Match": '"1"'})
        assert refused.status_code == 403
    parents = create_item(
        admin_client, type="task", title="Tidy", start_at=in_hours(2), assignee_member_ids=[own["id"]]
    )
    assert parents["counts_for_rewards"] is True
    off = admin_client.patch(f"/v1/items/{mine['id']}", json={"counts_for_rewards": False}, headers={"If-Match": '"1"'})
    assert off.status_code == 200 and off.json()["counts_for_rewards"] is False


@pytest.mark.req("REQ-040")
@pytest.mark.spec("SPEC-001")
def test_req040_c5_edits_linked_event_s_time_directly(admin_client: httpx.Client) -> None:
    """REQ-040 criterion 5: WHEN a user edits a linked event's time directly THE SYSTEM SHALL respond 409 and point to the task, because the task owns the schedule."""
    member = create_member(admin_client, "Maya")
    task = create_item(
        admin_client, type="task", title="Dishes", start_at=in_hours(5), assignee_member_ids=[member["id"]]
    )
    response = admin_client.patch(
        f"/v1/items/{task['linked_event_id']}", json={"start_at": in_hours(9)}, headers={"If-Match": '"1"'}
    )
    assert response.status_code == 409
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["task_id"] == task["id"]
