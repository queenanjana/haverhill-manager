"""Request bodies for notification settings (unknown fields are rejected)."""

from rest_framework import serializers

from core.serializers import StrictSerializer


def channel_list() -> serializers.ListField:
    return serializers.ListField(
        child=serializers.ChoiceField(choices=["ntfy", "telegram", "email", "sms", "push"]), max_length=5
    )


HHMM = r"^([01]\d|2[0-3]):[0-5]\d$"


class ChannelsByTypeSerializer(StrictSerializer):
    task = channel_list()
    event = channel_list()
    reminder = channel_list()


class PreferencesSerializer(StrictSerializer):
    channels_by_type = ChannelsByTypeSerializer()
    quiet_start = serializers.RegexField(HHMM, allow_null=True, required=False)
    quiet_end = serializers.RegexField(HHMM, allow_null=True, required=False)


class NtfySubscriptionSerializer(StrictSerializer):
    platform = serializers.ChoiceField(choices=["ntfy_app", "unifiedpush"])
    endpoint = serializers.URLField(max_length=500, allow_null=True, required=False)


class PushKeysSerializer(StrictSerializer):
    p256dh = serializers.CharField(max_length=200)
    auth = serializers.CharField(max_length=100)


class PushSubscriptionSerializer(StrictSerializer):
    platform = serializers.CharField(max_length=20, required=False)
    endpoint = serializers.URLField(max_length=1000)
    keys = PushKeysSerializer()
    expirationTime = serializers.IntegerField(allow_null=True, required=False)  # noqa: N815  # browser's field name


class EmptySerializer(StrictSerializer):
    pass
