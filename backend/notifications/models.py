"""Reminder deliveries and each user's channels (REQ-018, REQ-019, REQ-020, REQ-033, REQ-034)."""

from django.conf import settings
from django.db import models

from core.ids import uuid7

CHANNELS = [("ntfy", "ntfy"), ("telegram", "Telegram"), ("email", "Email"), ("sms", "SMS"), ("push", "Browser push")]
STATUSES = [("queued", "Queued"), ("held", "Held"), ("sending", "Sending"), ("sent", "Sent"), ("failed", "Failed"),
            ("cancelled", "Cancelled")]  # fmt: skip


class Notification(models.Model):
    """One delivery of one reminder occurrence (one repeat) to one user on one channel."""

    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    occurrence = models.ForeignKey("scheduling.Occurrence", on_delete=models.CASCADE, related_name="notifications")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    channel = models.CharField(max_length=10, choices=CHANNELS)
    repeat = models.PositiveSmallIntegerField(default=0)  # 0 = first send, 1.. = repeats
    send_at = models.DateTimeField()
    attempt = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=10, choices=STATUSES, default="queued")
    provider_ref = models.CharField(max_length=200, null=True, blank=True)
    error = models.CharField(max_length=500, null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        indexes = (models.Index(fields=["status", "send_at"]),)
        constraints = (
            models.UniqueConstraint(fields=["occurrence", "user", "channel", "repeat"], name="notification_once"),
        )

    def __str__(self) -> str:
        return f"{self.channel} to {self.user_id} for {self.occurrence_id}"


class NotificationPreference(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, primary_key=True, on_delete=models.CASCADE, related_name="+")
    channels_by_type = models.JSONField(default=dict)
    quiet_start = models.CharField(max_length=5, null=True, blank=True)
    quiet_end = models.CharField(max_length=5, null=True, blank=True)

    class Meta:
        db_table = "notification_preferences"

    def __str__(self) -> str:
        return f"preferences of {self.user_id}"


class NtfySubscription(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    topic = models.CharField(max_length=40, unique=True)
    platform = models.CharField(max_length=12, choices=[("ntfy_app", "ntfy app"), ("unifiedpush", "UnifiedPush")])
    endpoint = models.URLField(max_length=500, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ntfy_subscriptions"

    def __str__(self) -> str:
        return f"ntfy {self.platform} for {self.user_id}"


class TelegramLink(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram_link")
    chat_id = models.BigIntegerField(null=True, blank=True, unique=True)
    username = models.CharField(max_length=64, null=True, blank=True)
    link_code_hash = models.CharField(max_length=64, null=True, blank=True)
    link_expires_at = models.DateTimeField(null=True, blank=True)
    linked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "telegram_links"

    def __str__(self) -> str:
        return f"telegram for {self.user_id}"


class PushSubscription(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    endpoint = models.URLField(max_length=1000, unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    platform = models.CharField(max_length=20, default="web")
    user_agent = models.CharField(max_length=300, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "push_subscriptions"

    def __str__(self) -> str:
        return f"push for {self.user_id}"
