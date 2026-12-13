"""Invitations (REQ-002, REQ-003): single-use links sent by email or SMS, valid for 72 hours."""

from typing import Any

from django.db import transaction
from members.models import Member

from accounts.models import Invitation, MfaChallenge, User
from accounts.services.delivery import send_link
from accounts.services.identifiers import mask, normalize_email, normalize_phone
from accounts.services.secrets_util import hash_token, new_token
from accounts.services.setup_links import LINK_LIFETIME, link_url
from core.clock import now
from core.problems import ProblemError
from core.settings_service import get_setting
from core.timefmt import utc_stamp
from notifications.clients.errors import DeliveryError
from notifications.clients.sms import sms_enabled


def _field_error(field: str, message: str) -> ProblemError:
    return ProblemError(422, "One or more fields are invalid.", errors=[{"field": field, "message": message}])


def normalize_destination(channel: str, destination: str) -> str:
    if channel == "sms":
        if not sms_enabled():
            raise _field_error("channel", "Text messages are not set up. Choose email, or set up SMS first.")
        phone = normalize_phone(destination)
        if phone is None:
            raise _field_error("destination", "Enter a mobile number such as +1 403 555 0142.")
        return phone
    email = normalize_email(destination)
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        raise _field_error("destination", "Enter an email address.")
    return email


def destination_taken(channel: str, destination: str) -> bool:
    field = "phone_e164" if channel == "sms" else "email"
    return User.objects.filter(**{field: destination}).exists()


def status_of(invitation: Invitation) -> str:
    if invitation.accepted_at:
        return "accepted"
    if invitation.revoked_at:
        return "revoked"
    return "expired" if now() >= invitation.expires_at else "pending"


def render(invitation: Invitation) -> dict[str, Any]:
    return {
        "id": invitation.pk,
        "channel": invitation.channel,
        "destination_hint": mask(invitation.channel, invitation.destination),
        "role": invitation.role,
        "member_id": invitation.member_id,
        "display_name": invitation.display_name,
        "status": status_of(invitation),
        "invited_by": invitation.invited_by_id,
        "expires_at": utc_stamp(invitation.expires_at),
        "created_at": utc_stamp(invitation.created_at),
    }


def _send(invitation: Invitation, token: str) -> None:
    household = str(get_setting("household_name"))
    url = link_url(token)
    if invitation.channel == "sms":
        text = f"You're invited to {household}. Set up your account within 72 hours: {url}"
    else:
        text = (
            f"Hello {invitation.display_name or 'there'},\n\nYou're invited to join {household}."
            f"\n\nSet up your account here (the link works once and expires in 72 hours):\n{url}"
            "\n\nIf you weren't expecting this, ignore this message."
        )
    try:
        send_link(invitation.channel, invitation.destination, f"You're invited to {household}", text)
    except DeliveryError as exc:
        raise ProblemError(
            503, "The invitation could not be sent. Try again shortly.", slug="delivery-failed", title="Not sent"
        ) from exc


def _issue(invitation: Invitation) -> str:
    token = new_token()
    invitation.token_hash = hash_token(token)
    invitation.expires_at = now() + LINK_LIFETIME
    return token


@transaction.atomic
def create(data: dict[str, Any], invited_by: User) -> Invitation:
    channel = data["channel"]
    destination = normalize_destination(channel, data["destination"])
    if destination_taken(channel, destination):
        raise ProblemError(409, "Someone already uses that email address or mobile number.")
    member_id = data.get("member_id")
    if member_id is not None:
        if not Member.objects.filter(pk=member_id, archived_at__isnull=True).exists():
            raise _field_error("member_id", "Unknown member profile.")
        if User.objects.filter(member_id=member_id).exists():
            raise ProblemError(409, "That member profile already has an account.")
    current = now()
    Invitation.objects.filter(
        kind="invitation", destination=destination, accepted_at__isnull=True, revoked_at__isnull=True
    ).update(revoked_at=current)
    invitation = Invitation(
        channel=channel,
        destination=destination,
        role=data["role"],
        display_name=data.get("display_name") or "",
        member_id=data.get("member_id"),
        invited_by=invited_by,
    )
    token = _issue(invitation)
    invitation.save()
    _send(invitation, token)
    return invitation


def find(invitation_id: str) -> Invitation:
    invitation = Invitation.objects.filter(pk=invitation_id, kind="invitation").first()
    if invitation is None:
        raise ProblemError(404, "Not found.")
    return invitation


def revoke(invitation: Invitation) -> None:
    if invitation.accepted_at:
        raise ProblemError(409, "This invitation has already been accepted.")
    if not invitation.revoked_at:
        invitation.revoked_at = now()
        invitation.save(update_fields=["revoked_at"])


@transaction.atomic
def resend(invitation: Invitation) -> Invitation:
    """A new link with a fresh 72 hours; the previous link stops working because its token hash is replaced."""
    if invitation.accepted_at or invitation.revoked_at:
        raise ProblemError(409, "Only a pending or expired invitation can be sent again.")
    token = _issue(invitation)
    invitation.save(update_fields=["token_hash", "expires_at"])
    _send(invitation, token)
    return invitation


def _unclaimed_member(member_id: str | None) -> Member | None:
    if member_id is None:
        return None
    member = Member.objects.filter(pk=member_id).first()
    return member if member is not None and not User.objects.filter(member=member).exists() else None


@transaction.atomic
def accept_new_person(challenge: MfaChallenge) -> User:
    """REQ-003: a correct code creates the invitee's active account and marks the invitation accepted."""
    invitation = Invitation.objects.select_for_update().filter(pk=challenge.invitation_id).first()
    if invitation is None or invitation.accepted_at or invitation.revoked_at:
        raise ProblemError(410, "This link is no longer valid.", slug="link-gone", title="Link no longer valid")
    if destination_taken(invitation.channel, invitation.destination):
        raise ProblemError(409, "Someone already uses that email address or mobile number.")
    user = User(
        email=invitation.destination if invitation.channel == "email" else None,
        phone_e164=invitation.destination if invitation.channel == "sms" else None,
        display_name=str(challenge.pending.get("display_name") or invitation.display_name or "Family member"),
        role=invitation.role,
        status="active",
        mfa_channel=invitation.channel,
        member=_unclaimed_member(invitation.member_id),
        password=str(challenge.pending.get("password_hash", "")),
    )
    user.save()
    invitation.user = user
    invitation.accepted_at = now()
    invitation.save(update_fields=["user", "accepted_at"])
    return user
