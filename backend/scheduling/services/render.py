"""JSON shapes for items and occurrences (spec: every documented field present, timestamps in UTC)."""

from typing import Any

from core.clock import now
from core.timefmt import utc_compact, utc_stamp
from scheduling.models import Item, Occurrence
from scheduling.services.timing import household_zone


def _stamp(value: Any) -> str | None:
    return utc_stamp(value) if value is not None else None


def reminder_entry(child: Item) -> dict[str, Any]:
    return {
        "id": child.pk,
        "offset_minutes": child.offset_minutes or 0,
        "channels": child.channels,
        "repeat_every_minutes": child.repeat_every_minutes,
        "repeat_max": child.repeat_max,
    }


def item_etag(item: Item) -> str:
    return f'"{item.version}"'


def render_item(item: Item) -> dict[str, Any]:
    children = list(item.children.filter(archived_at__isnull=True).order_by("pk"))
    event = next((c for c in children if c.type == "event"), None)
    upcoming = (
        item.occurrences.filter(status__in=("pending", "scheduled"), scheduled_at__gte=now())
        .order_by("scheduled_at")
        .values_list("scheduled_at", flat=True)
        .first()
    )
    return {
        "id": item.pk,
        "type": item.type,
        "parent_item_id": item.parent_item_id,
        "linked_event_id": event.pk if event is not None else None,
        "title": item.title,
        "notes": item.notes,
        "location": item.location,
        "all_day": item.all_day,
        "start_at": _stamp(item.start_at),
        "start_date": item.start_date.isoformat() if item.start_date else None,
        "duration_minutes": item.duration_minutes,
        "rrule": item.rrule,
        "rrule_until": _stamp(item.rrule_until),
        "active_window_start": item.active_window_start,
        "active_window_end": item.active_window_end,
        "assignment_mode": item.assignment_mode,
        "assignee_member_ids": list(item.assignees.order_by("position").values_list("member_id", flat=True)),
        "grace_minutes": item.grace_minutes,
        "urgent": item.urgent,
        "counts_for_rewards": item.counts_for_rewards,
        "instrument": item.instrument,
        "target_minutes": item.target_minutes,
        "show_on_calendar": item.show_on_calendar,
        "reminders": [reminder_entry(c) for c in children if c.type == "reminder"],
        "channels": item.channels,
        "repeat_every_minutes": item.repeat_every_minutes,
        "repeat_max": item.repeat_max,
        "offset_minutes": item.offset_minutes,
        "timezone": str(household_zone()),
        "next_occurrence_at": _stamp(upcoming),
        "created_by": item.created_by_id,
        "archived_at": _stamp(item.archived_at),
        "version": item.version,
        "created_at": utc_stamp(item.created_at),
        "updated_at": utc_stamp(item.updated_at),
    }


def occurrence_etag(occurrence: Occurrence) -> str:
    return f'"{utc_compact(occurrence.updated_at)}"'


def render_occurrence(occurrence: Occurrence, can_act: bool) -> dict[str, Any]:
    item = occurrence.item
    member = occurrence.member
    parent = occurrence.parent_occurrence
    return {
        "id": occurrence.pk,
        "item": {
            "id": item.pk,
            "type": item.type,
            "title": item.title,
            "parent_item_id": item.parent_item_id,
            "urgent": item.urgent,
            "counts_for_rewards": item.counts_for_rewards,
            "instrument": item.instrument,
            "target_minutes": item.target_minutes,
        },
        "member": ({"id": member.pk, "display_name": member.display_name, "colour": member.colour} if member else None),
        "scheduled_at": utc_stamp(occurrence.scheduled_at),
        "due_date": occurrence.due_date.isoformat() if occurrence.due_date else None,
        "status": occurrence.status,
        "task_status": parent.status if parent is not None and parent.item.type == "task" else None,
        "parent_occurrence_id": occurrence.parent_occurrence_id,
        "is_exception": occurrence.is_exception,
        "completed_at": _stamp(occurrence.completed_at),
        "completed_by": occurrence.completed_by_id,
        "skip_reason": occurrence.skip_reason,
        "note": occurrence.note,
        "practice_minutes": occurrence.practice_minutes,
        "can_complete": can_act and item.type == "task" and occurrence.status in ("pending", "missed"),
        "can_acknowledge": can_act and item.type == "reminder" and occurrence.status == "pending",
    }
