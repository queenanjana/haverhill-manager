"""Sessions (REQ-005): end after 14 idle days or 30 days from the full sign-in; trusted devices (REQ-004)."""

from datetime import datetime, timedelta

from django.conf import settings
from django.contrib.auth import login
from django.http import HttpRequest, HttpResponse

from accounts.models import TrustedDevice, User
from accounts.services.secrets_util import hash_token, new_token
from core import audit
from core.clock import now
from core.settings_service import trusted_device_days
from core.timefmt import parse_utc, utc_stamp

IDLE_LIMIT = timedelta(days=14)
ABSOLUTE_LIMIT = timedelta(days=30)
TRUSTED_COOKIE = "hvh_trusted"
BACKEND = "accounts.backends.UserIdBackend"


def start_session(request: HttpRequest, user: User, full_sign_in_at: datetime) -> None:
    """Sign the user in. `full_sign_in_at` is when they last gave password and code on this device."""
    login(request, user, backend=BACKEND)
    current = now()
    request.session["auth_at"] = utc_stamp(full_sign_in_at)
    request.session["seen_at"] = utc_stamp(current)
    user.last_login_at = current
    user.save(update_fields=["last_login_at", "updated_at"])
    audit.record("auth.sign_in", actor_id=user.pk, target_type="user", target_id=user.pk, ip=audit.address(request))


def session_expires_at(request: HttpRequest) -> datetime | None:
    auth_at, seen_at = request.session.get("auth_at"), request.session.get("seen_at")
    if not auth_at or not seen_at:
        return None
    return min(parse_utc(auth_at) + ABSOLUTE_LIMIT, parse_utc(seen_at) + IDLE_LIMIT)


def session_expired(request: HttpRequest) -> bool:
    expires = session_expires_at(request)
    return expires is None or now() >= expires


def touch(request: HttpRequest) -> None:
    seen_at = request.session.get("seen_at")
    current = now()
    if not seen_at or current - parse_utc(seen_at) > timedelta(minutes=1):
        request.session["seen_at"] = utc_stamp(current)


def trusted_device(request: HttpRequest, user: User) -> TrustedDevice | None:
    """The device's still-valid trust for this user, if any. Trust lasts from the last full sign-in."""
    token = request.COOKIES.get(TRUSTED_COOKIE, "")
    if not token or trusted_device_days() == 0:
        return None
    device = TrustedDevice.objects.filter(token_hash=hash_token(token), user=user).first()
    if device is None or now() >= device.expires_at:
        return None
    return device


def remember_device(request: HttpRequest, response: HttpResponse, user: User) -> None:
    days = trusted_device_days()
    if days == 0:
        return
    token = new_token()
    current = now()
    expires = current + timedelta(days=days)
    TrustedDevice.objects.create(
        user=user,
        token_hash=hash_token(token),
        last_used_at=current,
        expires_at=expires,
        label=request.headers.get("User-Agent", "")[:200],
    )
    response.set_cookie(
        TRUSTED_COOKIE,
        token,
        max_age=days * 86400,
        secure=settings.SESSION_COOKIE_SECURE,
        httponly=True,
        samesite="Lax",
        path="/v1/auth/",
    )


def end_all_sessions(user: User) -> int:
    """REQ-025: sign the user out everywhere (database sessions) and forget their trusted devices."""
    from django.contrib.sessions.models import Session

    ended = 0
    for session in Session.objects.filter(expire_date__gt=now()):
        if str(session.get_decoded().get("_auth_user_id", "")) == str(user.pk):
            session.delete()
            ended += 1
    TrustedDevice.objects.filter(user=user).delete()
    return ended
