"""Item and occurrence visibility and edit rights (REQ-007, REQ-012).

Guardians and admins see and change everything. A `member` sees items and occurrences for their own profile and
the members they watch, may create items only for their own profile, and may change only items they created.
"""

from django.db.models import Q, QuerySet
from members.services.access import is_parent, visible_member_ids

from accounts.models import User
from core.problems import ProblemError
from scheduling.models import Item, Occurrence


def root_of(item: Item) -> Item:
    while item.parent_item is not None:
        item = item.parent_item
    return item


def visible_items(user: User) -> QuerySet[Item]:
    rows = Item.objects.all()
    visible = visible_member_ids(user)
    if visible is None:
        return rows
    return rows.filter(Q(assignees__member_id__in=visible) | Q(created_by=user)).distinct()


def visible_occurrences(user: User) -> QuerySet[Occurrence]:
    rows = Occurrence.objects.select_related("item", "member")
    visible = visible_member_ids(user)
    if visible is None:
        return rows
    return rows.filter(
        Q(member_id__in=visible) | Q(member__isnull=True, item__assignees__member_id__in=visible)
    ).distinct()


def find_item(user: User, item_id: str) -> Item:
    item = visible_items(user).filter(pk=item_id).select_related("parent_item").first()
    if item is None:
        raise ProblemError(404, "Not found.")
    return item


def find_occurrence(user: User, occurrence_id: str) -> Occurrence:
    occurrence = visible_occurrences(user).filter(pk=occurrence_id).first()
    if occurrence is None:
        raise ProblemError(404, "Not found.")
    return occurrence


def can_edit(user: User, item: Item) -> bool:
    return is_parent(user) or root_of(item).created_by_id == user.pk


def require_edit(user: User, item: Item) -> None:
    if not can_edit(user, item):
        raise ProblemError(403, "You can only change items you created.")
