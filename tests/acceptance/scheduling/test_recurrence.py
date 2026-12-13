"""Acceptance tests for REQ-013 (SPEC-001): one test per acceptance criterion."""

# Change history
# 2026-12-13T12:15:00.000Z SPEC-002 (REQ-013): test bug, the app behaves as documented: c5 moved the clock about 84 days, past the 30-day session limit (REQ-005), and got 401; now signs in again after the jump, and its window ends an hour after the 31st occurrence, since "to" is
#   exclusive and the 30-day wall-clock end fell exactly on it.
#   Approved by: 223433117+queenanjana@users.noreply.github.com (chat, 2026-12-13T12:09:38.000Z).

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest

from tests.acceptance.conftest import (
    Account,
    create_item,
    create_member,
    household_zone,
    in_hours,
    set_clock,
    sign_in,
    stamp,
)

DAY = 24 * 3600


def series(c: httpx.Client, item_id: str, days: float, back: float = 1) -> list[dict[str, object]]:
    params = {"from": in_hours(-back), "to": in_hours(days * 24), "item_id": item_id, "page_size": "200"}
    response = c.get("/v1/occurrences", params=params)
    assert response.status_code == 200, response.text
    rows: list[dict[str, object]] = response.json()["data"]
    return rows


@pytest.mark.req("REQ-013")
@pytest.mark.spec("SPEC-001")
def test_req013_c1_item_saved_without_recurrence(admin_client: httpx.Client) -> None:
    """REQ-013 criterion 1: WHEN an item is saved without a recurrence THE SYSTEM SHALL create exactly one occurrence."""
    member = create_member(admin_client, "Maya")
    for kind in ("task", "event", "reminder"):
        item = create_item(
            admin_client, type=kind, title=kind, start_at=in_hours(2), rrule=None, assignee_member_ids=[member["id"]]
        )
        assert len(series(admin_client, item["id"], 90)) == 1, kind


@pytest.mark.req("REQ-013")
@pytest.mark.spec("SPEC-001")
def test_req013_c2_item_recurrence_frequency_minutely_hourly_daily(base_url: str, admin_client: httpx.Client) -> None:
    """REQ-013 criterion 2: WHEN an item has a recurrence with frequency minutely, hourly, daily, weekly or monthly THE SYSTEM SHALL create occurrences for the next 60 days and extend the window daily."""
    member = create_member(admin_client, "Maya")
    expected = {"FREQ=MINUTELY;INTERVAL=30": (2, 96), "FREQ=HOURLY;INTERVAL=6": (2, 8), "FREQ=DAILY": (60, 60),
                "FREQ=WEEKLY": (60, 9), "FREQ=MONTHLY": (60, 2)}  # fmt: skip
    created = {}
    for rule, (days, at_least) in expected.items():
        item = create_item(
            admin_client, type="reminder", title=rule, start_at=in_hours(0.5), rrule=rule,
            assignee_member_ids=[member["id"]],
        )  # fmt: skip
        assert len(series(admin_client, item["id"], days)) >= at_least, rule
        created[rule] = item
    daily = created["FREQ=DAILY"]
    last = max(str(o["scheduled_at"]) for o in series(admin_client, daily["id"], 70))
    assert datetime.fromisoformat(last) <= datetime.now(UTC) + timedelta(days=60, minutes=1)
    set_clock(base_url, 3 * DAY)  # three days later the window has moved on
    extended = max(str(o["scheduled_at"]) for o in series(admin_client, daily["id"], 70, back=-60))
    assert datetime.fromisoformat(extended) >= datetime.fromisoformat(last) + timedelta(days=2)


@pytest.mark.req("REQ-013")
@pytest.mark.spec("SPEC-001")
def test_req013_c3_minutely_recurrence_interval_under_5_minutes(admin_client: httpx.Client) -> None:
    """REQ-013 criterion 3: WHEN a minutely recurrence has an interval under 5 minutes THE SYSTEM SHALL respond 422."""
    member = create_member(admin_client, "Maya")
    body = {"type": "reminder", "title": "Too often", "start_at": in_hours(1), "assignee_member_ids": [member["id"]]}
    for rule in ("FREQ=MINUTELY", "FREQ=MINUTELY;INTERVAL=4"):
        response = admin_client.post("/v1/items", json=body | {"rrule": rule})
        assert response.status_code == 422, rule
        assert response.headers["content-type"].startswith("application/problem+json")
    assert admin_client.post("/v1/items", json=body | {"rrule": "FREQ=MINUTELY;INTERVAL=5"}).status_code == 201


