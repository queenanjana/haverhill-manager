"""Reloads the signed-in user for each request; credentials are checked in accounts.services.signin."""

from typing import Any

from django.http import HttpRequest

from accounts.models import User


class UserIdBackend:
    def authenticate(self, request: HttpRequest | None, **credentials: Any) -> None:
        return None

    def get_user(self, user_id: str) -> User | None:
        return User.objects.filter(pk=user_id, status="active").first()
