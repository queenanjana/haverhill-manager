"""Unit tests for reward points (REQ-038) and the points ledger (REQ-039)."""

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from django.core import mail
from django.test import Client
from rewards.models import PointsEntry, RewardEvaluation
from rewards.services.evaluation import due_periods, evaluate_due
from rewards.services.notices import send_pending
from scheduling.models import Occurrence

from core.settings_service import set_setting
from core.timefmt import utc_stamp
from tests.unit.scheduling.conftest import JSON, create_item

ZONE = ZoneInfo("America/Edmonton")
NOW = datetime(2026, 12, 10, 18, 0, tzinfo=UTC)  # Thursday 10 Dec, 12:00 in Edmonton


def set_now(moment: datetime) -> None:
    set_setting("test_clock_offset_seconds", (moment - datetime.now(UTC)).total_seconds())


@pytest.fixture(autouse=True)
def fixed_clock(db: None) -> None:
    set_now(NOW)


def local(day: int, hour: int = 9, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=ZONE)


def task(c: Client, member_id: str, day: int, title: str = "Dishes", **fields: Any) -> Occurrence:
    fields = {"start_at": utc_stamp(local(day))} | fields
    item = create_item(c, type="task", title=title, assignee_member_ids=[member_id], **fields)
    return Occurrence.objects.get(item_id=item["id"])


def done(c: Client, occurrence: Occurrence, at: datetime | None = None) -> None:
    stamp = utc_stamp(at or occurrence.scheduled_at)
    response = c.post(f"/v1/occurrences/{occurrence.pk}/completions", {"completed_at": stamp}, content_type=JSON)
    assert response.status_code == 201, response.content


def skip(c: Client, occurrence: Occurrence) -> None:
    response = c.post(f"/v1/occurrences/{occurrence.pk}/skips", {}, content_type=JSON)
    assert response.status_code == 201, response.content


def entries(member_id: str, kind: str | None = None) -> list[PointsEntry]:
    rows = PointsEntry.objects.filter(member_id=member_id).order_by("pk")
    return list(rows.filter(kind=kind) if kind else rows)


@pytest.mark.req("REQ-038")
def test_daily_reward_only_when_every_task_was_done_that_day(parent_client: Client, family: dict[str, Any]) -> None:
    maya, sam = family["maya"].pk, family["sam"].pk
    done(parent_client, task(parent_client, maya, 8))
    done(parent_client, task(parent_client, maya, 8, "Bins"))
    done(parent_client, task(parent_client, sam, 8), at=local(9, 8))  # done the next day: no daily reward
    evaluate_due()
    assert [(e.points, e.period_start) for e in entries(maya, "daily_reward")] == [(10, date(2026, 12, 8))]
    assert entries(sam, "daily_reward") == []


@pytest.mark.req("REQ-038")
def test_parent_skip_is_excused_member_skip_is_not(
    parent_client: Client, kid_client: Client, family: dict[str, Any]
) -> None:
    maya, sam = family["maya"].pk, family["sam"].pk
    done(parent_client, task(parent_client, sam, 8))
    skip(parent_client, task(parent_client, sam, 8, "Bins"))
    done(parent_client, task(parent_client, maya, 8))
    skip(kid_client, task(parent_client, maya, 8, "Bins"))
    evaluate_due()
    assert len(entries(sam, "daily_reward")) == 1
    assert entries(maya, "daily_reward") == []


@pytest.mark.req("REQ-038", "REQ-041")
def test_nothing_without_counting_tasks(parent_client: Client, family: dict[str, Any]) -> None:
    maya = family["maya"].pk
    create_item(parent_client, type="event", title="Lesson", start_at=utc_stamp(local(8)), assignee_member_ids=[maya])
    create_item(parent_client, type="reminder", title="Call Sam", start_at=utc_stamp(local(8)),
                assignee_member_ids=[maya])  # fmt: skip
    task(parent_client, maya, 8, counts_for_rewards=False)  # missed, but it does not count
    evaluate_due()
    set_now(local(14, 0, 30))
    evaluate_due()
    assert entries(maya) == []
    assert RewardEvaluation.objects.filter(member_id=maya, period="week", period_start="2026-12-07").exists()


@pytest.mark.req("REQ-038")
def test_week_reward_and_missed_penalty(parent_client: Client, family: dict[str, Any]) -> None:
    maya, sam = family["maya"].pk, family["sam"].pk
    done(parent_client, task(parent_client, maya, 7))
    done(parent_client, task(parent_client, maya, 9), at=local(10, 10))  # late still counts for the week
    done(parent_client, task(parent_client, sam, 7))
    missed = task(parent_client, sam, 8, "Unload dishwasher")
    pending = task(parent_client, sam, 13, "Feed the fish", start_at=utc_stamp(local(13, 23, 30)))  # pending
    set_now(local(14, 0, 10))
    evaluate_due()
    assert entries(maya, "weekly_reward") == []  # not yet 00:20 on Monday
    set_now(local(14, 0, 30))
    evaluate_due()
    assert [e.points for e in entries(maya, "weekly_reward")] == [20]
    assert entries(sam, "weekly_reward") == []
    penalty = entries(sam, "missed_penalty")
    assert [(e.points, e.period_start, e.period_end) for e in penalty] == [(-10, date(2026, 12, 7), date(2026, 12, 13))]
    assert set(penalty[0].occurrence_ids) == {missed.pk, pending.pk}
    assert penalty[0].note == "Missed: Unload dishwasher (Tue), Feed the fish (Sun)"


