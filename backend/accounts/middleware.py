"""REQ-005: end sessions after 14 idle days or 30 days from the last full sign-in."""

from collections.abc import Callable

from django.contrib.auth import logout
from django.http import HttpRequest, HttpResponse

from accounts.services.sessions import session_expired, touch


class SessionLifetimeMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.user.is_authenticated:
            if session_expired(request):
                logout(request)
            else:
                touch(request)
        return self.get_response(request)
