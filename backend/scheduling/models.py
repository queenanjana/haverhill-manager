"""Items (tasks, calendar events, reminders), who they are assigned to, and their occurrences (REQ-012)."""

from django.conf import settings
from django.db import models
from members.models import Member

from core.ids import uuid7

ITEM_TYPES = [("task", "Task"), ("event", "Calendar event"), ("reminder", "Reminder")]
ASSIGNMENT_MODES = [("each", "Each"), ("any", "Any"), ("rotate", "Rotate")]
OCCURRENCE_STATUSES = [
    ("pending", "Pending"),
    ("done", "Done"),
    ("skipped", "Skipped"),
    ("missed", "Missed"),
    ("scheduled", "Scheduled"),
    ("cancelled", "Cancelled"),
    ("acknowledged", "Acknowledged"),
    ("expired", "Expired"),
]


class Item(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    type = models.CharField(max_length=8, choices=ITEM_TYPES)
    parent_item = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children")
    counts_for_rewards = models.BooleanField(default=False)
    offset_minutes = models.IntegerField(null=True, blank=True)
    channels = models.JSONField(null=True, blank=True)
    repeat_every_minutes = models.PositiveIntegerField(null=True, blank=True)
    repeat_max = models.PositiveIntegerField(null=True, blank=True)
    active_window_start = models.CharField(max_length=5, null=True, blank=True)
    active_window_end = models.CharField(max_length=5, null=True, blank=True)
    title = models.CharField(max_length=200)
    notes = models.TextField(null=True, blank=True)
    location = models.CharField(max_length=200, null=True, blank=True)
    all_day = models.BooleanField(default=False)
    start_at = models.DateTimeField(null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    rrule = models.CharField(max_length=500, null=True, blank=True)
    rrule_until = models.DateTimeField(null=True, blank=True)
    assignment_mode = models.CharField(max_length=6, choices=ASSIGNMENT_MODES, default="each")
    grace_minutes = models.PositiveIntegerField(default=60)
    urgent = models.BooleanField(default=False)
    instrument = models.CharField(max_length=60, null=True, blank=True)
    target_minutes = models.PositiveIntegerField(null=True, blank=True)
    show_on_calendar = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    archived_at = models.DateTimeField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "items"

    def __str__(self) -> str:
        return f"{self.type}: {self.title}"


class ItemAssignee(models.Model):
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="assignees")
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="+")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "item_assignees"
        constraints = (models.UniqueConstraint(fields=["item", "member"], name="item_assignee_unique"),)

    def __str__(self) -> str:
        return f"{self.member_id} on {self.item_id}"


class Occurrence(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="occurrences")
    member = models.ForeignKey(Member, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    scheduled_at = models.DateTimeField()
    # The series slot this occurrence fills, kept when it is moved, so regeneration never refills a moved slot.
    slot_at = models.DateTimeField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=OCCURRENCE_STATUSES)
    parent_occurrence = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="children"
    )
    is_exception = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    completion_recorded_at = models.DateTimeField(null=True, blank=True)
    stopped = models.BooleanField(default=False)  # a linked reminder stopped because its task or event closed
    skip_reason = models.CharField(max_length=500, null=True, blank=True)
    skipped_by = models.ForeignKey(  # REQ-038: a parent's skip is excused, a member's is not
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    note = models.TextField(null=True, blank=True)
    practice_minutes = models.PositiveIntegerField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "occurrences"
        indexes = (
            models.Index(fields=["scheduled_at"]),
            models.Index(fields=["member", "scheduled_at"]),
            models.Index(fields=["item", "status"]),
        )

    def __str__(self) -> str:
        return f"{self.item_id} at {self.scheduled_at}"


class PracticeSession(models.Model):
    """Minutes of music practice (REQ-017): from completing a practice task, or logged on their own."""

    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="+")
    occurrence = models.OneToOneField(
        Occurrence, null=True, blank=True, on_delete=models.CASCADE, related_name="practice_session"
    )
    instrument = models.CharField(max_length=60)
    started_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField()
    notes = models.TextField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "practice_sessions"
        indexes = (models.Index(fields=["member", "started_at"]),)

    def __str__(self) -> str:
        return f"{self.member_id} {self.instrument} {self.duration_minutes} min"
