"""Single-use links: the first administrator's password-setup link (REQ-001), previewed and accepted (REQ-003)."""

from datetime import timedelta

from django.conf import settings

from accounts.models import Invitation, User
from accounts.services.secrets_util import hash_token, new_token
from core.clock import now
from core.problems import ProblemError

LINK_LIFETIME = timedelta(hours=72)


def link_url(token: str) -> str:
    return f"{settings.PUBLIC_BASE_URL}/invite/{token}"


def create_setup_link(user: User) -> str:
    """Revoke the user's earlier unused links and issue a new one; returns the URL."""
    current = now()
    Invitation.objects.filter(kind="setup", user=user, accepted_at__isnull=True, revoked_at__isnull=True).update(
        revoked_at=current
    )
    token = new_token()
    channel = "email" if user.email else "sms"
    destination = user.email or user.phone_e164 or ""
    Invitation.objects.create(
        kind="setup",
        channel=channel,
        destination=destination,
        role=user.role,
        display_name=user.display_name,
        token_hash=hash_token(token),
        user=user,
        expires_at=current + LINK_LIFETIME,
    )
    return link_url(token)


def open_link(token: str) -> Invitation:
    """REQ-001: unknown links answer 404; REQ-003: expired, revoked or used ones answer 410."""
    invitation = Invitation.objects.filter(token_hash=hash_token(token)).select_related("user").first()
    if invitation is None:
        raise ProblemError(404, "Not found.")
    if invitation.accepted_at or invitation.revoked_at or now() >= invitation.expires_at:
        raise ProblemError(
            410,
            "This link has expired or has already been used. Ask for a new one.",
            slug="link-gone",
            title="Link no longer valid",
        )
    return invitation
