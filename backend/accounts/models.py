"""Accounts: users, password-setup and invitation links, second-factor challenges, trusted devices, throttles."""

from typing import ClassVar

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models

from core.ids import uuid7

ROLES = [("admin", "Administrator"), ("guardian", "Guardian"), ("member", "Member")]
USER_STATUSES = [("active", "Active"), ("pending", "Pending"), ("disabled", "Disabled")]
CHANNELS = [("email", "Email"), ("sms", "SMS")]
INVITATION_KINDS = [("invitation", "Invitation"), ("setup", "Password-setup link")]
PURPOSES = [
    ("login", "Sign-in"),
    ("invite", "Invitation"),
    ("reset", "Password reset"),
    ("contact_change", "Contact change"),
]


class UserManager(BaseUserManager["User"]):
    def get_by_natural_key(self, username: str | None) -> "User":
        return self.get(email=username)


class User(AbstractBaseUser):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    email = models.EmailField(unique=True, null=True, blank=True)
    phone_e164 = models.CharField(max_length=16, unique=True, null=True, blank=True)
    display_name = models.CharField(max_length=80)
    role = models.CharField(max_length=10, choices=ROLES)
    status = models.CharField(max_length=10, choices=USER_STATUSES, default="active")
    mfa_channel = models.CharField(max_length=5, choices=CHANNELS, default="email")
    timezone = models.CharField(max_length=64, null=True, blank=True)
    member = models.OneToOneField(
        "members.Member", null=True, blank=True, on_delete=models.SET_NULL, related_name="linked_user"
    )
    last_login_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    last_login = None  # replaced by last_login_at (spec data model)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: ClassVar[list[str]] = []
    objects: ClassVar[UserManager] = UserManager()

    class Meta:
        db_table = "users"

    def __str__(self) -> str:
        return self.display_name

    @property
    def is_active(self) -> bool:  # type: ignore[override]  # derived from status
        return self.status == "active"

    def mfa_destination(self) -> str | None:
        return self.phone_e164 if self.mfa_channel == "sms" else self.email


class Invitation(models.Model):
    """A single-use link: an invitation (phase 02) or the first administrator's password-setup link (REQ-001)."""

    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    kind = models.CharField(max_length=10, choices=INVITATION_KINDS, default="invitation")
    channel = models.CharField(max_length=5, choices=CHANNELS)
    destination = models.CharField(max_length=254)
    role = models.CharField(max_length=10, choices=ROLES)
    display_name = models.CharField(max_length=80, blank=True, default="")
    member_id = models.CharField(max_length=36, null=True, blank=True)
    token_hash = models.CharField(max_length=64, unique=True)
    invited_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.CASCADE, related_name="invitations")
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "invitations"

    def __str__(self) -> str:
        return f"{self.role} invitation {self.id}"


class MfaChallenge(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.CASCADE, related_name="challenges")
    invitation = models.ForeignKey(Invitation, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    purpose = models.CharField(max_length=16, choices=PURPOSES)
    channel = models.CharField(max_length=5, choices=CHANNELS)
    destination = models.CharField(max_length=254)
    code_hash = models.CharField(max_length=64)
    attempts = models.PositiveSmallIntegerField(default=0)
    pending = models.JSONField(default=dict, blank=True)  # e.g. new password hash
    expires_at = models.DateTimeField()
    last_sent_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    invalidated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "mfa_challenges"

    def __str__(self) -> str:
        return f"{self.purpose} challenge {self.id}"


class TrustedDevice(models.Model):
    id = models.CharField(primary_key=True, max_length=36, default=uuid7, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="trusted_devices")
    token_hash = models.CharField(max_length=64, unique=True)
    label = models.CharField(max_length=200, blank=True, default="")
    last_used_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "trusted_devices"

    def __str__(self) -> str:
        return f"trusted device {self.id}"


class AuthAttempt(models.Model):
    """Throttle bookkeeping (REQ-009): failed sign-ins per identifier and address, codes sent per user."""

    kind = models.CharField(max_length=16)  # signin_failure | code_sent
    key = models.CharField(max_length=300)
    at = models.DateTimeField()

    class Meta:
        db_table = "auth_attempts"
        indexes: ClassVar[list[models.Index]] = [models.Index(fields=["kind", "key", "at"])]

    def __str__(self) -> str:
        return f"{self.kind} {self.key}"
