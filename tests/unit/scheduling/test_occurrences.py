"""Unit tests for completing, skipping, undoing, rescheduling, acknowledging and cancelling (REQ-015, REQ-016,
REQ-040, REQ-041, REQ-042)."""

from datetime import timedelta
from typing import Any

import pytest
from django.test import Client

from core.clock import OFFSET_KEY
from core.models import Setting
from tests.unit.scheduling.conftest import JSON, agenda, create_item, later


def by_type(c: Client) -> dict[str, dict[str, Any]]:
    return {o["item"]["type"]: o for o in agenda(c)}


def shift(delta: timedelta) -> None:
    Setting.objects.update_or_create(key=OFFSET_KEY, defaults={"value": delta.total_seconds()})


@pytest.mark.req("REQ-016")
@pytest.mark.req("REQ-040")
def test_complete_stops_reminders_shows_on_event_and_undo(kid_client: Client, family: dict[str, Any]) -> None:
    create_item(kid_client, type="task", title="Homework", start_at=later(), assignee_member_ids=[family["maya"].pk])
    task = by_type(kid_client)["task"]
    assert task["can_complete"] is True
    done = kid_client.post(f"/v1/occurrences/{task['id']}/completions", {"note": "ok"}, content_type=JSON)
    assert done.status_code == 201 and done.json()["status"] == "done"
    assert done.json()["completed_by"] == family["kid"].pk and done.json()["completed_at"]
    after = by_type(kid_client)
    assert after["reminder"]["status"] == "expired" and after["event"]["task_status"] == "done"
    assert kid_client.delete(f"/v1/occurrences/{task['id']}/completions/current").status_code == 204
    restored = by_type(kid_client)
    assert restored["task"]["status"] == "pending" and restored["reminder"]["status"] == "pending"


@pytest.mark.req("REQ-016")
def test_skip_event_completion_422_and_reschedule(parent_client: Client, family: dict[str, Any]) -> None:
    create_item(parent_client, type="task", title="Dishes", start_at=later(), assignee_member_ids=[family["maya"].pk])
    occurrences = by_type(parent_client)
    event_done = parent_client.post(f"/v1/occurrences/{occurrences['event']['id']}/completions", {}, content_type=JSON)
    assert event_done.status_code == 422
    reminder_done = parent_client.post(
        f"/v1/occurrences/{occurrences['reminder']['id']}/completions", {}, content_type=JSON
    )
    assert reminder_done.status_code == 422
    task_id = occurrences["task"]["id"]
    current = parent_client.get(f"/v1/occurrences/{task_id}")
    new_time = later(6)
    moved = parent_client.patch(
        f"/v1/occurrences/{task_id}",
        {"scheduled_at": new_time},
        content_type=JSON,
        headers={"If-Match": current["ETag"]},
    )
    assert moved.status_code == 200 and moved.json()["is_exception"] is True
    assert {o["scheduled_at"] for o in agenda(parent_client)} == {new_time}
    skipped = parent_client.post(f"/v1/occurrences/{task_id}/skips", {"reason": "Away"}, content_type=JSON)
    assert skipped.status_code == 201 and skipped.json()["status"] == "skipped"


@pytest.mark.req("REQ-015")
@pytest.mark.req("REQ-042")
def test_overdue_task_missed_and_reminder_expired(parent_client: Client, family: dict[str, Any]) -> None:
    create_item(
        parent_client, type="task", title="Dishes", start_at=later(1), grace_minutes=30,
        assignee_member_ids=[family["maya"].pk],
    )  # fmt: skip
    create_item(
        parent_client, type="reminder", title="Call Sam", start_at=later(1), repeat_every_minutes=30, repeat_max=2,
        assignee_member_ids=[family["sam"].pk],
    )  # fmt: skip
    shift(timedelta(hours=1, minutes=45))
    statuses = {o["item"]["title"]: o["status"] for o in agenda(parent_client) if o["item"]["parent_item_id"] is None}
    assert statuses == {"Dishes": "missed", "Call Sam": "pending"}
    shift(timedelta(hours=3, minutes=5))
    statuses = {o["item"]["title"]: o["status"] for o in agenda(parent_client) if o["item"]["parent_item_id"] is None}
    assert statuses == {"Dishes": "missed", "Call Sam": "expired"}


@pytest.mark.req("REQ-042")
@pytest.mark.req("REQ-041")
def test_acknowledge_reminder_and_cancel_event(parent_client: Client, family: dict[str, Any]) -> None:
    create_item(parent_client, type="reminder", title="Water", start_at=later(), assignee_member_ids=[family["sam"].pk])
    create_item(
        parent_client, type="event", title="Lesson", start_at=later(30), assignee_member_ids=[family["sam"].pk],
        reminders=[{"offset_minutes": 60}],
    )  # fmt: skip
    rows = agenda(parent_client)
    reminder = next(o for o in rows if o["item"]["title"] == "Water")
    event = next(o for o in rows if o["item"]["type"] == "event")
    acked = parent_client.post(f"/v1/occurrences/{reminder['id']}/acknowledgements", {}, content_type=JSON)
    assert acked.status_code == 201 and acked.json()["status"] == "acknowledged"
    cancelled = parent_client.post(
        f"/v1/occurrences/{event['id']}/cancellations", {"reason": "Sick"}, content_type=JSON
    )
    assert cancelled.status_code == 201 and cancelled.json()["status"] == "cancelled"
    linked = next(
        o for o in agenda(parent_client) if o["item"]["title"] == "Lesson" and o["item"]["type"] == "reminder"
    )
    assert linked["status"] == "expired"


@pytest.mark.req("REQ-007")
def test_member_sees_only_own_occurrences(kid_client: Client, parent_client: Client, family: dict[str, Any]) -> None:
    create_item(parent_client, type="reminder", title="Mine", start_at=later(), assignee_member_ids=[family["maya"].pk])
    create_item(parent_client, type="reminder", title="Sam's", start_at=later(), assignee_member_ids=[family["sam"].pk])
    assert [o["item"]["title"] for o in agenda(kid_client)] == ["Mine"]
    hidden = next(o for o in agenda(parent_client) if o["item"]["title"] == "Sam's")
    assert kid_client.get(f"/v1/occurrences/{hidden['id']}").status_code == 404
