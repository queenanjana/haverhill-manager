"""Who may see and change which member profiles (REQ-007): guardians and admins see everyone; a `member` sees
their own profile and the members they watch."""

from accounts.models import User
from members.models import MemberWatcher


def is_parent(user: User) -> bool:
    return user.role in ("admin", "guardian")


def visible_member_ids(user: User) -> set[str] | None:
    """None means every member; otherwise the member's own profile plus the ones they watch."""
    if is_parent(user):
        return None
    ids = set(MemberWatcher.objects.filter(user=user).values_list("member_id", flat=True))
    if user.member_id:
        ids.add(user.member_id)
    return ids


def can_see_member(user: User, member_id: str | None) -> bool:
    visible = visible_member_ids(user)
    return visible is None or (member_id is not None and member_id in visible)
