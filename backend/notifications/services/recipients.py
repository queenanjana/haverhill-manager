"""Who hears about an occurrence (REQ-011, REQ-018): the member's own account, or the people who watch a member
without one. Shared (`any`) occurrences go to every assignee."""

from members.models import Member
from scheduling.models import Occurrence

from accounts.models import User


def for_member(member: Member) -> list[User]:
    linked = User.objects.filter(member=member, status="active").first()
    if linked is not None:
        return [linked]
    return list(User.objects.filter(watching__member=member, status="active").distinct())


def recipients(occurrence: Occurrence) -> list[User]:
    if occurrence.member is not None:
        members = [occurrence.member]
    else:
        members = [row.member for row in occurrence.item.assignees.select_related("member")]
    found: dict[str, User] = {}
    for member in members:
        for user in for_member(member):
            found[user.pk] = user
    return list(found.values())
