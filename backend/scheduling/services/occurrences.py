"""Act on occurrences (REQ-015, REQ-016, REQ-040, REQ-041, REQ-042): complete, skip, undo, acknowledge, cancel,
reschedule, and the sweep that marks overdue tasks missed and old reminders expired."""

from datetime import datetime, timedelta
from typing import Any

from django.db import transaction

from accounts.models import User
from core.clock import now
from core.problems import ProblemError
from scheduling.models import Occurrence
from scheduling.services import generation, practice
from scheduling.services.access import can_edit, root_of
from scheduling.services.timing import reminder_deadline, task_deadline

UNDO_WINDOW = timedelta(hours=24)
BACKDATE_LIMIT = timedelta(days=7)


def _wrong_kind(kind: str) -> ProblemError:
    return ProblemError(422, f"Only {kind} occurrences can do this.", slug="wrong-item-type", title="Wrong kind")


def _conflict(detail: str) -> ProblemError:
    return ProblemError(409, detail)


def stop_linked_reminders(occurrence: Occurrence) -> None:
    """A closed task or cancelled event stops its reminders for that occurrence."""
    Occurrence.objects.filter(parent_occurrence=occurrence, item__type="reminder", status="pending").update(
        status="expired", stopped=True, updated_at=now()
    )


def restore_linked_reminders(occurrence: Occurrence) -> None:
    Occurrence.objects.filter(
        parent_occurrence=occurrence, item__type="reminder", stopped=True, scheduled_at__gt=now()
    ).update(status="pending", stopped=False, updated_at=now())


@transaction.atomic
def complete(user: User, occurrence: Occurrence, data: dict[str, Any]) -> Occurrence:
    if occurrence.item.type != "task":
        raise _wrong_kind("task")
    if occurrence.status not in ("pending", "missed"):
        raise _conflict(f"This task is already {occurrence.status}.")
    current = now()
    completed_at: datetime = data.get("completed_at") or current
    if completed_at > current + timedelta(minutes=1) or completed_at < current - BACKDATE_LIMIT:
        raise ProblemError(
            422,
            "One or more fields are invalid.",
            errors=[{"field": "completed_at", "message": "Use a time in the last 7 days."}],
        )
    occurrence.status = "done"
    occurrence.completed_at = completed_at
    occurrence.completed_by = user
    occurrence.completion_recorded_at = current
    if "note" in data:
        occurrence.note = data["note"] or None
    if data.get("practice_minutes") is not None:
        occurrence.practice_minutes = data["practice_minutes"]
    occurrence.save()
    practice.record_completion(user, occurrence, data.get("practice_minutes"))
    stop_linked_reminders(occurrence)
    return occurrence


@transaction.atomic
def skip(occurrence: Occurrence, reason: str, user: User | None = None) -> Occurrence:
    if occurrence.item.type != "task":
        raise _wrong_kind("task")
    if occurrence.status not in ("pending", "missed"):
        raise _conflict(f"This task is already {occurrence.status}.")
    occurrence.status = "skipped"
    occurrence.skip_reason = reason or None
    occurrence.skipped_by = user
    occurrence.save()
    stop_linked_reminders(occurrence)
    return occurrence


@transaction.atomic
def undo_completion(occurrence: Occurrence) -> Occurrence:
    if occurrence.item.type != "task" or occurrence.status != "done":
        raise _conflict("This task is not marked done.")
    recorded = occurrence.completion_recorded_at or occurrence.completed_at
    if recorded is None or now() - recorded > UNDO_WINDOW:
        raise _conflict("A completion can only be undone within 24 hours.")
    occurrence.status = "missed" if now() > task_deadline(occurrence) else "pending"
    occurrence.completed_at = occurrence.completed_by = occurrence.completion_recorded_at = None
    occurrence.practice_minutes = None
    occurrence.save()
    practice.forget_completion(occurrence)
    restore_linked_reminders(occurrence)
    return occurrence


def acknowledge(occurrence: Occurrence) -> Occurrence:
    if occurrence.item.type != "reminder":
        raise _wrong_kind("reminder")
    if occurrence.status != "pending":
        raise _conflict(f"This reminder is already {occurrence.status}.")
    occurrence.status = "acknowledged"
    occurrence.save(update_fields=["status", "updated_at"])
    return occurrence


@transaction.atomic
def cancel(user: User, occurrence: Occurrence, reason: str) -> Occurrence:
    item = occurrence.item
    if item.type != "event":
        raise _wrong_kind("calendar event")
    if item.parent_item is not None and item.parent_item.type == "task":
        raise ProblemError(
            409,
            "This calendar entry follows its task. Skip the task instead.",
            slug="owned-by-task",
            extra={"task_id": item.parent_item_id},
        )
    if not can_edit(user, item):
        raise ProblemError(403, "You can only cancel events you created.")
    if occurrence.status != "scheduled":
        raise _conflict(f"This event is already {occurrence.status}.")
    occurrence.status = "cancelled"
    occurrence.skip_reason = reason or None
    occurrence.skipped_by = user
    occurrence.save()
    stop_linked_reminders(occurrence)
    return occurrence


@transaction.atomic
def reschedule(user: User, occurrence: Occurrence, data: dict[str, Any]) -> Occurrence:
    """REQ-016: move one occurrence (and, for a task, its linked event and reminders) without changing the series."""
    if "scheduled_at" in data and data["scheduled_at"] != occurrence.scheduled_at:
        item = occurrence.item
        if item.parent_item is not None:
            raise ProblemError(
                409,
                "This follows its task or event. Move that instead.",
                slug="owned-by-parent",
                extra={"parent_occurrence_id": occurrence.parent_occurrence_id},
            )
        if not can_edit(user, root_of(item)):
            raise ProblemError(403, "You can only move items you created.")
        if occurrence.status not in generation.OPEN:
            raise _conflict(f"This occurrence is already {occurrence.status}.")
        occurrence.scheduled_at = data["scheduled_at"]
        occurrence.is_exception = True
        occurrence.save()
        generation.ensure_children(occurrence, generation.active_children(item))
    if "note" in data:
        occurrence.note = data["note"] or None
        occurrence.save(update_fields=["note", "updated_at"])
    return occurrence


def sweep_overdue() -> int:
    """REQ-015 / REQ-042: pending tasks past due plus grace become missed; reminders past their repeats expire."""
    current = now()
    changed = 0
    tasks = Occurrence.objects.filter(item__type="task", status="pending", scheduled_at__lt=current)
    for occurrence in tasks.select_related("item"):
        if current > task_deadline(occurrence):
            occurrence.status = "missed"
            occurrence.save(update_fields=["status", "updated_at"])
            changed += 1
    reminders = Occurrence.objects.filter(item__type="reminder", status="pending", scheduled_at__lt=current)
    for occurrence in reminders.select_related("item"):
        if current > reminder_deadline(occurrence):
            occurrence.status = "expired"
            occurrence.save(update_fields=["status", "updated_at"])
            changed += 1
    return changed
