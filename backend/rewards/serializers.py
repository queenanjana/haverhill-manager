from typing import Any

from rest_framework import serializers

from core.serializers import StrictSerializer

MAX_POINTS = 100_000


class EntrySerializer(StrictSerializer):
    member_id = serializers.CharField(max_length=36)
    kind = serializers.CharField()
    points = serializers.IntegerField(min_value=-MAX_POINTS, max_value=MAX_POINTS)
    note = serializers.CharField(max_length=500)

    def validate_kind(self, value: str) -> str:
        if value not in ("adjustment", "redemption"):
            raise serializers.ValidationError("Use adjustment or redemption; rewards and penalties are automatic.")
        return value

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if attrs["points"] == 0:
            raise serializers.ValidationError({"points": "Use a number other than 0."})
        if attrs["kind"] == "redemption" and attrs["points"] > 0:
            raise serializers.ValidationError({"points": "A redemption spends points, so it is negative."})
        return attrs


class RewardSettingsSerializer(StrictSerializer):
    daily_reward_points = serializers.IntegerField(min_value=0, max_value=1000, required=False)
    weekly_reward_points = serializers.IntegerField(min_value=0, max_value=1000, required=False)
    missed_penalty_points = serializers.IntegerField(min_value=0, max_value=1000, required=False)
