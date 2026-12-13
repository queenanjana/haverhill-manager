"""Household time and occurrence timing (REQ-013, REQ-015): rules expand in the household zone, storage is UTC."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from core.settings_service import get_setting
from scheduling.models import Item, Occurrence

REMINDER_ACK_WINDOW = timedelta(minutes=60)


def household_zone() -> ZoneInfo:
    return ZoneInfo(str(get_setting("household_timezone") or "America/Edmonton"))


def local_midnight(day: date) -> datetime:
    return datetime.combine(day, time(0, 0), tzinfo=household_zone()).astimezone(UTC)


def first_start(item: Item) -> tuple[datetime, date | None]:
    """When a one-off item happens: its start time, or the start of its day for all-day items."""
    if item.all_day and item.start_date is not None:
        return local_midnight(item.start_date), item.start_date
    assert item.start_at is not None
    return item.start_at, None


def task_deadline(occurrence: Occurrence) -> datetime:
    """After this a pending task occurrence is missed: its due time (end of day if all-day) plus the grace period."""
    due = occurrence.scheduled_at + (timedelta(days=1) if occurrence.due_date else timedelta(0))
    return due + timedelta(minutes=occurrence.item.grace_minutes)


def reminder_deadline(occurrence: Occurrence) -> datetime:
    """After this an unacknowledged reminder occurrence is expired: its last repeat plus a short window."""
    item = occurrence.item
    repeats = (item.repeat_every_minutes or 0) * (item.repeat_max or 0)
    return occurrence.scheduled_at + timedelta(minutes=repeats) + REMINDER_ACK_WINDOW