@pytest.mark.req("REQ-013")
@pytest.mark.spec("SPEC-001")
def test_req013_c4_recurring_item_s_rule_start_changes(admin_client: httpx.Client) -> None:
    """REQ-013 criterion 4: WHEN a recurring item's rule or start changes THE SYSTEM SHALL regenerate future pending occurrences and leave completed, skipped, acknowledged and past ones unchanged."""
    member = create_member(admin_client, "Maya")
    task = create_item(
        admin_client, type="task", title="Dishes", start_at=in_hours(1), rrule="FREQ=DAILY",
        assignee_member_ids=[member["id"]],
    )  # fmt: skip
    reminder = create_item(
        admin_client, type="reminder", title="Water", start_at=in_hours(1), rrule="FREQ=DAILY",
        assignee_member_ids=[member["id"]],
    )  # fmt: skip
    upcoming = sorted(series(admin_client, task["id"], 5), key=lambda o: str(o["scheduled_at"]))
    done, skipped = upcoming[0], upcoming[1]
    assert admin_client.post(f"/v1/occurrences/{done['id']}/completions", json={}).status_code == 201
    assert admin_client.post(f"/v1/occurrences/{skipped['id']}/skips", json={"reason": "Away"}).status_code == 201
    acked = series(admin_client, reminder["id"], 1.5)[0]
    assert admin_client.post(f"/v1/occurrences/{acked['id']}/acknowledgements", json={}).status_code == 201
    new_start = in_hours(4)
    for item in (task, reminder):
        changed = admin_client.patch(
            f"/v1/items/{item['id']}", json={"start_at": new_start, "rrule": "FREQ=WEEKLY"}, headers={"If-Match": '"1"'}
        )
        assert changed.status_code == 200
    rows = series(admin_client, task["id"], 60, back=60)
    by_id = {str(o["id"]): o for o in rows}
    for kept, status in ((done, "done"), (skipped, "skipped")):
        assert (
            by_id[str(kept["id"])]["status"] == status
            and by_id[str(kept["id"])]["scheduled_at"] == kept["scheduled_at"]
        )
    assert str(acked["id"]) in {str(o["id"]) for o in series(admin_client, reminder["id"], 60)}
    future_open = [o for o in rows if o["status"] == "pending" and str(o["scheduled_at"]) > in_hours(0)]
    assert future_open and future_open[0]["scheduled_at"] == new_start
    gaps = {
        datetime.fromisoformat(str(b["scheduled_at"])) - datetime.fromisoformat(str(a["scheduled_at"]))
        for a, b in zip(future_open, future_open[1:], strict=False)
    }
    assert gaps == {timedelta(days=7)}


def next_dst_change(zone: ZoneInfo, after: datetime) -> datetime:
    """The first day after `after` on which `zone` changes its UTC offset."""
    day = after
    while day.astimezone(zone).utcoffset() == after.astimezone(zone).utcoffset():
        day += timedelta(days=1)
    return day


@pytest.mark.req("REQ-013")
@pytest.mark.spec("SPEC-001")
def test_req013_c5_household_time_zone_observes_daylight_saving(
    base_url: str, admin_client: httpx.Client, admin_account: Account
) -> None:
    """REQ-013 criterion 5: WHEN the household time zone observes daylight saving THE SYSTEM SHALL keep occurrences at the same local time."""
    member = create_member(admin_client, "Maya")
    toronto = ZoneInfo("America/Toronto")
    real_now = datetime.now(UTC)
    week_before_change = next_dst_change(toronto, real_now) - timedelta(days=7)
    if week_before_change > real_now:
        set_clock(base_url, (week_before_change - real_now).total_seconds())  # the series must cross a change
        assert sign_in(admin_client, admin_account).status_code == 200  # sessions end after 30 days (REQ-005)
    with household_zone(base_url, "America/Toronto"):
        local_day = max(week_before_change, real_now).astimezone(toronto).date() + timedelta(days=1)
        start = datetime(local_day.year, local_day.month, local_day.day, 7, 0, tzinfo=toronto)
        item = create_item(
            admin_client, type="reminder", title="Breakfast", start_at=stamp(start), rrule="FREQ=DAILY",
            assignee_member_ids=[member["id"]],
        )  # fmt: skip
        params = {
            "from": stamp(start - timedelta(hours=1)),
            "to": stamp(start + timedelta(days=30, hours=1)),  # "to" is exclusive; 31 local days
            "item_id": item["id"],
        }
        rows = admin_client.get("/v1/occurrences", params=params).json()["data"]
        assert len(rows) == 31
        stamps = [datetime.fromisoformat(o["scheduled_at"]) for o in rows]
        assert {at.astimezone(toronto).strftime("%H:%M") for at in stamps} == {"07:00"}
        assert len({at.astimezone(UTC).strftime("%H:%M") for at in stamps}) == 2  # the UTC time moved by an hour
