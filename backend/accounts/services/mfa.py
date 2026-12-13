"""Second-factor challenges (REQ-004): 6-digit codes valid for 10 minutes; 5 wrong codes invalidate one."""

from datetime import timedelta
from typing import Any

from django.db import transaction

from accounts.models import Invitation, MfaChallenge, User
from accounts.services import throttle
from accounts.services.delivery import send_code
from accounts.services.identifiers import mask
from accounts.services.secrets_util import codes_match, hash_code, new_code
from core.clock import now
from core.problems import ProblemError
from core.settings_service import get_setting
from core.timefmt import utc_stamp
from notifications.clients.errors import DeliveryError

CODE_LIFETIME = timedelta(minutes=10)
RESEND_AFTER = timedelta(minutes=1)
MAX_ATTEMPTS = 5


def _subject(user: User | None, invitation: Invitation | None) -> str:
    return f"user:{user.pk}" if user is not None else f"invitation:{invitation.pk if invitation else '-'}"


def _deliver(challenge: MfaChallenge) -> None:
    subject = _subject(challenge.user, challenge.invitation)
    throttle.check_code(subject)
    code = new_code()
    challenge.code_hash = hash_code(challenge.pk, code)
    challenge.last_sent_at = now()
    challenge.expires_at = challenge.last_sent_at + CODE_LIFETIME
    challenge.attempts = 0
    challenge.save()
    try:
        send_code(challenge.channel, challenge.destination, code, challenge.purpose, str(get_setting("household_name")))
    except DeliveryError as exc:
        raise ProblemError(
            503, "The code could not be sent. Try again shortly.", slug="delivery-failed", title="Code not sent"
        ) from exc
    throttle.record_code(subject)


def create_challenge(
    purpose: str,
    channel: str,
    destination: str,
    user: User | None = None,
    invitation: Invitation | None = None,
    pending: dict[str, Any] | None = None,
) -> MfaChallenge:
    current = now()
    challenge = MfaChallenge(
        purpose=purpose,
        channel=channel,
        destination=destination,
        user=user,
        invitation=invitation,
        pending=pending or {},
        code_hash="",
        expires_at=current,
        last_sent_at=current,
    )
    _deliver(challenge)
    return challenge


def resend(challenge: MfaChallenge) -> MfaChallenge:
    _ensure_open(challenge)
    if now() < challenge.last_sent_at + RESEND_AFTER:
        raise ProblemError(
            429,
            "Wait a minute before asking for another code.",
            headers={"Retry-After": str(int(RESEND_AFTER.total_seconds()))},
        )
    _deliver(challenge)
    return challenge


def challenge_body(challenge: MfaChallenge) -> dict[str, str]:
    return {
        "challenge_id": challenge.pk,
        "channel": challenge.channel,
        "destination_hint": mask(challenge.channel, challenge.destination),
        "expires_at": utc_stamp(challenge.expires_at),
        "resend_available_at": utc_stamp(challenge.last_sent_at + RESEND_AFTER),
    }


def _ensure_open(challenge: MfaChallenge) -> None:
    if challenge.consumed_at or challenge.invalidated_at or now() >= challenge.expires_at:
        raise ProblemError(
            410,
            "This code has expired or can no longer be used. Start again.",
            slug="challenge-closed",
            title="Code no longer valid",
        )


def verify(challenge_id: str, code: str) -> MfaChallenge:
    """Consume the challenge if the code is right; count the attempt, and invalidate after 5 wrong codes."""
    with transaction.atomic():
        challenge = MfaChallenge.objects.select_for_update().filter(pk=challenge_id).first()
        if challenge is None:
            raise ProblemError(
                410,
                "This code has expired or can no longer be used. Start again.",
                slug="challenge-closed",
                title="Code no longer valid",
            )
        _ensure_open(challenge)
        if codes_match(challenge.pk, code.strip(), challenge.code_hash):
            challenge.consumed_at = now()
            challenge.save(update_fields=["consumed_at"])
            return challenge
        challenge.attempts += 1
        if challenge.attempts >= MAX_ATTEMPTS:
            challenge.invalidated_at = now()
        challenge.save(update_fields=["attempts", "invalidated_at"])
    raise _WrongCode(MAX_ATTEMPTS - challenge.attempts)


class _WrongCode(ProblemError):
    def __init__(self, remaining: int) -> None:
        detail = "That code is not right." + (" Start again to get a new code." if remaining <= 0 else "")
        super().__init__(
            401, detail, slug="invalid-code", title="Wrong code", extra={"attempts_remaining": max(remaining, 0)}
        )
