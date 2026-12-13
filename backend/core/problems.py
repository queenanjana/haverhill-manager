"""RFC 9457 problem details for every error response, from one place."""

import logging
from typing import Any

from django.http import HttpRequest, JsonResponse
from rest_framework import exceptions
from rest_framework.response import Response

from core.middleware import current_request_id

PROBLEM_BASE = "https://haverhill.local/problems/"
CONTENT_TYPE = "application/problem+json"
logger = logging.getLogger(__name__)

TITLES = {
    400: ("bad-request", "Malformed request"),
    401: ("not-authenticated", "Not signed in"),
    403: ("forbidden", "Not allowed"),
    404: ("not-found", "Not found"),
    405: ("method-not-allowed", "Method not allowed"),
    409: ("conflict", "Conflict"),
    410: ("gone", "No longer available"),
    412: ("precondition-failed", "Precondition failed"),
    415: ("unsupported-media-type", "Unsupported media type"),
    422: ("validation-error", "Validation failed"),
    429: ("too-many-requests", "Too many requests"),
    500: ("server-error", "Server error"),
    503: ("unavailable", "Service unavailable"),
}


class ProblemError(exceptions.APIException):
    """Raise from services or views to answer with a specific problem detail."""

    def __init__(
        self,
        status: int,
        detail: str,
        slug: str | None = None,
        title: str | None = None,
        errors: list[dict[str, str]] | None = None,
        headers: dict[str, str] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        default_slug, default_title = TITLES.get(status, ("error", "Error"))
        self.status_code = status
        self.slug = slug or default_slug
        self.title = title or default_title
        self.problem_detail = detail
        self.errors = errors
        self.headers = headers or {}
        self.extra = extra or {}
        super().__init__(detail)


def problem_body(
    request: HttpRequest | None,
    status: int,
    detail: str,
    slug: str | None = None,
    title: str | None = None,
    errors: list[dict[str, str]] | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    default_slug, default_title = TITLES.get(status, ("error", "Error"))
    body: dict[str, Any] = {
        "type": PROBLEM_BASE + (slug or default_slug),
        "title": title or default_title,
        "status": status,
        "detail": detail,
        "instance": request.path if request is not None else None,
        "request_id": current_request_id(),
    }
    if errors is not None:
        body["errors"] = errors
    body.update(extra or {})
    return body


def problem_response(request: HttpRequest | None, status: int, detail: str, **kwargs: Any) -> JsonResponse:
    headers = kwargs.pop("headers", None)
    response = JsonResponse(problem_body(request, status, detail, **kwargs), status=status, content_type=CONTENT_TYPE)
    for name, value in (headers or {}).items():
        response[name] = value
    return response


def _flatten(detail: Any, prefix: str = "") -> list[dict[str, str]]:
    if isinstance(detail, dict):
        out: list[dict[str, str]] = []
        for key, value in detail.items():
            name = str(key) if key != "non_field_errors" else ""
            out.extend(_flatten(value, f"{prefix}.{name}" if prefix and name else (name or prefix)))
        return out
    if isinstance(detail, list):
        out = []
        for index, value in enumerate(detail):
            out.extend(_flatten(value, prefix if not isinstance(value, dict) else f"{prefix}[{index}]"))
        return out
    return [{"field": prefix, "message": str(detail)}]


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    request = context.get("request")
    django_request = getattr(request, "_request", request)
    if isinstance(exc, ProblemError):
        status, detail = exc.status_code, exc.problem_detail
        body = problem_body(django_request, status, detail, exc.slug, exc.title, exc.errors, exc.extra)
        return Response(body, status=status, headers=exc.headers, content_type=CONTENT_TYPE)
    if isinstance(exc, exceptions.ValidationError):
        body = problem_body(django_request, 422, "One or more fields are invalid.", errors=_flatten(exc.detail))
        return Response(body, status=422, content_type=CONTENT_TYPE)
    if isinstance(exc, exceptions.ParseError):
        return Response(
            problem_body(django_request, 400, "The request body is not valid JSON."),
            status=400,
            content_type=CONTENT_TYPE,
        )
    if isinstance(exc, exceptions.APIException):
        status = exc.status_code
        headers: dict[str, str] = {}
        if isinstance(exc, exceptions.NotAuthenticated | exceptions.AuthenticationFailed):
            status = 401
        detail = {401: "Sign in to continue.", 403: "You are not allowed to do this.", 404: "Not found."}.get(
            status, str(exc.detail)
        )
        return Response(
            problem_body(django_request, status, detail), status=status, headers=headers, content_type=CONTENT_TYPE
        )
    logger.exception("Unhandled error")
    return Response(
        problem_body(django_request, 500, "Something went wrong on the server."), status=500, content_type=CONTENT_TYPE
    )
