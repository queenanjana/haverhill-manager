"""What a reminder says: title, local time and a link that opens the occurrence (REQ-018, REQ-033)."""

from dataclasses import dataclass
from zoneinfo import ZoneInfo

from django.conf import settings
from scheduling.models import Occurrence

from accounts.models import User
from core.settings_service import get_setting


@dataclass(frozen=True)
class Message:
    title: str
    text: str
    link: str
    urgent: bool
    kind: str  # the root item's type: task, event or reminder


def root_occurrence(occurrence: Occurrence) -> Occurrence:
    while occurrence.parent_occurrence is not None:
        occurrence = occurrence.parent_occurrence
    return occurrence


def user_zone(user: User) -> ZoneInfo:
    return ZoneInfo(user.timezone or str(get_setting("household_timezone") or "America/Edmonton"))


def reminder_message(occurrence: Occurrence, user: User) -> Message:
    root = root_occurrence(occurrence)
    item = root.item
    when = root.scheduled_at.astimezone(user_zone(user))
    at = when.strftime("%Y-%m-%d") if root.due_date else when.strftime("%a %H:%M")
    verb = {"task": "Due", "event": "Starts"}.get(item.type, "At")
    who = f" ({root.member.display_name})" if root.member is not None else ""
    return Message(
        title=item.title,
        text=f"{verb} {at}{who}",
        link=f"{settings.PUBLIC_BASE_URL}/occurrences/{root.pk}",
        urgent=item.urgent,
        kind=item.type,
    )
