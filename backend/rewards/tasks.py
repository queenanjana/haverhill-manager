"""Rewards background job (Huey)."""

from huey import crontab
from huey.contrib.djhuey import db_periodic_task

from rewards.services.evaluation import evaluate_due
from rewards.services.notices import send_pending


@db_periodic_task(crontab(minute="*"))  # type: ignore[untyped-decorator]  # huey has no type hints
def rewards() -> None:
    """Every minute: evaluate days and weeks that have ended (REQ-038), then send points notices (REQ-039).
    Every minute rather than at 00:15 and 00:20 local, because Huey's crontab runs in UTC and the household zone
    is a setting; each period is evaluated once."""
    evaluate_due()
    send_pending()
