"""Reward points (REQ-038, REQ-039): the points ledger, and which members' days and weeks have been evaluated."""

from django.conf import settings
from django.db import models
from members.models import Member

from core.ids import uuid7

AUTOMATIC_KINDS = ("daily_reward", "weekly_reward", "missed_penalty")
LEDGER_KINDS = [
    ("daily_reward", "Daily reward"),
    ("weekly_reward", "Weekly reward"),
    ("missed_penalty", "Missed penalty"),
    ("adjustment", "Adjustment"),
    ("redemption", "Redemption"),
]
PERIODS = [("day", "Day"), ("week", "Week")]


class PointsEntry(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(max_length=14, choices=LEDGER_KINDS)
    points = models.IntegerField()
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    occurrence_ids = models.JSONField(default=list)
    note = models.CharField(max_length=500, null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )  # null for automatic entries
    created_at = models.DateTimeField()
    notified_at = models.DateTimeField(null=True, blank=True)  # REQ-039: when the member was told

    class Meta:
        db_table = "points_ledger"
        indexes = (models.Index(fields=["member", "created_at"]), models.Index(fields=["notified_at"]))
        constraints = (
            models.UniqueConstraint(
                fields=["member", "kind", "period_start"],
                condition=models.Q(kind__in=AUTOMATIC_KINDS),
                name="points_automatic_once",
            ),
        )

    def __str__(self) -> str:
        return f"{self.kind} {self.points} for {self.member_id}"


class RewardEvaluation(models.Model):
    """REQ-038: a member's day or week is evaluated once, even when it earned nothing."""

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="+")
    period = models.CharField(max_length=4, choices=PERIODS)
    period_start = models.DateField()
    evaluated_at = models.DateTimeField()

    class Meta:
        db_table = "reward_evaluations"
        constraints = (
            models.UniqueConstraint(fields=["member", "period", "period_start"], name="reward_evaluation_once"),
        )

    def __str__(self) -> str:
        return f"{self.period} {self.period_start} for {self.member_id}"
