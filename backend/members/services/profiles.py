"""Create, change and archive member profiles (REQ-011)."""

import re
from typing import Any

from django.db import transaction

from accounts.models import User
from core.clock import now
from core.problems import ProblemError
from core.timefmt import utc_stamp
from members.models import Member, MemberWatcher

COLOUR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _invalid(field: str, message: str) -> ProblemError:
    return ProblemError(422, "One or more fields are invalid.", errors=[{"field": field, "message": message}])


def render(member: Member) -> dict[str, Any]:
    linked = User.objects.filter(member=member).values_list("id", flat=True).first()
    return {
        "id": member.pk,
        "display_name": member.display_name,
        "colour": member.colour,
        "avatar_emoji": member.avatar_emoji or None,
        "birth_date": member.birth_date.isoformat() if member.birth_date else None,
        "linked_user_id": linked,
        "watcher_user_ids": sorted(MemberWatcher.objects.filter(member=member).values_list("user_id", flat=True)),
        "archived_at": utc_stamp(member.archived_at) if member.archived_at else None,
        "created_at": utc_stamp(member.created_at),
    }


def _set_watchers(member: Member, user_ids: list[str]) -> None:
    users = list(User.objects.filter(pk__in=user_ids))
    if len(users) != len(set(user_ids)):
        raise _invalid("watcher_user_ids", "Unknown user.")
    MemberWatcher.objects.filter(member=member).exclude(user__in=users).delete()
    for user in users:
        MemberWatcher.objects.get_or_create(member=member, user=user)


def _set_linked_user(member: Member, user_id: str | None) -> None:
    User.objects.filter(member=member).exclude(pk=user_id).update(member=None)
    if user_id is None:
        return
    user = User.objects.filter(pk=user_id).first()
    if user is None:
        raise _invalid("linked_user_id", "Unknown user.")
    if user.member_id and user.member_id != member.pk:
        raise ProblemError(409, "That account is already linked to another member profile.")
    user.member = member
    user.save(update_fields=["member", "updated_at"])


def _apply(member: Member, data: dict[str, Any]) -> None:
    if "display_name" in data:
        name = str(data["display_name"]).strip()
        if not name:
            raise _invalid("display_name", "Enter a name.")
        member.display_name = name
    if "colour" in data:
        if not COLOUR.match(str(data["colour"])):
            raise _invalid("colour", "Use a colour such as #7C3AED.")
        member.colour = str(data["colour"]).upper()
    if "avatar_emoji" in data:
        member.avatar_emoji = data["avatar_emoji"] or ""
    if "birth_date" in data:
        member.birth_date = data["birth_date"]


@transaction.atomic
def create(data: dict[str, Any]) -> Member:
    member = Member()
    _apply(member, data)
    member.save()
    _set_watchers(member, data.get("watcher_user_ids") or [])
    if data.get("linked_user_id"):
        _set_linked_user(member, data["linked_user_id"])
    return member


@transaction.atomic
def update(member: Member, data: dict[str, Any]) -> Member:
    _apply(member, data)
    member.save()
    if "watcher_user_ids" in data:
        _set_watchers(member, data["watcher_user_ids"] or [])
    if "linked_user_id" in data:
        _set_linked_user(member, data["linked_user_id"])
    return member


def has_history(member: Member) -> bool:
    from scheduling.models import ItemAssignee, Occurrence

    return Occurrence.objects.filter(member=member).exists() or ItemAssignee.objects.filter(member=member).exists()


@transaction.atomic
def delete(member: Member) -> None:
    """A member with history is archived (kept for reports); one without any is removed."""
    if has_history(member):
        if member.archived_at is None:
            member.archived_at = now()
            member.save(update_fields=["archived_at"])
        return
    User.objects.filter(member=member).update(member=None)
    member.delete()
