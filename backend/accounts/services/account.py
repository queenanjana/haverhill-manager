"""Manage my own account (REQ-010): profile, time zone, second-factor channel, verified contact changes, password."""

from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.contrib.auth import update_session_auth_hash
from django.db import transaction
from django.http import HttpRequest

from accounts.models import MfaChallenge, User
from accounts.services import mfa
from accounts.services.identifiers import normalize_email, normalize_phone
from accounts.services.invitations import destination_taken
from accounts.services.resets import invalid_password
from core.problems import ProblemError
from notifications.clients.sms import sms_enabled

CONTACT_FIELDS = {"email": "email", "phone_e164": "sms"}


def _invalid(field: str, message: str) -> ProblemError:
    return ProblemError(422, "One or more fields are invalid.", errors=[{"field": field, "message": message}])


def valid_timezone(name: str | None) -> str | None:
    if name is None or name == "":
        return None
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise _invalid("timezone", "Choose a time zone such as America/Edmonton.") from exc
    return name


def _new_contact(field: str, value: str) -> str:
    normalized = normalize_email(value) if field == "email" else normalize_phone(value)
    if not normalized or (field == "email" and "@" not in normalized):
        raise _invalid(field, "Enter an email address." if field == "email" else "Enter a mobile number.")
    if field == "phone_e164" and not sms_enabled():
        raise _invalid(field, "Text messages are not set up on this server.")
    if destination_taken(CONTACT_FIELDS[field], normalized):
        raise ProblemError(409, "Someone already uses that email address or mobile number.")
    return normalized


def _contact_change(user: User, data: dict[str, Any]) -> tuple[str, str | None] | None:
    """The one contact detail being changed, as (field, new normalized value or None to remove), if any."""
    changes = [field for field in CONTACT_FIELDS if field in data and data[field] != getattr(user, field)]
    if len(changes) > 1:
        raise _invalid(changes[1], "Change one contact detail at a time.")
    if not changes:
        return None
    field = changes[0]
    if data[field] in (None, ""):
        if field == "email" or user.mfa_channel == "sms":
            raise _invalid(field, "You need this to receive sign-in codes.")
        return field, None
    if normalize_email(str(data[field])) == getattr(user, field) or normalize_phone(str(data[field])) == getattr(
        user, field
    ):
        return None
    return field, _new_contact(field, str(data[field]))


def update(user: User, data: dict[str, Any]) -> MfaChallenge | None:
    """Apply simple fields now. A new email or mobile number only takes effect once its code is entered."""
    change = _contact_change(user, data)
    if "display_name" in data:
        user.display_name = data["display_name"].strip() or user.display_name
    if "timezone" in data:
        user.timezone = valid_timezone(data["timezone"])
    if "mfa_channel" in data:
        channel = data["mfa_channel"]
        if channel == "sms" and (not user.phone_e164 or not sms_enabled()):
            raise _invalid("mfa_channel", "Add and verify a mobile number first.")
        if channel == "email" and not user.email:
            raise _invalid("mfa_channel", "Add and verify an email address first.")
        user.mfa_channel = channel
    challenge = None
    if change is not None:
        field, value = change
        if value is None:
            setattr(user, field, None)
        else:
            pending = {"field": field, "value": value}
            challenge = mfa.create_challenge("contact_change", CONTACT_FIELDS[field], value, user=user, pending=pending)
    user.save()
    return challenge


@transaction.atomic
def apply_contact_change(challenge: MfaChallenge) -> None:
    user = challenge.user
    field, value = str(challenge.pending.get("field", "")), str(challenge.pending.get("value", ""))
    if user is None or field not in CONTACT_FIELDS or not value:
        raise ProblemError(410, "This code can no longer be used.", slug="challenge-closed")
    if destination_taken(CONTACT_FIELDS[field], value):
        raise ProblemError(409, "Someone already uses that email address or mobile number.")
    setattr(user, field, value)
    user.save(update_fields=[field, "updated_at"])


def change_password(request: HttpRequest, user: User, current: str, new: str) -> None:
    """REQ-010: needs the current password; ends the user's other sessions but keeps this one."""
    if not user.check_password(current):
        raise _invalid("current_password", "That is not your current password.")
    problem = invalid_password(new)
    if problem is not None:
        raise ProblemError(
            422,
            "One or more fields are invalid.",
            errors=[{"field": "new_password", "message": e["message"]} for e in problem.errors or []],
        )
    user.set_password(new)
    user.save(update_fields=["password", "updated_at"])
    update_session_auth_hash(request, user)
