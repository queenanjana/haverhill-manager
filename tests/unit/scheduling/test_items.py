"""Unit tests for items and their linked events and reminders (REQ-012, REQ-040, REQ-041)."""

from typing import Any

import pytest
from django.test import Client
from scheduling.models import Item, Occurrence

from tests.unit.scheduling.conftest import JSON, agenda, create_item, later


@pytest.mark.req("REQ-012")
def test_item_requires_type_title_start_and_assignee(parent_client: Client, family: dict[str, Any]) -> None:
    missing = parent_client.post("/v1/items", {"type": "task", "title": "Dishes"}, content_type=JSON)
    assert missing.status_code == 422
    fields = {e["field"] for e in missing.json()["errors"]}
    assert "assignee_member_ids" in fields
    bad_type = parent_client.post(
        "/v1/items",
        {"type": "chore", "title": "x", "start_at": later(), "assignee_member_ids": [family["maya"].pk]},
        content_type=JSON,
    )
    assert bad_type.status_code == 422
    naive = parent_client.post(
        "/v1/items",
        {"type": "task", "title": "x", "start_at": "2030-01-01T10:00:00", "assignee_member_ids": [family["maya"].pk]},
        content_type=JSON,
    )
    assert naive.status_code == 422


@pytest.mark.req("REQ-040")
def test_task_creates_linked_event_and_default_reminder(parent_client: Client, family: dict[str, Any]) -> None:
    start = later()
    task = create_item(
        parent_client, type="task", title="Dishes", start_at=start, duration_minutes=10,
        assignee_member_ids=[family["maya"].pk],
    )  # fmt: skip
    assert task["linked_event_id"] and len(task["reminders"]) == 1 and task["reminders"][0]["offset_minutes"] == 0
    assert task["counts_for_rewards"] is True
    event = Item.objects.get(pk=task["linked_event_id"])
    assert event.type == "event" and event.start_at is not None and event.duration_minutes == 10
    kinds = sorted(o["item"]["type"] for o in agenda(parent_client))
    assert kinds == ["event", "reminder", "task"]


@pytest.mark.req("REQ-041")
def test_event_reminders_at_offsets(parent_client: Client, family: dict[str, Any]) -> None:
    event = create_item(
        parent_client, type="event", title="Violin lesson", start_at=later(48), duration_minutes=45,
        assignee_member_ids=[family["maya"].pk],
        reminders=[{"offset_minutes": 1440}, {"offset_minutes": 60}],
    )  # fmt: skip
    occurrences = Occurrence.objects.filter(item__parent_item_id=event["id"]).order_by("scheduled_at")
    root = Occurrence.objects.get(item_id=event["id"])
    gaps = [int((root.scheduled_at - o.scheduled_at).total_seconds() // 60) for o in occurrences]
    assert gaps == [1440, 60]


@pytest.mark.req("REQ-012")
def test_member_creates_only_for_self_and_edits_only_own(
    parent_client: Client, kid_client: Client, family: dict[str, Any]
) -> None:
    other = kid_client.post(
        "/v1/items",
        {"type": "reminder", "title": "x", "start_at": later(), "assignee_member_ids": [family["sam"].pk]},
        content_type=JSON,
    )
    assert other.status_code == 403
    no_rewards = kid_client.post(
        "/v1/items",
        {"type": "task", "title": "x", "start_at": later(), "assignee_member_ids": [family["maya"].pk],
         "counts_for_rewards": False},
        content_type=JSON,
    )  # fmt: skip
    assert no_rewards.status_code == 403
    own = create_item(
        kid_client, type="task", title="Homework", start_at=later(), assignee_member_ids=[family["maya"].pk]
    )
    parents = create_item(
        parent_client, type="task", title="Tidy", start_at=later(), assignee_member_ids=[family["maya"].pk]
    )
    assert (
        kid_client.patch(
            f"/v1/items/{own['id']}", {"title": "Maths"}, content_type=JSON, headers={"If-Match": '"1"'}
        ).status_code
        == 200
    )
    assert (
        kid_client.patch(
            f"/v1/items/{parents['id']}", {"title": "No"}, content_type=JSON, headers={"If-Match": '"1"'}
        ).status_code
        == 403
    )
    assert kid_client.delete(f"/v1/items/{parents['id']}").status_code == 403
    assert parent_client.delete(f"/v1/items/{own['id']}").status_code == 204


@pytest.mark.req("REQ-012")
def test_stale_etag_and_missing_if_match(parent_client: Client, family: dict[str, Any]) -> None:
    item = create_item(
        parent_client, type="reminder", title="Call", start_at=later(), assignee_member_ids=[family["sam"].pk]
    )
    url = f"/v1/items/{item['id']}"
    assert parent_client.patch(url, {"title": "a"}, content_type=JSON).status_code == 428
    ok = parent_client.patch(url, {"title": "a"}, content_type=JSON, headers={"If-Match": '"1"'})
    assert ok.status_code == 200 and ok["ETag"] == '"2"'
    assert parent_client.patch(url, {"title": "b"}, content_type=JSON, headers={"If-Match": '"1"'}).status_code == 412


@pytest.mark.req("REQ-040")
def test_task_schedule_change_moves_linked_items_and_event_retime_is_409(
    parent_client: Client, family: dict[str, Any]
) -> None:
    task = create_item(
        parent_client, type="task", title="Dishes", start_at=later(2), assignee_member_ids=[family["maya"].pk]
    )
    new_start = later(5)
    moved = parent_client.patch(
        f"/v1/items/{task['id']}", {"start_at": new_start}, content_type=JSON, headers={"If-Match": '"1"'}
    )
    assert moved.status_code == 200
    times = {o["item"]["type"]: o["scheduled_at"] for o in agenda(parent_client)}
    assert times == {"task": new_start, "event": new_start, "reminder": new_start}
    retime = parent_client.patch(
        f"/v1/items/{task['linked_event_id']}", {"start_at": later(9)}, content_type=JSON, headers={"If-Match": '"1"'}
    )
    assert retime.status_code == 409 and retime.json()["task_id"] == task["id"]


@pytest.mark.req("REQ-012")
def test_delete_archives_linked_items_and_removes_future_occurrences(
    parent_client: Client, family: dict[str, Any]
) -> None:
    task = create_item(
        parent_client, type="task", title="Dishes", start_at=later(), assignee_member_ids=[family["maya"].pk]
    )
    assert parent_client.delete(f"/v1/items/{task['id']}").status_code == 204
    assert Item.objects.filter(archived_at__isnull=True).count() == 0
    assert agenda(parent_client) == []
