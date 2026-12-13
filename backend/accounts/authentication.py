"""DRF authentication: Django session cookie plus CSRF, answering 401 (not 403) when signed out."""

from typing import Any

from rest_framework import authentication
from rest_framework.request import Request


class SessionAuthentication(authentication.SessionAuthentication):
    def authenticate_header(self, request: Request) -> str:
        return 'Session realm="haverhill"'


class CsrfOnly(authentication.SessionAuthentication):
    """For public endpoints: no user, but unsafe methods still need a valid CSRF token."""

    def authenticate(self, request: Request) -> tuple[Any, Any] | None:
        self.enforce_csrf(request)
        return None
