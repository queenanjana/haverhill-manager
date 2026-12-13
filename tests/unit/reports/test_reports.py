"""Unit tests for reports (REQ-021, REQ-022, REQ-023, REQ-024, REQ-041)."""

import csv
import io
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from django.test import Client
from scheduling.models import Occurrence

from core.settings_service import set_setting
from core.timefmt import utc_stamp
from tests.unit.scheduling.conftest import JSON, create_item

ZONE = ZoneInfo("America/Edmonton")
NOW = datetime(2026, 12, 10, 18, 0, tzinfo=UTC)  # Thursday 11:00 in Edmonton


@pytest.fixture(autouse=True)
def fixed_clock(db: None) -> None:
    set_setting("test_clock_offset_seconds", (NOW - datetime.now(UTC)).total_seconds())


def at(day: int, hour: int = 9) -> str:
    return utc_stamp(datetime(2026, 12, day, hour, 0, tzinfo=ZONE))


def task(c: Client, member_id: str, day: int, title: str = "Dishes", **fields: Any) -> Occurrence:
    item = create_item(c, type="task", title=title, start_at=at(day), assignee_member_ids=[member_id], **fields)
    return Occurrence.objects.get(item_id=item["id"])


def done(c: Client, occurrence: Occurrence, **body: Any) -> None:
    body.setdefault("completed_at", utc_stamp(occurrence.scheduled_at))
    response = c.post(f"/v1/occurrences/{occurrence.pk}/completions", body, content_type=JSON)
    assert response.status_code == 201, response.content


@pytest.mark.req("REQ-021")
def test_completion_buckets_include_empty_ones(parent_client: Client, family: dict[str, Any]) -> None:
    maya = family["maya"].pk
    done(parent_client, task(parent_client, maya, 8))
    late = task(parent_client, maya, 9)
    done(parent_client, late, completed_at=at(9, 12))  # after due + grace
    parent_client.post(f"/v1/occurrences/{task(parent_client, maya, 9, 'Bins').pk}/skips", {}, content_type=JSON)
    task(parent_client, maya, 7)  # missed
    task(parent_client, maya, 12)  # not due yet
    create_item(parent_client, type="event", title="Lesson", start_at=at(8), assignee_member_ids=[maya])  # REQ-041
    body = parent_client.get(
        "/v1/reports/completion", {"from": "2026-12-01", "to": "2026-12-13", "interval": "week"}
    ).json()
    assert body["timezone"] == "America/Edmonton" and body["item_type"] == "task"
    series = {s["group"]["label"]: s["buckets"] for s in body["series"]}
    assert set(series) == {"Maya", "Sam"}
    assert [b["start"] for b in series["Sam"]] == ["2026-11-30", "2026-12-07"]
    assert series["Sam"][1]["due"] == 0 and series["Sam"][1]["completion_rate"] is None
    week = series["Maya"][1]
    assert (week["due"], week["done"], week["done_on_time"], week["skipped"], week["missed"]) == (4, 2, 1, 1, 1)
    assert week["completion_rate"] == 0.5 and week["on_time_rate"] == 0.25
    by_item = parent_client.get(
        "/v1/reports/completion", {"from": "2026-12-07", "to": "2026-12-13", "interval": "day", "group_by": "item"}
    ).json()  # fmt: skip
    assert sorted(s["group"]["label"] for s in by_item["series"]) == ["Bins", "Dishes", "Dishes", "Dishes"]
    assert len(by_item["series"][0]["buckets"]) == 7


@pytest.mark.req("REQ-021")
def test_member_sees_only_own_and_watched(kid_client: Client, parent_client: Client, family: dict[str, Any]) -> None:
    task(parent_client, family["sam"].pk, 8)
    body = kid_client.get("/v1/reports/completion", {"from": "2026-12-07", "to": "2026-12-13"}).json()
    assert [s["group"]["label"] for s in body["series"]] == ["Maya"]
    other = kid_client.get(
        "/v1/reports/completion", {"from": "2026-12-07", "to": "2026-12-13", "member_id": family["sam"].pk}
    )
    assert other.status_code == 404
    family["sam"].watchers.create(user=family["kid"])
    body = kid_client.get("/v1/reports/completion", {"from": "2026-12-07", "to": "2026-12-13"}).json()
    assert [s["group"]["label"] for s in body["series"]] == ["Maya", "Sam"]


@pytest.mark.req("REQ-021")
def test_bad_ranges_are_422(parent_client: Client) -> None:
    for query in ({"from": "2026-12-10", "to": "2026-12-01"}, {"from": "x", "to": "2026-12-01"},
                  {"from": "2020-01-01", "to": "2026-12-01", "interval": "day"}, {"from": "2026-12-01", "to": "2026-12-02", "interval": "hour"}):  # fmt: skip
        assert parent_client.get("/v1/reports/completion", query).status_code == 422


