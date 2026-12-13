"""Queue reminder deliveries (REQ-018, REQ-019): every minute, reminder occurrences due in the next 2 minutes
(and their repeats) get one `notifications` row per recipient and channel, held past quiet hours when needed.
Rows that are due are handed to `send_notification`.
"""

from collections.abc import Callable
from datetime import datetime, timedelta

from django.db import IntegrityError, transaction
from scheduling.models import Occurrence
from scheduling.services.timing import REMINDER_ACK_WINDOW

from core.clock import now
from notifications.models import Notification
from notifications.services import channels, content, quiet, recipients

LOOKAHEAD = timedelta(minutes=2)
LOOKBACK = timedelta(minutes=10)  # a missed tick still sends, but old reminders are never replayed
MAX_REPEATS = 50


def repeat_times(occurrence: Occurrence) -> list[datetime]:
    """The first send and each repeat: every `repeat_every_minutes`, up to `repeat_max` repeats (or, without a
    maximum, until the reminder expires)."""
    item = occurrence.item
    every = item.repeat_every_minutes
    if not every:
        return [occurrence.scheduled_at]
    count = item.repeat_max if item.repeat_max is not None else int(REMINDER_ACK_WINDOW.total_seconds() // 60 // every)
    return [occurrence.scheduled_at + timedelta(minutes=every * k) for k in range(min(count, MAX_REPEATS) + 1)]


def is_relevant(occurrence: Occurrence) -> bool:
    """Still worth sending: the reminder is open, and its task is pending or its event is not cancelled."""
    if occurrence.status != "pending" or occurrence.stopped or occurrence.item.archived_at is not None:
        return False
    parent = occurrence.parent_occurrence
    while parent is not None:
        if parent.item.type == "task" and parent.status != "pending":
            return False
        if parent.item.type == "event" and parent.status == "cancelled":
            return False
        parent = parent.parent_occurrence
    return True


def _create(occurrence: Occurrence, repeat: int, at: datetime) -> int:
    created = 0
    for user in recipients.recipients(occurrence):
        message = content.reminder_message(occurrence, user)
        send_at = quiet.release_time(user, at, message.urgent)
        for channel in channels.channels_for(user, message.kind, occurrence.item.channels):
            try:
                with transaction.atomic():
                    Notification.objects.create(
                        occurrence=occurrence, user=user, channel=channel, repeat=repeat, send_at=send_at,
                        status="held" if send_at > at else "queued",
                    )  # fmt: skip
                created += 1
            except IntegrityError:
                continue  # already queued on an earlier tick
    return created


def queue_due() -> int:
    current = now()
    horizon = current + LOOKAHEAD
    candidates = Occurrence.objects.filter(
        item__type="reminder", status="pending", stopped=False, scheduled_at__lte=horizon,
        scheduled_at__gte=current - LOOKBACK - timedelta(minutes=MAX_REPEATS * 1440),
    ).select_related("item", "member", "parent_occurrence__item")  # fmt: skip
    created = 0
    for occurrence in candidates:
        times = repeat_times(occurrence)
        if times[-1] < current - LOOKBACK or not is_relevant(occurrence):
            continue
        for repeat, at in enumerate(times):
            if current - LOOKBACK <= at <= horizon:
                created += _create(occurrence, repeat, at)
    return created


def dispatch_due(schedule: Callable[[str, float], None]) -> int:
    """Hand every row due within the lookahead to `schedule(notification_id, delay_seconds)` exactly once."""
    current = now()
    due = Notification.objects.filter(status__in=("queued", "held"), send_at__lte=current + LOOKAHEAD)
    handed = 0
    for row in due:
        claimed = Notification.objects.filter(pk=row.pk, status=row.status).update(status="sending")
        if claimed:
            schedule(row.pk, max(0.0, (row.send_at - current).total_seconds()))
            handed += 1
    stale = Notification.objects.filter(status="sending", send_at__lt=current - timedelta(minutes=15))
    stale.update(status="queued")  # a worker died mid-send: try again
    return handed
