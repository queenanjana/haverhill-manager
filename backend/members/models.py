"""Family member profiles (REQ-011): anyone who can be assigned things, with or without a sign-in."""

from django.conf import settings
from django.db import models

from core.ids import uuid7


class Member(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    display_name = models.CharField(max_length=80)
    colour = models.CharField(max_length=7)
    avatar_emoji = models.CharField(max_length=16, blank=True, default="")
    birth_date = models.DateField(null=True, blank=True)
    archived_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "members"

    def __str__(self) -> str:
        return self.display_name


class MemberWatcher(models.Model):
    """A user who sees this member's schedule and receives their reminders when the member has no account."""

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="watchers")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="watching")

    class Meta:
        db_table = "member_watchers"
        constraints = (models.UniqueConstraint(fields=["member", "user"], name="member_watcher_unique"),)

    def __str__(self) -> str:
        return f"{self.user_id} watches {self.member_id}"
