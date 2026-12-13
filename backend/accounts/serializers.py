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


class InvitationSerializer(StrictSerializer):
    channel = serializers.ChoiceField(choices=["email", "sms"])
    destination = serializers.CharField(max_length=254)
    role = serializers.ChoiceField(choices=["admin", "guardian", "member"])
    member_id = serializers.CharField(max_length=36, required=False, allow_null=True)
    display_name = serializers.CharField(max_length=80, required=False, allow_blank=True)


class ResetStartSerializer(StrictSerializer):
    identifier = serializers.CharField(max_length=254)


class ResetConfirmSerializer(StrictSerializer):
    code = serializers.RegexField(r"^\s*\d{6}\s*$", max_length=12)
    password = serializers.CharField(max_length=1024, trim_whitespace=False)


class MeUpdateSerializer(StrictSerializer):
    display_name = serializers.CharField(max_length=80, required=False)
    timezone = serializers.CharField(max_length=64, required=False, allow_null=True, allow_blank=True)
    mfa_channel = serializers.ChoiceField(choices=["email", "sms"], required=False)
    email = serializers.CharField(max_length=254, required=False, allow_null=True, allow_blank=True)
    phone_e164 = serializers.CharField(max_length=32, required=False, allow_null=True, allow_blank=True)


class PasswordChangeSerializer(StrictSerializer):
    current_password = serializers.CharField(max_length=1024, trim_whitespace=False)
    new_password = serializers.CharField(max_length=1024, trim_whitespace=False)
