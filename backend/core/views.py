"""Health check, the single-page app shell, and problem-detail error pages."""

import logging
from datetime import UTC, datetime, timedelta

from django.conf import settings
from django.db import connection
from django.http import FileResponse, HttpRequest, HttpResponse, HttpResponseBase, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET

from core.models import Heartbeat
from core.problems import problem_response
from core.timefmt import utc_stamp

logger = logging.getLogger(__name__)
WORKER_STALE_AFTER = timedelta(minutes=3)


def _database_ok() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return True
    except Exception:
        logger.exception("Health check: database unavailable")
        return False


def _worker_ok() -> bool:
    beat = Heartbeat.objects.filter(name="worker").first()
    # Heartbeats use the real clock, never the staging test clock.
    return beat is not None and datetime.now(UTC) - beat.beat_at < WORKER_STALE_AFTER


@require_GET
def health(request: HttpRequest) -> JsonResponse:
    """REQ-029 / REQ-032: public (explicit opt-out of auth); no personal data."""
    database = _database_ok()
    worker = database and _worker_ok()
    healthy = database and worker
    body = {
        "status": "ok" if healthy else "degraded",
        "database": "ok" if database else "error",
        "worker": "ok" if worker else "stale",
        "version": settings.APP_VERSION,
        "checked_at": utc_stamp(datetime.now(UTC)),
    }
    return JsonResponse(body, status=200 if healthy else 503)


@ensure_csrf_cookie
def spa_index(request: HttpRequest) -> HttpResponseBase:
    index = settings.FRONTEND_DIST / "index.html"
    if not index.is_file():
        return HttpResponse(
            "The web app has not been built (npm run build in frontend/).", status=503, content_type="text/plain"
        )
    response = FileResponse(index.open("rb"), content_type="text/html")
    response["Cache-Control"] = "no-cache"
    return response


def api_not_found(request: HttpRequest) -> JsonResponse:
    """Unknown API paths answer 404, except that /v1/admin/ answers 401 or 403 to anyone but an administrator."""
    if request.path.startswith("/v1/admin/") or request.path == "/v1/admin":
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            response = problem_response(request, 401, "Sign in first.")
            response["WWW-Authenticate"] = 'Session realm="haverhill"'
            return response
        if getattr(user, "role", None) != "admin":
            return problem_response(request, 403, "Only an administrator can do this.")
    return problem_response(request, 404, "Not found.")


def not_found(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    return problem_response(request, 404, "Not found.")


def server_error(request: HttpRequest) -> JsonResponse:
    return problem_response(request, 500, "Something went wrong on the server.")


def csrf_failure(request: HttpRequest, reason: str = "") -> JsonResponse:
    return problem_response(
        request, 403, "Missing or invalid CSRF token.", slug="csrf-failed", title="CSRF check failed"
    )
