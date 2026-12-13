"""Request bodies for the accounts endpoints."""

from rest_framework import serializers

from core.serializers import StrictSerializer


class SignInSerializer(StrictSerializer):
    identifier = serializers.CharField(max_length=254)
    password = serializers.CharField(max_length=1024, trim_whitespace=False)


class MfaVerificationSerializer(StrictSerializer):
    challenge_id = serializers.CharField(max_length=36)
    code = serializers.RegexField(r"^\s*\d{6}\s*$", max_length=12)
    trust_device = serializers.BooleanField(default=False)


class AcceptanceSerializer(StrictSerializer):
    display_name = serializers.CharField(max_length=80, required=False)
    password = serializers.CharField(max_length=1024, trim_whitespace=False)
    mfa_channel = serializers.ChoiceField(choices=["email", "sms"], required=False)
