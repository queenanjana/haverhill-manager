"""Backup jobs (REQ-028)."""

from huey import crontab
from huey.contrib.djhuey import db_periodic_task, db_task

from admin_console.services import backups


@db_task()  # type: ignore[untyped-decorator]  # huey has no type hints
def backup_database(backup_id: str) -> None:
    backups.run(backup_id)


@db_periodic_task(crontab(minute="*"))  # type: ignore[untyped-decorator]  # huey has no type hints
def nightly_backup() -> None:
    if backups.nightly_due():
        backups.run(backups.request(None, trigger="nightly").pk)
