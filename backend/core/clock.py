"""The application's clock. Staging may shift it through /v1/test-hooks/clock; production never does."""

from datetime import UTC, datetime, timedelta

from django.conf import settings

OFFSET_KEY = "test_clock_offset_seconds"


def now() -> datetime:
    current = datetime.now(UTC)
    if not settings.TEST_HOOKS_ENABLED:
        return current
    from core.models import Setting

    row = Setting.objects.filter(key=OFFSET_KEY).first()
    return current + timedelta(seconds=float(row.value)) if row is not None else current
