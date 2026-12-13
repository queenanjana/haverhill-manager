"""Request bodies for /v1/members."""

from rest_framework import serializers

from core.serializers import StrictSerializer


class MemberSerializer(StrictSerializer):
    display_name = serializers.CharField(max_length=80)
    colour = serializers.CharField(max_length=7)
    avatar_emoji = serializers.CharField(max_length=16, required=False, allow_null=True, allow_blank=True)
    birth_date = serializers.DateField(required=False, allow_null=True)
    watcher_user_ids = serializers.ListField(child=serializers.CharField(max_length=36), required=False)
    linked_user_id = serializers.CharField(max_length=36, required=False, allow_null=True)
