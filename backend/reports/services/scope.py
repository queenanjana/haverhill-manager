"""Whose data a report shows (REQ-021): parents see everyone; a `member` sees their own and watched members."""

from django.db.models import QuerySet
from members.models import Member
from members.services.access import visible_member_ids

from accounts.models import User
from core.problems import ProblemError


def members(user: User, member_id: str | None) -> QuerySet[Member]:
    rows = Member.objects.all()
    visible = visible_member_ids(user)
    if visible is not None:
        rows = rows.filter(pk__in=visible)
    if member_id:
        rows = rows.filter(pk=member_id)
        if not rows.exists():
            raise ProblemError(404, "Not found.")
    return rows.order_by("display_name", "pk")
