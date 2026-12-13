"""REQ-036: tell a kid when a guardian or admin changes or deletes an item the kid created.

Sent on the kid's sign-in channel (email or SMS) for now; SPEC-001-PHASE-05 routes these through notification
preferences and quiet hours like other notifications.
"""

import logging

from accounts.models import User
from accounts.services.delivery import send_link
from core.settings_service import get_setting
from notifications.clients.errors import DeliveryError
from scheduling.models import Item

logger = logging.getLogger(__name__)
KIND = {"task": "task", "event": "calendar event", "reminder": "reminder"}


def _actor_name(actor: User) -> str:
    member = getattr(actor, "member", None)
    return member.display_name if member is not None else "A parent"


def item_changed_by_parent(actor: User, item: Item, action: str) -> None:
    """`action` is "changed" or "deleted". Only items a `member` created, changed by someone else, notify."""
    creator = item.created_by
    if creator is None or creator.pk == actor.pk or creator.role != "member" or creator.status != "active":
        return
    channel = "sms" if creator.mfa_channel == "sms" and creator.phone_e164 else "email"
    destination = creator.phone_e164 if channel == "sms" else creator.email
    if not destination:
        return
    household = str(get_setting("household_name"))
    text = f'{_actor_name(actor)} {action} your {KIND[item.type]} "{item.title}" on {household}.'
    try:
        send_link(channel, destination, f"{household}: your {KIND[item.type]} was {action}", text)
    except DeliveryError:
        logger.warning("Could not tell user %s that item %s was %s", creator.pk, item.pk, action)
