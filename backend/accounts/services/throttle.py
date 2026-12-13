"""REQ-009: at most 10 failed sign-ins per identifier or address in 15 minutes, and 5 codes per user an hour."""

from datetime import timedelta

from accounts.models import AuthAttempt
from core.clock import now
from core.problems import ProblemError

SIGNIN_WINDOW = timedelta(minutes=15)
SIGNIN_LIMIT = 10
CODE_WINDOW = timedelta(hours=1)
CODE_LIMIT = 5


def _check(kind: str, keys: list[str], window: timedelta, limit: int, detail: str) -> None:
    current = now()
    for key in keys:
        recent = AuthAttempt.objects.filter(kind=kind, key=key, at__gt=current - window).order_by("at")
        if recent.count() >= limit:
            oldest = recent.first()
            wait = window - (current - oldest.at) if oldest is not None else window
            retry = max(1, int(wait.total_seconds()) + 1)
            raise ProblemError(429, detail, headers={"Retry-After": str(retry)})


def _record(kind: str, keys: list[str]) -> None:
    current = now()
    AuthAttempt.objects.bulk_create([AuthAttempt(kind=kind, key=key, at=current) for key in keys])


def signin_keys(identifier: str, address: str) -> list[str]:
    return [f"id:{identifier.strip().lower()}", f"ip:{address}"]


def check_signin(identifier: str, address: str) -> None:
    _check(
        "signin_failure",
        signin_keys(identifier, address),
        SIGNIN_WINDOW,
        SIGNIN_LIMIT,
        "Too many failed sign-ins. Try again later.",
    )


def record_signin_failure(identifier: str, address: str) -> None:
    _record("signin_failure", signin_keys(identifier, address))


def check_code(subject: str) -> None:
    _check("code_sent", [subject], CODE_WINDOW, CODE_LIMIT, "Too many codes requested. Try again later.")


def record_code(subject: str) -> None:
    _record("code_sent", [subject])
