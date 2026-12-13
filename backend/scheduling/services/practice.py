"""Music practice (REQ-017): sessions recorded from completed practice tasks or logged on their own."""

from datetime import timedelta
from typing import Any

from django.db.models import QuerySet
from members.models import Member
from members.services.access import can_see_member, is_parent, visible_member_ids

from accounts.models import User
from core.clock import now
from core.problems import ProblemError
from core.timefmt import utc_stamp
from scheduling.models import Occurrence, PracticeSession

FUTURE_SLACK = timedelta(minutes=1)


def _invalid(field: str, message: str) -> ProblemError:
    return ProblemError(422, "One or more fields are invalid.", errors=[{"field": field, "message": message}])


def record_completion(user: User, occurrence: Occurrence, minutes: int | None) -> None:
    """A completed practice task stores its minutes against the member and the task's instrument."""
    root = occurrence.item
    while root.parent_item is not None:
        root = root.parent_item
    if minutes is None or not root.instrument:
        return
    member_id = occurrence.member_id or user.member_id
    if member_id is None:
        member_id = root.assignees.values_list("member_id", flat=True).first()
    if member_id is None:
        return
    assert occurrence.completed_at is not None
    PracticeSession.objects.update_or_create(
        occurrence=occurrence,
        defaults={
            "member_id": member_id,
            "instrument": root.instrument,
            "started_at": occurrence.completed_at - timedelta(minutes=minutes),
            "duration_minutes": minutes,
            "notes": occurrence.note,
            "created_by": user,
        },
    )


def forget_completion(occurrence: Occurrence) -> None:
    PracticeSession.objects.filter(occurrence=occurrence).delete()


def log(user: User, data: dict[str, Any]) -> PracticeSession:
    member = Member.objects.filter(pk=data["member_id"], archived_at__isnull=True).first()
    if member is None or not can_see_member(user, member.pk):
        raise _invalid("member_id", "Choose a family member you can see.")
    if not is_parent(user) and member.pk != user.member_id:
        raise ProblemError(403, "You can only log your own practice.")
    if data["started_at"] > now() + FUTURE_SLACK:
        raise _invalid("started_at", "Practice cannot start in the future.")
    return PracticeSession.objects.create(
        member=member,
        instrument=data["instrument"].strip(),
        started_at=data["started_at"],
        duration_minutes=data["duration_minutes"],
        notes=data.get("notes") or None,
        created_by=user,
    )


def visible_sessions(user: User) -> QuerySet[PracticeSession]:
    rows = PracticeSession.objects.select_related("member")
    visible = visible_member_ids(user)
    return rows if visible is None else rows.filter(member_id__in=visible)


def render(session: PracticeSession) -> dict[str, Any]:
    return {
        "id": session.pk,
        "member": {
            "id": session.member.pk,
            "display_name": session.member.display_name,
            "colour": session.member.colour,
        },
        "occurrence_id": session.occurrence_id,
        "instrument": session.instrument,
        "started_at": utc_stamp(session.started_at),
        "duration_minutes": session.duration_minutes,
        "notes": session.notes,
        "created_by": session.created_by_id,
        "created_at": utc_stamp(session.created_at),
    }