@pytest.mark.req("REQ-038")
def test_each_period_is_evaluated_once(parent_client: Client, family: dict[str, Any]) -> None:
    maya = family["maya"].pk
    late = task(parent_client, maya, 8)
    evaluate_due()
    done(parent_client, late)  # back-dated to its own time, after the day was evaluated
    set_setting("daily_reward_points", 15)
    evaluate_due()
    assert entries(maya, "daily_reward") == []
    assert RewardEvaluation.objects.filter(member_id=maya, period="day", period_start="2026-12-08").count() == 1


@pytest.mark.req("REQ-038")
def test_due_periods_wait_for_the_morning() -> None:
    before = due_periods(local(14, 0, 10))
    after = due_periods(local(14, 0, 30))
    assert ("day", local(12).date()) in before and ("day", local(13).date()) not in before
    assert ("day", local(13).date()) in after
    assert ("week", local(7).date()) not in before and ("week", local(7).date()) in after
    assert ("week", local(7).date()) in due_periods(local(15, 12))


@pytest.mark.req("REQ-039")
def test_balances_and_manual_entries(parent_client: Client, kid_client: Client, family: dict[str, Any]) -> None:
    maya = family["maya"].pk
    done(parent_client, task(parent_client, maya, 8))
    evaluate_due()
    redeem = {"member_id": maya, "kind": "redemption", "points": -4, "note": "Movie night pick"}
    created = parent_client.post("/v1/points/ledger-entries", redeem, content_type=JSON)
    assert created.status_code == 201, created.content
    assert created.json()["created_by"] == family["parent"].pk
    balances = {row["display_name"]: row for row in parent_client.get("/v1/points/balances").json()["data"]}
    assert balances["Maya"]["balance"] == 6 and balances["Maya"]["week_start"] == "2026-12-07"
    assert (balances["Maya"]["earned_this_week"], balances["Maya"]["lost_this_week"]) == (10, -4)
    assert balances["Sam"]["balance"] == 0
    assert [row["display_name"] for row in kid_client.get("/v1/points/balances").json()["data"]] == ["Maya"]
    history = kid_client.get("/v1/points/ledger-entries").json()["data"]
    assert [row["kind"] for row in history] == ["redemption", "daily_reward"]
    assert kid_client.post("/v1/points/ledger-entries", redeem, content_type=JSON).status_code == 403


@pytest.mark.req("REQ-039")
@pytest.mark.parametrize(
    "change",
    [{"kind": "daily_reward"}, {"points": 5}, {"points": 0, "kind": "adjustment"}, {"note": ""}, {"member_id": "x"}],
)
def test_manual_entries_are_validated(parent_client: Client, family: dict[str, Any], change: dict[str, Any]) -> None:
    body = {"member_id": family["maya"].pk, "kind": "redemption", "points": -5, "note": "Treat"} | change
    response = parent_client.post("/v1/points/ledger-entries", body, content_type=JSON)
    assert response.status_code in (400, 422), response.content
    assert response["Content-Type"] == "application/problem+json"


@pytest.mark.req("REQ-038")
def test_point_values_are_changed_by_parents(parent_client: Client, kid_client: Client) -> None:
    assert kid_client.get("/v1/reward-settings").json() == {
        "daily_reward_points": 10, "weekly_reward_points": 20, "missed_penalty_points": 5
    }  # fmt: skip
    assert kid_client.patch("/v1/reward-settings", {"daily_reward_points": 50}, content_type=JSON).status_code == 403
    changed = parent_client.patch("/v1/reward-settings", {"daily_reward_points": 12}, content_type=JSON)
    assert changed.json()["daily_reward_points"] == 12
    assert parent_client.patch("/v1/reward-settings", {"missed_penalty_points": -1}, content_type=JSON).status_code in (
        400, 422
    )  # fmt: skip


@pytest.mark.req("REQ-039")
def test_members_are_told_why_their_points_changed(
    parent_client: Client, kid_client: Client, family: dict[str, Any]
) -> None:
    maya = family["maya"].pk
    done(parent_client, task(parent_client, maya, 8))
    evaluate_due()
    mail.outbox.clear()
    assert send_pending() == 1
    assert mail.outbox[-1].to == ["maya@example.com"]
    assert "Maya earned 10 points: every task done on Tue 8 Dec." in str(mail.outbox[-1].body)
    assert send_pending() == 0

    quiet = {
        "channels_by_type": {"task": ["email"], "event": ["email"], "reminder": ["email"]},
        "quiet_start": "11:00",
        "quiet_end": "13:00",
    }
    assert kid_client.put("/v1/me/notification-preferences", quiet, content_type=JSON).status_code == 200
    body = {"member_id": maya, "kind": "adjustment", "points": -3, "note": "Left the bikes out"}
    assert parent_client.post("/v1/points/ledger-entries", body, content_type=JSON).status_code == 201
    assert send_pending() == 0  # 12:00 is inside quiet hours
    set_now(NOW + timedelta(hours=1, minutes=5))
    assert send_pending() == 1
    assert "Maya lost 3 points: Left the bikes out." in str(mail.outbox[-1].body)
