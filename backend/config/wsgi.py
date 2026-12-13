"""WSGI entry point for gunicorn. Loading the middleware here refuses to start without ALLOWED_NETWORKS (REQ-008)."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()
