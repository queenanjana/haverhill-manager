"""Worker heartbeat, read by GET /v1/health (REQ-029, REQ-032)."""

from datetime import UTC, datetime

from huey import crontab
from huey.contrib.djhuey import db_periodic_task, on_startup

from core.models import Heartbeat


def beat() -> None:
    Heartbeat.objects.update_or_create(name="worker", defaults={"beat_at": datetime.now(UTC)})


@db_periodic_task(crontab(minute="*"))  # type: ignore[untyped-decorator]  # huey has no type hints
def worker_heartbeat() -> None:
    beat()


@on_startup()  # type: ignore[untyped-decorator]  # huey has no type hints
def heartbeat_on_startup() -> None:
    beat()