@pytest.mark.req("REQ-022")
def test_practice_report(parent_client: Client, family: dict[str, Any]) -> None:
    maya = family["maya"].pk
    violin = task(parent_client, maya, 8, "Violin", instrument="violin", target_minutes=30)
    done(parent_client, violin, practice_minutes=25)
    task(parent_client, maya, 9, "Violin", instrument="violin", target_minutes=30)
    body = {"member_id": maya, "instrument": "piano", "started_at": at(9, 16), "duration_minutes": 15}
    assert parent_client.post("/v1/practice-sessions", body, content_type=JSON).status_code == 201
    report = parent_client.get(
        "/v1/reports/practice", {"from": "2026-12-08", "to": "2026-12-09", "interval": "day"}
    ).json()
    maya_series = next(s for s in report["series"] if s["group"]["member_id"] == maya)["buckets"]
    assert maya_series == [
        {"start": "2026-12-08", "minutes": 25, "target_minutes": 30, "sessions": 1},
        {"start": "2026-12-09", "minutes": 15, "target_minutes": 30, "sessions": 1},
    ]
    piano = parent_client.get(
        "/v1/reports/practice", {"from": "2026-12-08", "to": "2026-12-09", "interval": "week", "instrument": "piano"}
    ).json()  # fmt: skip
    assert next(s for s in piano["series"] if s["group"]["member_id"] == maya)["buckets"] == [
        {"start": "2026-12-07", "minutes": 15, "target_minutes": 0, "sessions": 1}
    ]


@pytest.mark.req("REQ-023")
def test_streaks_and_summary(parent_client: Client, family: dict[str, Any]) -> None:
    maya = family["maya"].pk
    set_setting("test_clock_offset_seconds", (NOW - timedelta(days=8) - datetime.now(UTC)).total_seconds())
    item = create_item(
        parent_client, type="task", title="Bed", start_at=at(3), rrule="FREQ=DAILY", assignee_member_ids=[maya]
    )  # fmt: skip
    set_setting("test_clock_offset_seconds", (NOW - datetime.now(UTC)).total_seconds())
    occurrences = Occurrence.objects.filter(item_id=item["id"], scheduled_at__lt=NOW)
    rows = {o.scheduled_at.astimezone(ZONE).day: o for o in occurrences}
    for day in (3, 4, 6, 7, 8, 9, 10):
        if day != 5:
            Occurrence.objects.filter(pk=rows[day].pk).update(status="done", completed_at=rows[day].scheduled_at)
    Occurrence.objects.filter(pk=rows[5].pk).update(status="missed")
    Occurrence.objects.filter(pk=rows[8].pk).update(status="skipped", completed_at=None)
    streaks = parent_client.get("/v1/reports/streaks", {"member_id": maya}).json()["data"]
    assert [(s["item_title"], s["current_streak"], s["best_streak"]) for s in streaks] == [("Bed", 4, 4)]
    assert streaks[0]["last_completed_at"] == at(10)
    summary = parent_client.get("/v1/reports/summary", {"date": "2026-12-10"}).json()
    maya_row = next(m for m in summary["members"] if m["member_id"] == maya)
    assert (
        maya_row["due_today"],
        maya_row["done_today"],
        maya_row["best_current_streak"],
        maya_row["best_streak"],
    ) == (1, 1, 4, 4)
    assert summary["date"] == "2026-12-10"


@pytest.mark.req("REQ-024")
def test_csv_matches_json(parent_client: Client, family: dict[str, Any]) -> None:
    done(parent_client, task(parent_client, family["maya"].pk, 8, "=SUM(A1)"))
    query = {"from": "2026-12-07", "to": "2026-12-13", "interval": "week", "group_by": "item"}
    data = parent_client.get("/v1/reports/completion", query).json()
    for response in (parent_client.get("/v1/reports/completion", query | {"format": "csv"}),
                     parent_client.get("/v1/reports/exports", query | {"report": "completion"})):  # fmt: skip
        assert response.status_code == 200 and response["Content-Type"].startswith("text/csv")
        assert response["Content-Disposition"].startswith('attachment; filename="completion_2026121')
        rows = list(csv.reader(io.StringIO(response.content.decode())))
        assert rows[0] == [
            "item_id",
            "label",
            "start",
            "due",
            "done",
            "done_on_time",
            "skipped",
            "missed",
            "completion_rate",
            "on_time_rate",
        ]
        bucket = data["series"][0]["buckets"][0]
        assert rows[1] == [
            data["series"][0]["group"]["item_id"],
            "'=SUM(A1)",
            bucket["start"],
            "1",
            "1",
            "1",
            "0",
            "0",
            "1.0",
            "1.0",
        ]
    assert parent_client.get("/v1/reports/exports", {"report": "nope"}).status_code == 422
    assert parent_client.get("/v1/reports/summary", {"format": "csv"}).content.decode().startswith("date,member_id")
