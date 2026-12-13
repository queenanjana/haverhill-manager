"""Request bodies for /v1/items and /v1/occurrences (unknown fields are rejected)."""

from rest_framework import serializers

from core.serializers import StrictSerializer, UtcDateTimeField

CHANNELS = ["ntfy", "telegram", "email", "sms", "push"]
HHMM = r"^([01]\d|2[0-3]):[0-5]\d$"


class UntilField(serializers.Field[object, object, object, object]):
    """`rrule_until` takes an end date (`2026-12-18`, through that local day) or a UTC timestamp."""

    def to_internal_value(self, data: object) -> object:
        if isinstance(data, str) and len(data) == 10:
            return serializers.DateField().to_internal_value(data)
        return UtcDateTimeField().to_internal_value(data)

    def to_representation(self, value: object) -> object:
        return value


class ReminderSerializer(StrictSerializer):
    offset_minutes = serializers.IntegerField(min_value=0, max_value=60 * 24 * 30, default=0)
    channels = serializers.ListField(child=serializers.ChoiceField(choices=CHANNELS), allow_null=True, default=None)
    repeat_every_minutes = serializers.IntegerField(min_value=1, max_value=1440, allow_null=True, default=None)
    repeat_max = serializers.IntegerField(min_value=1, max_value=50, allow_null=True, default=None)


class ItemSerializer(StrictSerializer):
    type = serializers.ChoiceField(choices=["task", "event", "reminder"])
    title = serializers.CharField(max_length=200)
    notes = serializers.CharField(allow_null=True, allow_blank=True, required=False)
    location = serializers.CharField(max_length=200, allow_null=True, allow_blank=True, required=False)
    all_day = serializers.BooleanField(required=False)
    start_at = UtcDateTimeField(allow_null=True, required=False)
    start_date = serializers.DateField(allow_null=True, required=False)
    duration_minutes = serializers.IntegerField(min_value=1, max_value=60 * 24 * 14, allow_null=True, required=False)
    rrule = serializers.CharField(max_length=500, allow_null=True, allow_blank=True, required=False)
    rrule_until = UntilField(allow_null=True, required=False)
    active_window_start = serializers.RegexField(HHMM, allow_null=True, required=False)
    active_window_end = serializers.RegexField(HHMM, allow_null=True, required=False)
    assignment_mode = serializers.ChoiceField(choices=["each", "any", "rotate"], required=False)
    assignee_member_ids = serializers.ListField(child=serializers.CharField(max_length=36), min_length=1, max_length=20)
    grace_minutes = serializers.IntegerField(min_value=0, max_value=60 * 24 * 7, required=False)
    urgent = serializers.BooleanField(required=False)
    counts_for_rewards = serializers.BooleanField(required=False)
    instrument = serializers.CharField(max_length=60, allow_null=True, allow_blank=True, required=False)
    target_minutes = serializers.IntegerField(min_value=1, max_value=600, allow_null=True, required=False)
    show_on_calendar = serializers.BooleanField(required=False)
    reminders = ReminderSerializer(many=True, required=False)
    channels = serializers.ListField(child=serializers.ChoiceField(choices=CHANNELS), allow_null=True, required=False)
    repeat_every_minutes = serializers.IntegerField(min_value=1, max_value=1440, allow_null=True, required=False)
    repeat_max = serializers.IntegerField(min_value=1, max_value=50, allow_null=True, required=False)
    offset_minutes = serializers.IntegerField(min_value=0, max_value=60 * 24 * 30, allow_null=True, required=False)
    scope = serializers.ChoiceField(choices=["future"], required=False)


class CompletionSerializer(StrictSerializer):
    completed_at = UtcDateTimeField(allow_null=True, required=False)
    note = serializers.CharField(allow_null=True, allow_blank=True, required=False)
    practice_minutes = serializers.IntegerField(min_value=1, max_value=600, allow_null=True, required=False)


class ReasonSerializer(StrictSerializer):
    reason = serializers.CharField(max_length=500, allow_blank=True, required=False)


class AcknowledgementSerializer(StrictSerializer):
    pass


class OccurrencePatchSerializer(StrictSerializer):
    scheduled_at = UtcDateTimeField(required=False)
    note = serializers.CharField(allow_null=True, allow_blank=True, required=False)


class PracticeSessionSerializer(StrictSerializer):
    member_id = serializers.CharField(max_length=36)
    instrument = serializers.CharField(max_length=60, allow_blank=False)
    started_at = UtcDateTimeField()
    duration_minutes = serializers.IntegerField(min_value=1, max_value=600)
    notes = serializers.CharField(max_length=2000, allow_null=True, allow_blank=True, required=False)
