"""URL routes: the JSON API under /v1/, everything else is the single-page app."""

from django.conf import settings
from django.urls import include, path, re_path

from core import views as core_views

urlpatterns = [
    path("v1/", include("accounts.urls")),
    path("v1/", include("members.urls")),
    path("v1/", include("scheduling.urls")),
    path("v1/", include("notifications.urls")),
    path("v1/", include("reports.urls")),
    path("v1/", include("admin_console.urls")),
    path("v1/", include("rewards.urls")),
    path("v1/health", core_views.health, name="health"),
]
if settings.TEST_HOOKS_ENABLED:
    urlpatterns.append(path("v1/test-hooks/", include("core.test_hooks")))
urlpatterns += [
    re_path(r"^v1(?:/.*)?$", core_views.api_not_found),
    re_path(r"^(?!static/).*$", core_views.spa_index, name="spa"),
]

handler404 = "core.views.not_found"
handler500 = "core.views.server_error"
