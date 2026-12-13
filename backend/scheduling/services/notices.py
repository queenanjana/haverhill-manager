"""REQ-036: tell a kid when a guardian or admin changes or deletes an item the kid created.

Sent at once on the channels the kid chose for that kind of item, or on their sign-in channel when none is set up.
"""

import logging

from django.conf import settings

from accounts.models import User
from core.settings_service import get_setting
from notifications.clients.errors import DeliveryError
from notifications.services.channels import channels_for
from notifications.services.content import Message
from notifications.services.deliver import send_on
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
    household = str(get_setting("household_name"))
    text = f'{_actor_name(actor)} {action} your {KIND[item.type]} "{item.title}" on {household}.'
    link = f"{settings.PUBLIC_BASE_URL}/items/{item.pk}" if action == "changed" else settings.PUBLIC_BASE_URL
    message = Message(title=f"{household}: your {KIND[item.type]} was {action}", text=text, link=link, urgent=False,
                      kind=item.type)  # fmt: skip
    chosen = channels_for(creator, item.type, None)
    if not chosen:
        chosen = ["sms"] if creator.mfa_channel == "sms" and creator.phone_e164 else ["email"]
    for channel in chosen:
        try:
            send_on(channel, creator, message, "")
        except DeliveryError:
            logger.warning("Could not tell user %s on %s that item %s was %s", creator.pk, channel, item.pk, action)
