"""Household settings (key/value), the worker heartbeat and idempotency records."""

from django.db import models

from core.ids import uuid7


class Setting(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    value = models.JSONField()

    class Meta:
        db_table = "settings"

    def __str__(self) -> str:
        return self.key


class Heartbeat(models.Model):
    name = models.CharField(max_length=32, primary_key=True)
    beat_at = models.DateTimeField()

    class Meta:
        db_table = "heartbeats"

    def __str__(self) -> str:
        return self.name


class IdempotencyRecord(models.Model):
    """The first successful response to a POST sent with an Idempotency-Key, kept for 24 hours."""

    key = models.CharField(max_length=200)
    user_id = models.CharField(max_length=36)
    path = models.CharField(max_length=300)
    status = models.PositiveSmallIntegerField()
    body = models.JSONField(null=True)
    headers = models.JSONField(default=dict)
    created_at = models.DateTimeField()

    class Meta:
        db_table = "idempotency_records"
        constraints = (models.UniqueConstraint(fields=["key", "user_id", "path"], name="idempotency_unique"),)

    def __str__(self) -> str:
        return self.key


class AuditEvent(models.Model):
    """REQ-027: who did what to what, from where, and when. Never holds secrets or codes."""

    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    actor_user_id = models.CharField(max_length=36, null=True, blank=True)
    action = models.CharField(max_length=64)
    target_type = models.CharField(max_length=32, null=True, blank=True)
    target_id = models.CharField(max_length=64, null=True, blank=True)
    ip = models.CharField(max_length=45, null=True, blank=True)
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField()

    class Meta:
        db_table = "audit_events"
        indexes = (models.Index(fields=["created_at"]), models.Index(fields=["action", "created_at"]))

    def __str__(self) -> str:
        return f"{self.action} {self.target_type}:{self.target_id}"
