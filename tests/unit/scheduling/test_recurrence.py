"""Unit tests for recurrence, rotation and kid change notices (REQ-013, REQ-014, REQ-036)."""

from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from django.core import mail
from django.test import Client
from scheduling.models import Occurrence
from scheduling.services import generation, recurrence

from core.clock import now
from core.settings_service import set_setting
from core.timefmt import utc_stamp
from tests.unit.scheduling.conftest import JSON, agenda, create_item, later


def window(c: Client, days: float, **filters: str) -> list[dict[str, Any]]:
    params = {"from": utc_stamp(now() - timedelta(hours=1)), "to": utc_stamp(now() + timedelta(days=days))}
    return agenda(c, **(params | filters))


@pytest.mark.req("REQ-013")
def test_daily_rule_materializes_sixty_days(parent_client: Client, family: dict[str, Any]) -> None:
    item = create_item(
        parent_client, type="reminder", title="Water", start_at=later(1), rrule="FREQ=DAILY",
        assignee_member_ids=[family["maya"].pk],
    )  # fmt: skip
    count = Occurrence.objects.filter(item_id=item["id"]).count()
    assert 59 <= count <= 61


@pytest.mark.req("REQ-013")
@pytest.mark.parametrize(
    "rule", ["FREQ=MINUTELY;INTERVAL=4", "FREQ=SECONDLY", "FREQ=YEARLY", "FREQ=DAILY;UNTIL=20300101"]
)
def test_rejected_rules(parent_client: Client, family: dict[str, Any], rule: str) -> None:
    response = parent_client.post(
        "/v1/items",
        {
            "type": "reminder",
            "title": "x",
            "start_at": later(),
            "rrule": rule,
            "assignee_member_ids": [family["maya"].pk],
        },
        content_type=JSON,
    )
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "rrule"


@pytest.mark.req("REQ-013")
def test_minutely_every_five_minutes_with_active_window(parent_client: Client, family: dict[str, Any]) -> None:
    ok = create_item(
        parent_client, type="reminder", title="Stretch", start_at=later(1), rrule="FREQ=MINUTELY;INTERVAL=5",
        active_window_start="08:00", active_window_end="09:00", assignee_member_ids=[family["maya"].pk],
    )  # fmt: skip
    zone = ZoneInfo("America/Edmonton")
    times = [o.scheduled_at.astimezone(zone) for o in Occurrence.objects.filter(item_id=ok["id"])]
    assert times and all("08:00" <= t.strftime("%H:%M") <= "09:00" for t in times)
    # Both window ends are inclusive, so a start on a five-minute mark gives 13 a day.
    assert len({t.date() for t in times}) >= 59 and len(times) <= 61 * 13


@pytest.mark.req("REQ-013")
def test_rule_change_keeps_closed_and_moved_occurrences(parent_client: Client, family: dict[str, Any]) -> None:
    task = create_item(
        parent_client, type="task", title="Dishes", start_at=later(1), rrule="FREQ=DAILY",
        assignee_member_ids=[family["maya"].pk],
    )  # fmt: skip
    rows = sorted(window(parent_client, 3, item_id=task["id"]), key=lambda o: o["scheduled_at"])
    first, second = rows[0], rows[1]
    assert parent_client.post(f"/v1/occurrences/{first['id']}/completions", {}, content_type=JSON).status_code == 201
    etag = parent_client.get(f"/v1/occurrences/{second['id']}").headers["ETag"]
    moved_to = utc_stamp(datetime.fromisoformat(second["scheduled_at"]) + timedelta(hours=3))
    moved = parent_client.patch(
        f"/v1/occurrences/{second['id']}", {"scheduled_at": moved_to}, content_type=JSON, headers={"If-Match": etag}
    )
    assert moved.status_code == 200
    changed = parent_client.patch(
        f"/v1/items/{task['id']}", {"rrule": "FREQ=WEEKLY"}, content_type=JSON, headers={"If-Match": '"1"'}
    )
    assert changed.status_code == 200
    remaining = Occurrence.objects.filter(item_id=task["id"])
    ids = set(remaining.values_list("id", flat=True))
    assert first["id"] in ids and second["id"] in ids
    assert 9 <= remaining.count() <= 12  # weekly for 60 days, plus the two kept


@pytest.mark.req("REQ-013")
def test_same_local_time_across_daylight_saving(parent_client: Client, family: dict[str, Any]) -> None:
    set_setting("household_timezone", "America/Toronto")
    start = datetime(2027, 3, 10, 7, 0, tzinfo=ZoneInfo("America/Toronto"))  # DST starts 2027-03-14
    spec = {"rrule": "FREQ=DAILY", "rrule_until": None, "active_window_start": None, "active_window_end": None}
    times = [at for _, at in recurrence.expand(spec, start.astimezone(UTC), start.astimezone(UTC) + timedelta(days=8))]
    local = {t.astimezone(ZoneInfo("America/Toronto")).strftime("%H:%M") for t in times}
    assert local == {"07:00"} and len({t.strftime("%H:%M") for t in times}) == 2


