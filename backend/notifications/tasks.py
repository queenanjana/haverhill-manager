"""Notification jobs (Huey): queue reminders every minute and send each delivery on its own (REQ-018)."""

from huey import crontab
from huey.contrib.djhuey import db_periodic_task, db_task

from notifications.services import deliver, reminders


@db_task()  # type: ignore[untyped-decorator]  # huey has no type hints
def send_notification(notification_id: str) -> None:
    retry_in = deliver.send(notification_id)
    if retry_in is not None:
        send_notification.schedule(args=(notification_id,), delay=retry_in)


def _schedule(notification_id: str, delay: float) -> None:
    send_notification.schedule(args=(notification_id,), delay=delay)


@db_periodic_task(crontab(minute="*"))  # type: ignore[untyped-decorator]  # huey has no type hints
def queue_reminders() -> None:
    """Every minute: reminders due in the next 2 minutes become deliveries, sent on time."""
    reminders.queue_due()
    reminders.dispatch_due(_schedule)
