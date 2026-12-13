"""Test any channel (REQ-026): report delivery success or the provider's error, never raise."""

from typing import Any

from accounts.models import User
from core.problems import ProblemError
from notifications.clients.email import send_email
from notifications.clients.errors import DeliveryError
from notifications.clients.sms import send_sms
from notifications.services.content import Message
from notifications.services.deliver import send_on

TITLE = "Haverhill test message"
TEXT = "If you can read this, this channel works."


def send(channel: str, destination: str) -> dict[str, Any]:
    try:
        if channel == "email":
            send_email(destination, TITLE, TEXT)
            ref = ""
        elif channel == "sms":
            ref = send_sms(destination, f"{TITLE}: {TEXT}")
        else:
            user = User.objects.filter(pk=destination).first()
            if user is None:
                raise ProblemError(
                    422, "One or more fields are invalid.",
                    errors=[{"field": "destination", "message": "For ntfy, Telegram and push, give a user ID."}],
                )  # fmt: skip
            ref = send_on(channel, user, Message(TITLE, TEXT, "", False, "reminder"), "")
    except DeliveryError as exc:
        return {"delivered": False, "provider_ref": None, "error": str(exc)}
    return {"delivered": True, "provider_ref": ref or None, "error": None}
