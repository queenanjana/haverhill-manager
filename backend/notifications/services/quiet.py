"""Quiet hours (REQ-019): a non-urgent reminder that falls inside them is held until they end."""

from datetime import datetime, time, timedelta

from accounts.models import User
from notifications.models import NotificationPreference
from notifications.services.content import user_zone


def _clock(value: str) -> time:
    hours, minutes = value.split(":")
    return time(int(hours), int(minutes))


def release_time(user: User, at: datetime, urgent: bool) -> datetime:
    """When a reminder due at `at` may be sent to `user`: `at` itself, or the end of their quiet hours."""
    pref = NotificationPreference.objects.filter(user=user).first()
    if urgent or pref is None or not pref.quiet_start or not pref.quiet_end:
        return at
    zone = user_zone(user)
    local = at.astimezone(zone)
    start, end = _clock(pref.quiet_start), _clock(pref.quiet_end)
    now_clock = local.time()
    inside = start <= now_clock < end if start <= end else now_clock >= start or now_clock < end
    if not inside:
        return at
    end_day = local.date() if now_clock < end else local.date() + timedelta(days=1)
    return datetime.combine(end_day, end, tzinfo=zone)
