"""Backups (REQ-028): SQLite online backups to BACKUP_DIR as backup_<compact UTC>.db, nightly at the household's
backup time and on request; files older than 30 days are deleted."""

import logging
import sqlite3
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.db import connection
from scheduling.services.timing import household_zone

from admin_console.models import Backup
from core.clock import now
from core.settings_service import get_setting, set_setting
from core.timefmt import utc_compact

logger = logging.getLogger(__name__)
KEEP = timedelta(days=30)
LAST_NIGHTLY = "last_nightly_backup_on"


def folder() -> Path:
    path = Path(settings.BACKUP_DIR)
    path.mkdir(parents=True, exist_ok=True)
    return path


def request(user_id: str | None, trigger: str = "manual") -> Backup:
    return Backup.objects.create(status="queued", trigger=trigger, requested_by=user_id, created_at=now())


def run(backup_id: str) -> None:
    backup = Backup.objects.filter(pk=backup_id, status="queued").first()
    if backup is None:
        return
    backup.status = "running"
    backup.save(update_fields=["status"])
    name = f"backup_{utc_compact(now())}.db"
    target = folder() / name
    try:
        if connection.in_atomic_block:
            raise sqlite3.OperationalError("A backup cannot run inside a database transaction")
        connection.ensure_connection()
        source = connection.connection
        assert isinstance(source, sqlite3.Connection)
        with sqlite3.connect(target) as copy:
            source.backup(copy)
        copy.close()
        backup.status, backup.file_name, backup.size_bytes = "done", name, target.stat().st_size
    except (OSError, sqlite3.Error) as exc:
        logger.exception("Backup %s failed", backup_id)
        backup.status, backup.error = "failed", str(exc)[:500]
    backup.completed_at = now()
    backup.save()
    prune()


def prune() -> int:
    """Delete backups (files and rows) taken more than 30 days ago."""
    cutoff = now() - KEEP
    removed = 0
    for old in Backup.objects.filter(created_at__lt=cutoff):
        if old.file_name:
            (folder() / old.file_name).unlink(missing_ok=True)
        old.delete()
        removed += 1
    return removed


def nightly_due() -> bool:
    """True once per household day, at or after the configured backup time."""
    local = now().astimezone(household_zone())
    if local.strftime("%H:%M") < str(get_setting("backup_time") or "03:00"):
        return False
    if get_setting(LAST_NIGHTLY) == local.date().isoformat():
        return False
    set_setting(LAST_NIGHTLY, local.date().isoformat())
    return True


def path_of(backup: Backup) -> Path | None:
    if backup.status != "done" or not backup.file_name:
        return None
    path = folder() / backup.file_name
    return path if path.is_file() else None
