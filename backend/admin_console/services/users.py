"""Manage users (REQ-025): roles, disabling (which signs the user out everywhere) and second-factor resets.
The last active administrator can never be demoted or disabled."""

from typing import Any

from django.db import transaction
from django.http import HttpRequest

from accounts.models import TrustedDevice, User
from accounts.services.sessions import end_all_sessions
from core import audit
from core.problems import ProblemError
from core.timefmt import utc_stamp


def render(user: User) -> dict[str, Any]:
    return {
        "id": user.pk,
        "display_name": user.display_name,
        "email": user.email,
        "phone_e164": user.phone_e164,
        "role": user.role,
        "status": user.status,
        "mfa_channel": user.mfa_channel,
        "member_id": user.member_id,
        "last_login_at": utc_stamp(user.last_login_at) if user.last_login_at else None,
        "created_at": utc_stamp(user.created_at),
    }


def find(user_id: str) -> User:
    user = User.objects.filter(pk=user_id).first()
    if user is None:
        raise ProblemError(404, "Not found.")
    return user


def _keeps_an_admin(user: User, role: str, status: str) -> bool:
    if user.role != "admin" or user.status != "active" or (role == "admin" and status == "active"):
        return True
    return User.objects.filter(role="admin", status="active").exclude(pk=user.pk).exists()


@transaction.atomic
def update(actor: User, user: User, data: dict[str, Any], request: HttpRequest) -> User:
    role = data.get("role", user.role)
    status = data.get("status", user.status)
    if status == "pending" and user.status != "pending":
        raise ProblemError(
            422, "One or more fields are invalid.", errors=[{"field": "status", "message": "Use active or disabled."}]
        )
    if not _keeps_an_admin(user, role, status):
        raise ProblemError(
            409, "The household needs at least one active administrator.", slug="last-admin", title="Last administrator"
        )
    ip = audit.address(request)
    if role != user.role:
        audit.record("user.role_changed", actor_id=actor.pk, target_type="user", target_id=user.pk, ip=ip,
                     old=user.role, new=role)  # fmt: skip
        user.role = role
    if status != user.status:
        audit.record(f"user.{'disabled' if status == 'disabled' else 'enabled'}", actor_id=actor.pk,
                     target_type="user", target_id=user.pk, ip=ip)  # fmt: skip
        user.status = status
    if data.get("reset_mfa"):
        TrustedDevice.objects.filter(user=user).delete()
        user.mfa_channel = "email" if user.email else "sms"
        audit.record("user.mfa_reset", actor_id=actor.pk, target_type="user", target_id=user.pk, ip=ip)
    user.save()
    if user.status == "disabled":
        end_all_sessions(user)
    return user


def end_sessions(actor: User, user: User, request: HttpRequest) -> None:
    end_all_sessions(user)
    audit.record(
        "user.sessions_ended", actor_id=actor.pk, target_type="user", target_id=user.pk, ip=audit.address(request)
    )
