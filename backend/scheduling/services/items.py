"""Create, change and archive items (REQ-012, REQ-040, REQ-041, REQ-042).

A task owns a linked calendar event (same schedule) and one or more linked reminders; an event may have linked
reminders; a reminder may stand alone. Linked items follow their parent's schedule.
"""

from datetime import date, datetime
from typing import Any

from django.db import transaction
from members.models import Member
from members.services.access import is_parent

from accounts.models import User
from core.clock import now
from core.problems import ProblemError
from scheduling.models import Item, ItemAssignee
from scheduling.services import generation, notices, recurrence
from scheduling.services.access import require_edit

SCHEDULE_FIELDS = ("all_day", "start_at", "start_date", "duration_minutes", "rrule", "rrule_until")
MIRRORED = (*SCHEDULE_FIELDS, "title", "location", "assignment_mode", "show_on_calendar", "active_window_start")
SIMPLE_FIELDS = (
    "title", "notes", "location", "all_day", "start_at", "start_date", "duration_minutes", "rrule", "rrule_until",
    "active_window_start", "active_window_end", "assignment_mode", "grace_minutes", "urgent", "counts_for_rewards",
    "instrument", "target_minutes", "show_on_calendar", "channels", "repeat_every_minutes", "repeat_max",
    "offset_minutes",
)  # fmt: skip
DEFAULT_TASK_REMINDERS = [{"offset_minutes": 0, "channels": None, "repeat_every_minutes": None, "repeat_max": None}]


def invalid(field: str, message: str) -> ProblemError:
    return ProblemError(422, "One or more fields are invalid.", errors=[{"field": field, "message": message}])


def _assignees(user: User, member_ids: list[str]) -> list[Member]:
    unique = list(dict.fromkeys(member_ids))
    members = {m.pk: m for m in Member.objects.filter(pk__in=unique, archived_at__isnull=True)}
    if len(members) != len(unique):
        raise invalid("assignee_member_ids", "Unknown or archived member.")
    if not is_parent(user) and unique != [user.member_id]:
        raise ProblemError(403, "You can only add items for yourself.")
    return [members[member_id] for member_id in unique]


def _check(user: User, item: Item, data: dict[str, Any]) -> None:
    if item.rrule:
        item.rrule = recurrence.validate(item.rrule)
    if bool(item.active_window_start) != bool(item.active_window_end):
        raise invalid("active_window_end", "Give both ends of the active window, or neither.")
    if item.all_day and item.start_date is None:
        raise invalid("start_date", "An all-day item needs a date.")
    if not item.all_day and item.start_at is None and item.parent_item is None:
        raise invalid("start_at", "Choose when it starts.")
    if item.type != "task":
        item.counts_for_rewards = False
    elif data.get("counts_for_rewards") is False and not is_parent(user):
        raise ProblemError(403, "Only a guardian or an administrator can stop a task counting toward rewards.")
    if item.type != "task" and (item.instrument or item.target_minutes):
        raise invalid("instrument", "Only tasks can be practice tasks.")


def _apply(item: Item, data: dict[str, Any]) -> None:
    for field in SIMPLE_FIELDS:
        if field in data:
            value = data[field]
            setattr(item, field, value if value != "" else None)
    if isinstance(data.get("rrule_until"), date) and not isinstance(data["rrule_until"], datetime):
        item.rrule_until = recurrence.until_from_date(data["rrule_until"])


def _set_assignees(item: Item, members: list[Member]) -> None:
    ItemAssignee.objects.filter(item=item).delete()
    ItemAssignee.objects.bulk_create(
        [ItemAssignee(item=item, member=member, position=index) for index, member in enumerate(members)]
    )


def _mirror(child: Item, parent: Item, members: list[Member]) -> None:
    for field in MIRRORED:
        setattr(child, field, getattr(parent, field))
    child.save()
    _set_assignees(child, members)


def _add_reminders(parent: Item, reminders: list[dict[str, Any]], members: list[Member], user: User) -> None:
    for entry in reminders:
        child = Item(type="reminder", parent_item=parent, created_by=user, counts_for_rewards=False)
        _mirror(child, parent, members)
        child.offset_minutes = entry.get("offset_minutes") or 0
        child.channels = entry.get("channels")
        child.repeat_every_minutes = entry.get("repeat_every_minutes")
        child.repeat_max = entry.get("repeat_max")
        child.save()


