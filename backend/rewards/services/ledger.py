"""Points balances, history and manual entries (REQ-039)."""

from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from django.db.models import QuerySet, Sum
from members.models import Member
from members.services.access import can_see_member, visible_member_ids
from scheduling.services.timing import household_zone

from accounts.models import User
from core.clock import now
from core.problems import ProblemError
from core.timefmt import utc_stamp
from rewards.models import PointsEntry


def render(entry: PointsEntry) -> dict[str, Any]:
    return {
        "id": entry.pk,
        "member_id": entry.member_id,
        "kind": entry.kind,
        "points": entry.points,
        "period_start": entry.period_start.isoformat() if entry.period_start else None,
        "period_end": entry.period_end.isoformat() if entry.period_end else None,
        "occurrence_ids": entry.occurrence_ids,
        "note": entry.note,
        "created_by": entry.created_by_id,
        "created_at": utc_stamp(entry.created_at),
    }


def _members(user: User) -> QuerySet[Member]:
    rows = Member.objects.filter(archived_at__isnull=True)
    visible = visible_member_ids(user)
    if visible is not None:
        rows = rows.filter(pk__in=visible)
    return rows.order_by("display_name", "pk")


def _local_start(day: date) -> datetime:
    return datetime.combine(day, time(0), tzinfo=household_zone()).astimezone(UTC)


def balances(user: User) -> list[dict[str, Any]]:
    today = now().astimezone(household_zone()).date()
    monday = today - timedelta(days=today.weekday())
    since = _local_start(monday)
    result = []
    for member in _members(user):
        rows = PointsEntry.objects.filter(member=member)
        week = rows.filter(created_at__gte=since)
        result.append({
            "member_id": member.pk,
            "display_name": member.display_name,
            "balance": rows.aggregate(total=Sum("points"))["total"] or 0,
            "week_start": monday.isoformat(),
            "earned_this_week": week.filter(points__gt=0).aggregate(total=Sum("points"))["total"] or 0,
            "lost_this_week": week.filter(points__lt=0).aggregate(total=Sum("points"))["total"] or 0,
        })  # fmt: skip
    return result


def entries(user: User, member_id: str | None, first: date | None, last: date | None) -> QuerySet[PointsEntry]:
    rows = PointsEntry.objects.all()
    visible = visible_member_ids(user)
    if visible is not None:
        rows = rows.filter(member_id__in=visible)
    if member_id:
        rows = rows.filter(member_id=member_id)
    if first:
        rows = rows.filter(created_at__gte=_local_start(first))
    if last:
        rows = rows.filter(created_at__lt=_local_start(last + timedelta(days=1)))
    return rows


def add(user: User, data: dict[str, Any]) -> PointsEntry:
    member = Member.objects.filter(pk=data["member_id"], archived_at__isnull=True).first()
    if member is None or not can_see_member(user, member.pk):
        raise ProblemError(422, "One or more fields are invalid.",
                           errors=[{"field": "member_id", "message": "No such member."}])  # fmt: skip
    return PointsEntry.objects.create(member=member, kind=data["kind"], points=data["points"],
                                      note=data["note"].strip(), created_by=user, created_at=now())  # fmt: skip
