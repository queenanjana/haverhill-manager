"""Completion trends (REQ-021): per member or per task, per household-local period. Calendar events and
reminders are never counted (REQ-041). A shared (`any`) task counts for each of its assignees."""

from collections import defaultdict
from datetime import date, datetime
from typing import Any

from members.models import Member
from scheduling.models import Occurrence
from scheduling.services.timing import household_zone, task_deadline

from core.clock import now
from reports.services.periods import Range, bucket_start, invalid

COUNTS = ("due", "done", "done_on_time", "skipped", "missed")


def _rate(part: int, whole: int) -> float | None:
    return round(part / whole, 3) if whole else None


def _tally(occurrence: Occurrence, current: datetime) -> dict[str, int] | None:
    status = occurrence.status
    if status == "pending" and occurrence.scheduled_at > current:
        return None  # not due yet
    completed = occurrence.completed_at
    on_time = status == "done" and completed is not None and completed <= task_deadline(occurrence)
    return {
        "due": 1,
        "done": int(status == "done"),
        "done_on_time": int(on_time),
        "skipped": int(status == "skipped"),
        "missed": int(status == "missed"),
    }


def _bucket(counts: dict[str, int], start: date) -> dict[str, Any]:
    return {
        "start": start.isoformat(),
        **{k: counts.get(k, 0) for k in COUNTS},
        "completion_rate": _rate(counts.get("done", 0), counts.get("due", 0)),
        "on_time_rate": _rate(counts.get("done_on_time", 0), counts.get("due", 0)),
    }


def report(span: Range, members: list[Member], group_by: str, item_id: str | None) -> dict[str, Any]:
    if group_by not in ("member", "item"):
        raise invalid("group_by", "Use member or item.")
    allowed = {m.pk for m in members}
    rows = Occurrence.objects.filter(
        item__type="task", item__parent_item__isnull=True,
        scheduled_at__gte=span.utc_from, scheduled_at__lt=span.utc_to,
    ).select_related("item").prefetch_related("item__assignees")  # fmt: skip
    if item_id:
        rows = rows.filter(item_id=item_id)
    current = now()
    tallies: dict[str, dict[date, dict[str, int]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    labels: dict[str, dict[str, Any]] = {}
    for occurrence in rows:
        counted = _tally(occurrence, current)
        if counted is None:
            continue
        owners = (
            [occurrence.member_id] if occurrence.member_id else [a.member_id for a in occurrence.item.assignees.all()]
        )
        owners = [o for o in owners if o in allowed]
        if not owners:
            continue
        day = occurrence.due_date or span.local_date(occurrence.scheduled_at)
        start = bucket_start(day, span.interval)
        keys = owners if group_by == "member" else [occurrence.item_id]
        if group_by == "item":
            labels[occurrence.item_id] = {"item_id": occurrence.item_id, "label": occurrence.item.title}
        for key in keys:
            for name, value in counted.items():
                tallies[key][start][name] += value
    if group_by == "member":
        groups = [
            ({"member_id": m.pk, "label": m.display_name}, m.pk)
            for m in members
            if not m.archived_at or m.pk in tallies
        ]
    else:
        groups = [(labels[key], key) for key in sorted(labels, key=lambda k: (labels[k]["label"], k))]
    return {
        "from": span.start.isoformat(),
        "to": span.end.isoformat(),
        "interval": span.interval,
        "group_by": group_by,
        "item_type": "task",
        "timezone": str(household_zone()),
        "series": [
            {"group": group, "buckets": [_bucket(tallies[key].get(start, {}), start) for start in span.buckets()]}
            for group, key in groups
        ],
    }