def _replace_reminders(parent: Item, reminders: list[dict[str, Any]], members: list[Member], user: User) -> None:
    for old in parent.children.filter(type="reminder", archived_at__isnull=True):
        old.archived_at = now()
        old.save(update_fields=["archived_at", "updated_at"])
        generation.remove_future(old)
    _add_reminders(parent, reminders, members, user)


@transaction.atomic
def create(user: User, data: dict[str, Any]) -> Item:
    for field in ("start_at",):
        if field not in data and not data.get("all_day"):
            raise invalid(field, "Choose when it starts.")
    members = _assignees(user, data["assignee_member_ids"])
    item = Item(type=data["type"], created_by=user, counts_for_rewards=data["type"] == "task")
    _apply(item, data)
    _check(user, item, data)
    item.save()
    _set_assignees(item, members)
    if item.type == "task":
        event = Item(type="event", parent_item=item, created_by=user, counts_for_rewards=False)
        _mirror(event, item, members)
        _add_reminders(item, data.get("reminders", DEFAULT_TASK_REMINDERS), members, user)
    elif item.type == "event":
        _add_reminders(item, data.get("reminders", []), members, user)
    generation.regenerate(item)
    return item


def _linked_event_retimed(item: Item, data: dict[str, Any]) -> bool:
    changed = [f for f in (*SCHEDULE_FIELDS, "assignment_mode") if f in data and data[f] != getattr(item, f)]
    if "assignee_member_ids" in data:
        current = list(item.assignees.order_by("position").values_list("member_id", flat=True))
        changed += ["assignee_member_ids"] if current != list(dict.fromkeys(data["assignee_member_ids"])) else []
    return bool(changed)


@transaction.atomic
def update(user: User, item: Item, data: dict[str, Any], if_match: str | None) -> Item:
    require_edit(user, item)
    if if_match is None:
        raise ProblemError(428, "Send If-Match with the item's ETag.", title="Precondition required")
    if if_match.strip().removeprefix("W/").strip('"') != str(item.version):
        raise ProblemError(412, "This item changed since you loaded it. Reload and try again.")
    parent = item.parent_item
    if parent is not None and parent.type == "task" and _linked_event_retimed(item, data):
        raise ProblemError(
            409,
            "This calendar entry follows its task. Change the task's schedule instead.",
            slug="owned-by-task",
            title="Change the task instead",
            extra={"task_id": parent.pk},
        )
    if parent is not None and "assignee_member_ids" in data:
        raise invalid("assignee_member_ids", "Linked items follow their parent's assignees.")
    members = (
        _assignees(user, data["assignee_member_ids"])
        if "assignee_member_ids" in data
        else [a.member for a in item.assignees.select_related("member").order_by("position")]
    )
    _apply(item, data)
    _check(user, item, data)
    item.version += 1
    item.save()
    if parent is None:
        _set_assignees(item, members)
        for child in item.children.filter(archived_at__isnull=True):
            if child.type == "event":
                _mirror(child, item, members)
            else:
                _set_assignees(child, members)
        if "reminders" in data and item.type in ("task", "event"):
            _replace_reminders(item, data["reminders"], members, user)
        generation.regenerate(item)
    else:
        generation.regenerate(root_item(item))
    root = root_item(item)
    transaction.on_commit(lambda: notices.item_changed_by_parent(user, root, "changed"))
    return item


def root_item(item: Item) -> Item:
    while item.parent_item is not None:
        item = item.parent_item
    return item


@transaction.atomic
def archive(user: User, item: Item) -> None:
    """REQ-012: archive the item and its linked items; future occurrences go, past ones stay."""
    require_edit(user, item)
    root = root_item(item)
    transaction.on_commit(lambda: notices.item_changed_by_parent(user, root, "deleted" if root is item else "changed"))
    stamp = now()
    pending = [item]
    while pending:
        current = pending.pop()
        if current.archived_at is None:
            current.archived_at = stamp
            current.version += 1
            current.save(update_fields=["archived_at", "version", "updated_at"])
        generation.remove_future(current)
        pending.extend(current.children.all())
