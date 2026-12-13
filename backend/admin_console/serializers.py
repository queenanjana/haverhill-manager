"""Request bodies for /v1/admin (unknown fields are rejected)."""

from rest_framework import serializers

from core.serializers import StrictSerializer

HHMM = r"^([01]\d|2[0-3]):[0-5]\d$"
CHANNELS = ["ntfy", "telegram", "email", "sms", "push"]


class UserPatchSerializer(StrictSerializer):
    role = serializers.ChoiceField(choices=["admin", "guardian", "member"], required=False)
    status = serializers.ChoiceField(choices=["active", "disabled"], required=False)
    reset_mfa = serializers.BooleanField(required=False)


class SettingsPatchSerializer(StrictSerializer):
    household_name = serializers.CharField(max_length=80, required=False)
    household_timezone = serializers.CharField(max_length=64, required=False)
    trusted_device_days = serializers.IntegerField(required=False)
    sms_provider = serializers.CharField(max_length=20, required=False)
    default_channels = serializers.ListField(child=serializers.ChoiceField(choices=CHANNELS), required=False)
    backup_time = serializers.RegexField(HHMM, required=False)


class TestMessageSerializer(StrictSerializer):
    channel = serializers.ChoiceField(choices=CHANNELS)
    destination = serializers.CharField(max_length=254)


class EmptySerializer(StrictSerializer):
    pass
