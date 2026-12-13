"""Helpers for the rewards acceptance tests (REQ-038, REQ-039): household-local days ahead, moving the staging clock
to them, and reading a member's points.

Days are evaluated from 00:15 the next morning and weeks from 00:20 the Monday after, by a job that runs every
minute, so the tests move the clock (test hook) to a moment after the period ends and wait for the job.
"""

import time
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from tests.acceptance.conftest import HOUSEHOLD_ZONE, agenda, create_item, of_item, set_clock, stamp, wait_for

ZONE = ZoneInfo(HOUSEHOLD_ZONE)
JOB_CYCLE = 75.0  # seconds: one run of the every-minute rewards job, with room to spare


def local_today() -> date:
    return datetime.now(ZONE).date()


def next_monday() -> date:
    """The first Monday after today: a whole week that has not started yet."""
    today = local_today()
    return today + timedelta(days=7 - today.weekday())


def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=ZONE)


def move_clock_to(base: str, moment: datetime) -> None:
    set_clock(base, (moment - datetime.now(UTC)).total_seconds())


def future_task(c: httpx.Client, member_id: str, day: date, title: str = "Dishes", **fields: Any) -> dict[str, Any]:
    """A one-off task at 09:00 on a household-local `day` ahead, and its occurrence."""
    item = create_item(c, type="task", title=title, start_at=stamp(at(day, 9)), assignee_member_ids=[member_id],
                       **fields)  # fmt: skip
    rows = of_item(agenda(c, hours_back=1, hours_ahead=24 * 16, item_id=item["id"]), item["id"])
    return rows[0]


def ledger(c: httpx.Client, member_id: str, kind: str | None = None) -> list[dict[str, Any]]:
    response = c.get("/v1/points/ledger-entries", params={"member_id": member_id, "page_size": "200"})
    assert response.status_code == 200, response.text
    rows: list[dict[str, Any]] = response.json()["data"]
    return [row for row in rows if kind is None or row["kind"] == kind]


def wait_for_entry(c: httpx.Client, member_id: str, kind: str, period_start: date) -> dict[str, Any]:
    def found() -> dict[str, Any] | None:
        rows = [r for r in ledger(c, member_id, kind) if r["period_start"] == period_start.isoformat()]
        return rows[0] if rows else None

    entry: dict[str, Any] = wait_for(found, timeout=180)
    return entry


def one_more_cycle() -> None:
    """Let the rewards job run again, so a test can check that something did not happen."""
    time.sleep(JOB_CYCLE)
