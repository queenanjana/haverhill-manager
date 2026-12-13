"""Request IDs, the home-and-tailnet network allowlist (REQ-008) and the CSRF cookie for the API."""

import contextvars
import ipaddress
import logging
import re
import uuid
from collections.abc import Callable

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest, HttpResponse
from django.middleware.csrf import get_token

_request_id: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")
_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
logger = logging.getLogger(__name__)

Network = ipaddress.IPv4Network | ipaddress.IPv6Network


def current_request_id() -> str:
    return _request_id.get()


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = current_request_id()
        return True


class RequestIdMiddleware:
    """Accept a well-formed X-Request-ID or make one; echo it on every response and in every log line."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        incoming = request.headers.get("X-Request-ID", "")
        request_id = incoming if _SAFE_ID.match(incoming) else uuid.uuid4().hex
        token = _request_id.set(request_id)
        try:
            response = self.get_response(request)
        finally:
            _request_id.reset(token)
        response["X-Request-ID"] = request_id
        return response


def parse_networks(values: list[str]) -> list[Network]:
    return [ipaddress.ip_network(value, strict=False) for value in values]


def client_address(request: HttpRequest, trusted: set[str]) -> str:
    """The real client address: REMOTE_ADDR, or the proxy-appended X-Forwarded-For entry from a trusted proxy."""
    remote = str(request.META.get("REMOTE_ADDR", ""))
    forwarded = str(request.META.get("HTTP_X_FORWARDED_FOR", ""))
    if remote in trusted and forwarded:
        hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
        for hop in reversed(hops):
            if hop not in trusted:
                return hop
    return remote


class NetworkAllowlistMiddleware:
    """REQ-008: refuse to start without ALLOWED_NETWORKS; answer 403 to any other address, unprocessed."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        if not settings.ALLOWED_NETWORKS:
            raise ImproperlyConfigured("ALLOWED_NETWORKS is not set: refusing to start (REQ-008)")
        self.networks = parse_networks(list(settings.ALLOWED_NETWORKS))
        self.trusted = set(settings.TRUSTED_PROXIES)
        self.get_response = get_response

    def allowed(self, address: str) -> bool:
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            return False
        return any(ip in network for network in self.networks)

    def __call__(self, request: HttpRequest) -> HttpResponse:
        address = client_address(request, self.trusted)
        request.META["HVH_CLIENT_ADDRESS"] = address
        if not self.allowed(address):
            from core.problems import problem_response

            logger.warning("Refused request from %s outside ALLOWED_NETWORKS", address)
            return problem_response(
                request,
                403,
                "This address is not allowed to use the app.",
                slug="network-not-allowed",
                title="Network not allowed",
            )
        return self.get_response(request)


class CsrfCookieMiddleware:
    """Make sure API clients always hold a CSRF cookie to echo in X-CSRFToken."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.method == "GET":
            get_token(request)
        return self.get_response(request)
