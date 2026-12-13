"""Password reset (REQ-006): the same 202 for every identifier; a code only goes to an active account."""

import logging
from typing import Any

from django.db import transaction

from accounts.models import MfaChallenge, TrustedDevice, User
from accounts.services import mfa
from accounts.services.passwords import password_problems
from accounts.services.signin import find_user
from core.clock import now
from core.ids import uuid7
from core.problems import ProblemError
from core.timefmt import utc_stamp

logger = logging.getLogger(__name__)


def start(identifier: str) -> dict[str, Any]:
    """Answer identically whether or not the account exists, so the response reveals nothing."""
    user = find_user(identifier)
    reset_id, expires_at = uuid7(), now() + mfa.CODE_LIFETIME
    destination = user.mfa_destination() if user is not None else None
    if user is not None and user.is_active and destination:
        try:
            challenge = mfa.create_challenge("reset", user.mfa_channel, destination, user=user)
            reset_id, expires_at = challenge.pk, challenge.expires_at
        except ProblemError as exc:
            logger.warning("Password reset code not sent for user %s: %s", user.pk, exc.problem_detail)
    return {"reset_id": reset_id, "expires_at": utc_stamp(expires_at)}


def invalid_password(password: str) -> ProblemError | None:
    problems = password_problems(password)
    if not problems:
        return None
    return ProblemError(
        422, "One or more fields are invalid.", errors=[{"field": "password", "message": text} for text in problems]
    )


def _closed() -> ProblemError:
    return ProblemError(
        410,
        "This code has expired or can no longer be used. Start again.",
        slug="challenge-closed",
        title="Code no longer valid",
    )


def confirm(reset_id: str, code: str, password: str) -> User:
    """Check the new password first (so a weak one does not use up the code), then the code."""
    problem = invalid_password(password)
    if problem is not None:
        raise problem
    known = MfaChallenge.objects.filter(pk=reset_id, purpose="reset").exists()
    if not known:
        raise _closed()
    challenge = mfa.verify(reset_id, code)
    user = challenge.user
    if user is None or not user.is_active:
        raise _closed()
    set_password_everywhere(user, password)
    return user


@transaction.atomic
def set_password_everywhere(user: User, password: str) -> None:
    """A new password ends every session (Django ties sessions to the password hash) and trusted device."""
    user.set_password(password)
    user.save(update_fields=["password", "updated_at"])
    TrustedDevice.objects.filter(user=user).delete()
