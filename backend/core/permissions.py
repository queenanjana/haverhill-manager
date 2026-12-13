"""Role permissions (REQ-007): admin-only and guardian-or-admin endpoints answer 403 to other signed-in users."""

from typing import Any

from rest_framework.permissions import BasePermission
from rest_framework.request import Request


def role_of(request: Request) -> str | None:
    user = request.user
    return str(getattr(user, "role", "")) if user and user.is_authenticated else None


class IsAdmin(BasePermission):
    message = "Only an administrator can do this."

    def has_permission(self, request: Request, view: Any) -> bool:
        return role_of(request) == "admin"


class IsGuardianOrAdmin(BasePermission):
    message = "Only a guardian or an administrator can do this."

    def has_permission(self, request: Request, view: Any) -> bool:
        return role_of(request) in {"admin", "guardian"}
