"""Scheduling background jobs (Huey)."""

from huey import crontab
from huey.contrib.djhuey import db_periodic_task

from scheduling.services.generation import extend_all
from scheduling.services.occurrences import sweep_overdue


@db_periodic_task(crontab(minute="*/5"))  # type: ignore[untyped-decorator]  # huey has no type hints
def mark_missed() -> None:
    """Every 5 minutes: overdue task occurrences become missed; unacknowledged reminders expire (REQ-015, REQ-042)."""
    sweep_overdue()


@db_periodic_task(crontab(minute="15"))  # type: ignore[untyped-decorator]  # huey has no type hints
def extend_occurrences() -> None:
    """Hourly check; extends each recurring item's 60-day window once per household day (REQ-013). Hourly
    rather than at 00:15 local because Huey's crontab runs in UTC and the household zone is a setting."""
    extend_all()
