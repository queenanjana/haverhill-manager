"""Email through the configured SMTP relay (Mailpit on staging). Timeout: 15 s (MAILERS OPTIONS)."""

import logging
import smtplib

from django.core.mail import EmailMessage

from notifications.clients.errors import DeliveryError

logger = logging.getLogger(__name__)


def send_email(to: str, subject: str, body: str) -> None:
    try:
        sent = EmailMessage(subject=subject, body=body, to=[to]).send(fail_silently=False)
    except (TimeoutError, smtplib.SMTPException, OSError) as exc:
        logger.warning("Email to %s failed: %s", to.split("@")[-1], type(exc).__name__)
        raise DeliveryError(f"SMTP error: {type(exc).__name__}", retryable=True) from exc
    if sent != 1:
        raise DeliveryError("SMTP relay accepted no message", retryable=True)
    logger.info("Email sent to a recipient at %s", to.split("@")[-1])
