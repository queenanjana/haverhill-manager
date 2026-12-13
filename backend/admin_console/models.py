"""Database backups (REQ-028): one row per backup file under BACKUP_DIR."""

from django.db import models

from core.ids import uuid7

BACKUP_STATUSES = [("queued", "Queued"), ("running", "Running"), ("done", "Done"), ("failed", "Failed")]


class Backup(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    file_name = models.CharField(max_length=80, null=True, blank=True)
    size_bytes = models.BigIntegerField(null=True, blank=True)
    status = models.CharField(max_length=8, choices=BACKUP_STATUSES, default="queued")
    trigger = models.CharField(max_length=8, default="manual")  # manual or nightly
    error = models.CharField(max_length=500, null=True, blank=True)
    requested_by = models.CharField(max_length=36, null=True, blank=True)
    created_at = models.DateTimeField()
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "backups"

    def __str__(self) -> str:
        return self.file_name or self.pk