@pytest.mark.req("REQ-013")
def test_until_date_means_through_that_local_day(parent_client: Client, family: dict[str, Any]) -> None:
    start = (now() + timedelta(hours=1)).replace(microsecond=0)
    end_day = (start + timedelta(days=3)).astimezone(ZoneInfo("America/Edmonton")).date()
    item = create_item(
        parent_client, type="reminder", title="Study", start_at=utc_stamp(start), rrule="FREQ=DAILY",
        rrule_until=end_day.isoformat(), assignee_member_ids=[family["maya"].pk],
    )  # fmt: skip
    assert Occurrence.objects.filter(item_id=item["id"]).count() == 4


@pytest.mark.req("REQ-013")
def test_extend_all_runs_once_per_day(parent_client: Client, family: dict[str, Any]) -> None:
    create_item(
        parent_client, type="reminder", title="Water", start_at=later(1), rrule="FREQ=DAILY",
        assignee_member_ids=[family["maya"].pk],
    )  # fmt: skip
    assert generation.extend_all() == 1
    assert generation.extend_all() == 0
    assert generation.extend_all(force=True) == 1


@pytest.mark.req("REQ-014")
def test_rotate_takes_turns_in_order(parent_client: Client, family: dict[str, Any]) -> None:
    maya, sam = family["maya"], family["sam"]
    task = create_item(
        parent_client, type="task", title="Trash", start_at=later(1), rrule="FREQ=DAILY", assignment_mode="rotate",
        assignee_member_ids=[maya.pk, sam.pk],
    )  # fmt: skip
    order = Occurrence.objects.filter(item_id=task["id"]).order_by("scheduled_at").values_list("member_id", flat=True)
    assert list(order[:4]) == [maya.pk, sam.pk, maya.pk, sam.pk]


@pytest.mark.req("REQ-014")
def test_any_is_one_shared_occurrence_done_for_all(
    parent_client: Client, kid_client: Client, family: dict[str, Any]
) -> None:
    task = create_item(
        parent_client, type="task", title="Feed the dog", start_at=later(1), assignment_mode="any",
        assignee_member_ids=[family["maya"].pk, family["sam"].pk],
    )  # fmt: skip
    rows = [o for o in agenda(kid_client) if o["item"]["id"] == task["id"]]
    assert len(rows) == 1 and rows[0]["member"] is None
    assert kid_client.post(f"/v1/occurrences/{rows[0]['id']}/completions", {}, content_type=JSON).status_code == 201
    assert [o["status"] for o in agenda(parent_client) if o["item"]["id"] == task["id"]] == ["done"]


@pytest.mark.req("REQ-036")
def test_parent_changes_kid_item_kid_is_told(
    parent_client: Client, kid_client: Client, family: dict[str, Any], django_capture_on_commit_callbacks: Any
) -> None:
    item = create_item(
        kid_client, type="reminder", title="Call Ana", start_at=later(), assignee_member_ids=[family["maya"].pk]
    )
    mail.outbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        own = kid_client.patch(
            f"/v1/items/{item['id']}", {"title": "Call Ana back"}, content_type=JSON, headers={"If-Match": '"1"'}
        )
    assert own.status_code == 200 and mail.outbox == []
    with django_capture_on_commit_callbacks(execute=True):
        assert (
            parent_client.patch(
                f"/v1/items/{item['id']}", {"title": "Call Ana tonight"}, content_type=JSON, headers={"If-Match": '"2"'}
            ).status_code
            == 200
        )
    assert mail.outbox[-1].to == ["maya@example.com"] and "changed" in mail.outbox[-1].body
    with django_capture_on_commit_callbacks(execute=True):
        assert parent_client.delete(f"/v1/items/{item['id']}").status_code == 204
    assert "deleted" in mail.outbox[-1].body and "Call Ana tonight" in mail.outbox[-1].body


@pytest.mark.req("REQ-014")
def test_member_filter_includes_shared_occurrences(parent_client: Client, family: dict[str, Any]) -> None:
    task = create_item(
        parent_client, type="task", title="Feed the dog", start_at=later(1), assignment_mode="any",
        assignee_member_ids=[family["maya"].pk, family["sam"].pk],
    )  # fmt: skip
    for member in ("maya", "sam"):
        rows = agenda(parent_client, member_id=family[member].pk, type="task")
        assert [o["item"]["id"] for o in rows] == [task["id"]]
