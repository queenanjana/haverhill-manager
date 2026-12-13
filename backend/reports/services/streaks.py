"""Streaks and the daily summary (REQ-023).

A streak counts a member's consecutive done occurrences of one task, oldest to newest; a missed one breaks it,
a skipped one neither adds nor breaks, and pending ones are not judged yet.
"""

from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Any

from members.models import Member
from scheduling.models import Occurrence, PracticeSession
from scheduling.services.timing import household_zone

from core.timefmt import utc_stamp
from reports.services.periods import today


def _owner(occurrence: Occurrence) -> str | None:
    if occurrence.member_id:
        return occurrence.member_id
    by = occurrence.completed_by
    return by.member_id if by is not None else None


def streaks(members: list[Member]) -> list[dict[str, Any]]:
    allowed = {m.pk for m in members}
    rows = (
        Occurrence.objects.filter(
            item__type="task", item__parent_item__isnull=True, status__in=("done", "missed", "skipped")
        )
        .select_related("item", "completed_by")
        .order_by("scheduled_at", "pk")
    )
    runs: dict[tuple[str, str], dict[str, Any]] = {}
    for occurrence in rows:
        owner = _owner(occurrence)
        if owner not in allowed or owner is None:
            continue
        key = (owner, occurrence.item_id)
        run = runs.setdefault(key, {"member_id": owner, "item_id": occurrence.item_id, "item_title": occurrence.item.title,
                                     "current_streak": 0, "best_streak": 0, "last_completed_at": None})  # fmt: skip
        if occurrence.status == "missed":
            run["current_streak"] = 0
        elif occurrence.status == "done":
            run["current_streak"] += 1
            run["best_streak"] = max(run["best_streak"], run["current_streak"])
            if occurrence.completed_at is not None:
                run["last_completed_at"] = utc_stamp(occurrence.completed_at)
    return sorted(runs.values(), key=lambda r: (r["member_id"], r["item_title"], r["item_id"]))


def summary(members: list[Member], day: date | None) -> dict[str, Any]:
    day = day or today()
    zone = household_zone()
    start = datetime.combine(day, time(0, 0), tzinfo=zone)
    end = datetime.combine(day + timedelta(days=1), time(0, 0), tzinfo=zone)
    counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    rows = (
        Occurrence.objects.filter(
            item__type="task", item__parent_item__isnull=True, scheduled_at__gte=start, scheduled_at__lt=end
        )
        .exclude(status="skipped")
        .select_related("item", "completed_by")
        .prefetch_related("item__assignees")
    )
    allowed = {m.pk for m in members}
    for occurrence in rows:
        owners = (
            [occurrence.member_id] if occurrence.member_id else [a.member_id for a in occurrence.item.assignees.all()]
        )
        for owner in owners:
            if owner in allowed:
                counts[owner]["due_today"] += 1
                counts[owner]["done_today"] += int(occurrence.status == "done")
                counts[owner]["missed_today"] += int(occurrence.status == "missed")
    for session in PracticeSession.objects.filter(member_id__in=allowed, started_at__gte=start, started_at__lt=end):
        counts[session.member_id]["practice_minutes_today"] += session.duration_minutes
    best: dict[str, tuple[int, int]] = {}
    for run in streaks(members):
        current, longest = best.get(run["member_id"], (0, 0))
        best[run["member_id"]] = (max(current, run["current_streak"]), max(longest, run["best_streak"]))
    return {
        "date": day.isoformat(),
        "members": [
            {
                "member_id": m.pk,
                "display_name": m.display_name,
                "colour": m.colour,
                "due_today": counts[m.pk]["due_today"],
                "done_today": counts[m.pk]["done_today"],
                "missed_today": counts[m.pk]["missed_today"],
                "practice_minutes_today": counts[m.pk]["practice_minutes_today"],
                "best_current_streak": best.get(m.pk, (0, 0))[0],
                "best_streak": best.get(m.pk, (0, 0))[1],
            }
            for m in members
            if not m.archived_at
        ],
    }
