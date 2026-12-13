"""REQ-039: tell a member when they earn or lose points, with the reason.

Sent by the rewards job on the channels the member chose for tasks (or their sign-in channel when none is set up),
outside their quiet hours. Members without an account are told through the people who watch them.
"""

import logging
from datetime import timedelta

from django.conf import settings

from accounts.models import User
from core.clock import now
from core.settings_service import get_setting
from notifications.clients.errors import DeliveryError
from notifications.services.channels import channels_for
from notifications.services.content import Message
from notifications.services.deliver import send_on
from notifications.services.quiet import release_time
from notifications.services.recipients import for_member
from rewards.models import PointsEntry

logger = logging.getLogger(__name__)
STALE_AFTER = timedelta(days=2)


def reason(entry: PointsEntry) -> str:
    if entry.kind == "daily_reward" and entry.period_start:
        return f"every task done on {entry.period_start:%a %-d %b}"
    if entry.kind == "weekly_reward" and entry.period_start:
        return f"every task done in the week of {entry.period_start:%-d %b}"
    if entry.kind == "missed_penalty":
        return (entry.note or "tasks missed last week").replace("Missed:", "missed:", 1)
    return entry.note or ("a redemption" if entry.kind == "redemption" else "an adjustment")


def text(entry: PointsEntry) -> str:
    amount = abs(entry.points)
    unit = "point" if amount == 1 else "points"
    if entry.kind == "redemption":
        return f"{entry.member.display_name} spent {amount} {unit}: {reason(entry)}."
    verb = "earned" if entry.points > 0 else "lost"
    return f"{entry.member.display_name} {verb} {amount} {unit}: {reason(entry)}."


def _channels(user: User) -> list[str]:
    chosen = channels_for(user, "task", None)
    if chosen:
        return chosen
    return ["sms"] if user.mfa_channel == "sms" and user.phone_e164 else ["email"]


def _send(entry: PointsEntry, users: list[User]) -> None:
    household = str(get_setting("household_name"))
    message = Message(title=f"{household}: points", text=text(entry), link=f"{settings.PUBLIC_BASE_URL}/points",
                      urgent=False, kind="task")  # fmt: skip
    for user in users:
        for channel in _channels(user):
            try:
                send_on(channel, user, message, "")
            except DeliveryError:
                logger.warning("Could not tell user %s on %s about points entry %s", user.pk, channel, entry.pk)


def send_pending() -> int:
    """Send points notices that are due; an entry waits while every recipient is in quiet hours."""
    current = now()
    sent = 0
    rows = PointsEntry.objects.filter(notified_at__isnull=True).select_related("member").order_by("pk")
    for entry in rows:
        if current - entry.created_at > STALE_AFTER:
            entry.notified_at = current  # too old to be news; never sent
            entry.save(update_fields=["notified_at"])
            continue
        users = for_member(entry.member)
        if any(release_time(user, current, False) > current for user in users):
            continue
        _send(entry, users)
        entry.notified_at = current
        entry.save(update_fields=["notified_at"])
        sent += 1
    return sent
