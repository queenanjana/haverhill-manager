"""Scheduling background jobs (Huey)."""

from huey import crontab
from huey.contrib.djhuey import db_periodic_task

from scheduling.services.occurrences import sweep_overdue


@db_periodic_task(crontab(minute="*/5"))  # type: ignore[untyped-decorator]  # huey has no type hints
def mark_missed() -> None:
    """Every 5 minutes: overdue task occurrences become missed; unacknowledged reminders expire (REQ-015, REQ-042)."""
    sweep_overdue()
