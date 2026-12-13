"""The signed-in user's profile, as returned by sign-in, GET /v1/me and GET /v1/auth/sessions/current."""

from typing import Any

from members.models import MemberWatcher

from accounts.models import User
from core.settings_service import get_setting
from core.timefmt import utc_stamp


def user_profile(user: User) -> dict[str, Any]:
    return {
        "id": user.pk,
        "display_name": user.display_name,
        "email": user.email,
        "phone_e164": user.phone_e164,
        "role": user.role,
        "mfa_channel": user.mfa_channel,
        "timezone": user.timezone,
        "household_timezone": get_setting("household_timezone"),
        "telegram_linked": False,
        "member_id": user.member_id,
        "watched_member_ids": sorted(MemberWatcher.objects.filter(user=user).values_list("member_id", flat=True)),
        "created_at": utc_stamp(user.created_at),
        "last_login_at": utc_stamp(user.last_login_at) if user.last_login_at else None,
    }
