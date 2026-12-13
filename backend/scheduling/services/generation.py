"""Materialize occurrences (REQ-012, REQ-040, REQ-041): root items get one occurrence per slot and assignee per
their assignment mode; linked events mirror their task, and linked reminders fire at an offset before their
parent occurrence. Regeneration only replaces future occurrences that are still open; recurring items (REQ-013)
keep 60 days materialized and are extended daily."""

from datetime import date, datetime, timedelta

from django.db import transaction
from members.models import Member

from core.clock import now
from core.settings_service import get_setting, set_setting
from scheduling.models import Item, Occurrence
from scheduling.services import recurrence
from scheduling.services.timing import first_start, household_zone

EXTENDED_KEY = "occurrences_extended_on"

OPEN = ("pending", "scheduled")


def initial_status(item: Item) -> str:
    return "scheduled" if item.type == "event" else "pending"


def slots(item: Item) -> list[tuple[int, datetime, date | None]]:
    """When the root item happens, with each slot's index in the series: one slot for a one-off item, or every
    occurrence up to 60 days ahead for a recurring one (REQ-013)."""
    first, due = first_start(item)
    if not item.rrule:
        return [(0, first, due)]
    spec = {
        "rrule": item.rrule,
        "rrule_until": item.rrule_until,
        "active_window_start": item.active_window_start,
        "active_window_end": item.active_window_end,
    }
    zone = household_zone()
    return [
        (index, at, at.astimezone(zone).date() if due is not None else None)
        for index, at in recurrence.expand(spec, first, now() + recurrence.HORIZON)
    ]


def ordered_assignees(item: Item) -> list[Member]:
    return [row.member for row in item.assignees.select_related("member").order_by("position")]


def members_for_slot(item: Item, assignees: list[Member], index: int) -> list[Member | None]:
    if item.assignment_mode == "any":
        return [None]
    if item.assignment_mode == "rotate":
        return [assignees[index % len(assignees)]] if assignees else []
    return list(assignees)


def active_children(item: Item) -> list[Item]:
    return list(item.children.filter(archived_at__isnull=True))


def child_time(child: Item, parent_at: datetime) -> datetime:
    return parent_at - timedelta(minutes=child.offset_minutes or 0) if child.type == "reminder" else parent_at


def ensure_children(root: Occurrence, children: list[Item]) -> None:
    """Give an open root occurrence one occurrence per active linked item, at the right time."""
    for child in children:
        at = child_time(child, root.scheduled_at)
        existing = Occurrence.objects.filter(item=child, parent_occurrence=root).first()
        if existing is None:
            created = Occurrence.objects.create(
                item=child,
                member=root.member,
                scheduled_at=at,
                due_date=root.due_date,
                status=initial_status(child),
                parent_occurrence=root,
            )
            ensure_children(created, active_children(child))
        elif existing.status in OPEN and existing.scheduled_at != at:
            existing.scheduled_at = at
            existing.save(update_fields=["scheduled_at", "updated_at"])
            ensure_children(existing, active_children(child))
        else:
            ensure_children(existing, active_children(child))


@transaction.atomic
def regenerate(item: Item) -> None:
    """Rebuild a root item's future open occurrences; keep past, closed and individually moved ones."""
    Occurrence.objects.filter(
        item=item, status__in=OPEN, scheduled_at__gt=now(), is_exception=False
    ).delete()  # linked occurrences go with them (cascade)
    extend(item)


@transaction.atomic
def extend(item: Item) -> None:
    """Add any missing occurrences up to the horizon without touching existing ones."""
    current = now()
    if item.archived_at is not None:
        return
    kept = {(occ.member_id, occ.slot_at or occ.scheduled_at) for occ in Occurrence.objects.filter(item=item)}
    kept_members = {member_id for member_id, _ in kept}
    assignees = ordered_assignees(item)
    for index, at, due in slots(item):
        for member in members_for_slot(item, assignees, index):
            member_id = member.pk if member is not None else None
            one_off = item.rrule is None
            if (member_id, at) in kept or (one_off and member_id in kept_members):
                continue
            if at <= current and not one_off:
                continue
            Occurrence.objects.create(
                item=item, member=member, scheduled_at=at, slot_at=at, due_date=due, status=initial_status(item)
            )
    children = active_children(item)
    for root in Occurrence.objects.filter(item=item, status__in=OPEN):
        ensure_children(root, children)


def remove_future(item: Item) -> None:
    """Delete an item's future open occurrences (on archive); past ones stay for history."""
    Occurrence.objects.filter(item=item, status__in=OPEN, scheduled_at__gt=now()).delete()


def recurring_roots() -> list[Item]:
    return list(Item.objects.filter(parent_item__isnull=True, archived_at__isnull=True, rrule__isnull=False))


def extend_all(force: bool = False) -> int:
    """REQ-013: keep 60 days of occurrences for every recurring item; runs once per household day unless forced."""
    today = now().astimezone(household_zone()).date().isoformat()
    if not force and get_setting(EXTENDED_KEY) == today:
        return 0
    roots = recurring_roots()
    for item in roots:
        extend(item)
    set_setting(EXTENDED_KEY, today)
    return len(roots)


def regenerate_all() -> None:
    """After the household time zone changes, rules expand to new local times (REQ-013)."""
    for item in recurring_roots():
        regenerate(item)
    set_setting(EXTENDED_KEY, now().astimezone(household_zone()).date().isoformat())
