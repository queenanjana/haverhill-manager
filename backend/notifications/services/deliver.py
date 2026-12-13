"""Send one notification row on its channel (REQ-018, REQ-020, REQ-033, REQ-034), retrying up to 3 times with
backoff and recording the provider's error when it finally fails."""

import logging
from datetime import timedelta

from django.conf import settings

from accounts.models import User
from core.clock import now
from notifications.clients import ntfy, telegram, webpush
from notifications.clients.email import send_email
from notifications.clients.errors import DeliveryError
from notifications.clients.sms import send_sms
from notifications.models import Notification, NtfySubscription, PushSubscription, TelegramLink
from notifications.services.content import Message, reminder_message
from notifications.services.reminders import is_relevant

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 4  # the first try and 3 retries
DEFAULT_BACKOFF = (timedelta(seconds=30), timedelta(minutes=2), timedelta(minutes=8))


def backoff() -> tuple[timedelta, ...]:
    """Retry delays; staging shortens them (NOTIFICATION_BACKOFF_SECONDS) so the failure test runs in seconds."""
    raw = settings.NOTIFICATION_BACKOFF_SECONDS
    if not raw:
        return DEFAULT_BACKOFF
    return tuple(timedelta(seconds=float(part)) for part in raw.split(","))


def send_on(channel: str, user: User, message: Message, occurrence_id: str) -> str:
    """Deliver `message` to `user` on one channel; returns the provider's reference."""
    if channel == "email":
        if not user.email:
            raise DeliveryError("No email address")
        send_email(user.email, message.title, f"{message.text}\n\nOpen it: {message.link}")
        return ""
    if channel == "sms":
        if not user.phone_e164:
            raise DeliveryError("No phone number")
        return send_sms(user.phone_e164, f"{message.title}: {message.text} {message.link}")
    if channel == "ntfy":
        refs = []
        for topic in NtfySubscription.objects.filter(user=user):
            if topic.platform == "unifiedpush" and topic.endpoint:
                refs.append(ntfy.push_unifiedpush(topic.endpoint, message.title, message.text, message.link))
            elif topic.platform == "ntfy_app":
                refs.append(ntfy.publish(topic.topic, message.title, message.text, message.link, message.urgent))
        if not refs:
            raise DeliveryError("No ntfy subscription")
        return ",".join(r for r in refs if r)
    if channel == "telegram":
        link = TelegramLink.objects.filter(user=user, chat_id__isnull=False).first()
        if link is None or link.chat_id is None:
            raise DeliveryError("Telegram is not linked")
        buttons = (
            [("Done", f"done:{occurrence_id}"), ("Snooze 10 min", f"snooze:{occurrence_id}")] if occurrence_id else None
        )
        return telegram.send_message(link.chat_id, f"{message.title}\n{message.text}\n{message.link}", buttons)
    if channel == "push":
        sent = 0
        for sub in PushSubscription.objects.filter(user=user):
            try:
                webpush.send(sub.endpoint, sub.p256dh, sub.auth, message.title, message.text, message.link)
                sent += 1
            except webpush.SubscriptionGone:
                logger.info("Push subscription %s is gone; deleting it", sub.pk)
                sub.delete()
        if not sent:
            raise DeliveryError("No working push subscription")
        return ""
    raise DeliveryError(f"Unknown channel {channel}")


def send(notification_id: str) -> float | None:
    """Send one row. Returns the next retry delay in seconds when it should be tried again, else None."""
    row = Notification.objects.select_related("occurrence__item", "user").filter(pk=notification_id).first()
    if row is None or row.status not in ("sending", "queued", "held"):
        return None
    if not is_relevant(row.occurrence):
        row.status = "cancelled"
        row.save(update_fields=["status"])
        return None
    row.attempt += 1
    try:
        ref = send_on(row.channel, row.user, reminder_message(row.occurrence, row.user), row.occurrence_id)
    except DeliveryError as exc:
        row.error = str(exc)[:500]
        if exc.retryable and row.attempt < MAX_ATTEMPTS:
            delays = backoff()
            delay = delays[min(row.attempt - 1, len(delays) - 1)]
            row.status = "sending"
            row.send_at = now() + delay
            row.save(update_fields=["attempt", "error", "status", "send_at"])
            logger.warning("Notification %s attempt %d failed: %s", row.pk, row.attempt, row.error)
            return delay.total_seconds()
        row.status = "failed"
        row.save(update_fields=["attempt", "error", "status"])
        logger.warning("Notification %s failed after %d attempts: %s", row.pk, row.attempt, row.error)
        return None
    row.status, row.sent_at, row.provider_ref, row.error = "sent", now(), ref or None, None
    row.save(update_fields=["attempt", "status", "sent_at", "provider_ref", "error"])
    return None
