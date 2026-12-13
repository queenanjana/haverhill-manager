"""Materialize occurrences (REQ-012, REQ-040, REQ-041): root items get one occurrence per slot and assignee per
their assignment mode; linked events mirror their task, and linked reminders fire at an offset before their
parent occurrence. Regeneration only replaces future occurrences that are still open."""

from datetime import date, datetime, timedelta

from django.db import transaction
from members.models import Member

from core.clock import now
from scheduling.models import Item, Occurrence
from scheduling.services.timing import first_start

OPEN = ("pending", "scheduled")


def initial_status(item: Item) -> str:
    return "scheduled" if item.type == "event" else "pending"


def slots(item: Item) -> list[tuple[datetime, date | None]]:
    """When the root item happens. One-off items have one slot; recurrence (REQ-013) extends this."""
    return [first_start(item)]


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
    current = now()
    Occurrence.objects.filter(
        item=item, status__in=OPEN, scheduled_at__gt=current, is_exception=False
    ).delete()  # linked occurrences go with them (cascade)
    if item.archived_at is not None:
        return
    kept = {(occ.member_id, occ.scheduled_at) for occ in Occurrence.objects.filter(item=item)}
    kept_members = {member_id for member_id, _ in kept}
    assignees = ordered_assignees(item)
    for index, (at, due) in enumerate(slots(item)):
        for member in members_for_slot(item, assignees, index):
            member_id = member.pk if member is not None else None
            one_off = item.rrule is None
            if (member_id, at) in kept or (one_off and member_id in kept_members):
                continue
            if at <= current and not one_off:
                continue
            Occurrence.objects.create(
                item=item, member=member, scheduled_at=at, due_date=due, status=initial_status(item)
            )
    children = active_children(item)
    for root in Occurrence.objects.filter(item=item, status__in=OPEN):
        ensure_children(root, children)


def remove_future(item: Item) -> None:
    """Delete an item's future open occurrences (on archive); past ones stay for history."""
    Occurrence.objects.filter(item=item, status__in=OPEN, scheduled_at__gt=now()).delete()
