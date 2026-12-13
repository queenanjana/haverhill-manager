"""Household settings (key/value) and the worker heartbeat."""

from django.db import models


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
