"""Django settings, read from the environment (documented in .env.example).

Nothing here refuses to load when a variable is missing, so lint, type checks and management commands
work anywhere; the web server refuses to start without ALLOWED_NETWORKS (REQ-008), see core.middleware.
"""

import os
import zoneinfo
from pathlib import Path

# Use the pinned `tzdata` package (2026c or later: America/Edmonton is UTC-06:00 year-round since 2026-11-01)
# rather than the host's time zone files, which may be older.
zoneinfo.reset_tzpath(to=[])

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BASE_DIR.parent


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def env_list(name: str) -> list[str]:
    return [part.strip() for part in env(name).split(",") if part.strip()]


def env_bool(name: str, default: bool = False) -> bool:
    value = env(name)
    return default if not value else value.lower() in ("1", "true", "yes", "on")


SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env_bool("DJANGO_DEBUG")
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS")
ALLOWED_NETWORKS = env_list("ALLOWED_NETWORKS")
# Reverse proxies whose X-Forwarded-For we trust for the real client address (Caddy on the same host).
TRUSTED_PROXIES = env_list("TRUSTED_PROXIES") or ["127.0.0.1", "::1"]
PUBLIC_BASE_URL = env("PUBLIC_BASE_URL", "https://localhost").rstrip("/")
# Staging only: enables /v1/test-hooks/ (test clock, throttle reset). Never set in production.
TEST_HOOKS_ENABLED = env_bool("HAVERHILL_TEST_HOOKS")
APP_VERSION = "0.1.0"

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "rest_framework",
    "huey.contrib.djhuey",
    "core",
    "accounts",
    "members",
    "scheduling",
    "notifications",
    "reports",
    "admin_console",
    "rewards",
]

MIDDLEWARE = [
    "core.middleware.RequestIdMiddleware",
    "core.middleware.NetworkAllowlistMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "accounts.middleware.SessionLifetimeMiddleware",
    "core.middleware.CsrfCookieMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
APPEND_SLASH = False

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    }
]

DATABASE_PATH = env("DATABASE_PATH") or str(REPO_DIR / "var" / "haverhill.db")
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATABASE_PATH,
        "OPTIONS": {
            "transaction_mode": "IMMEDIATE",
            "timeout": 20,
            "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA busy_timeout=20000;",
        },
    }
}
BACKUP_DIR = env("BACKUP_DIR") or str(Path(DATABASE_PATH).parent / "backups")

HUEY = {
    "huey_class": "huey.SqliteHuey",
    "name": "haverhill",
    "filename": env("HUEY_DATABASE_PATH") or str(Path(DATABASE_PATH).with_name("huey.db")),
    "immediate": env_bool("HUEY_IMMEDIATE"),
    "consumer": {"workers": 4, "worker_type": "thread", "periodic": True},
}

AUTH_USER_MODEL = "accounts.User"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.Argon2PasswordHasher"]
# Sign-in goes through accounts.services.signin; this backend only reloads the signed-in user.
AUTHENTICATION_BACKENDS = ["accounts.backends.UserIdBackend"]

SESSION_COOKIE_NAME = "hvh_session"
SESSION_COOKIE_AGE = 30 * 24 * 3600  # REQ-005: absolute limit; idle limit enforced in middleware
SESSION_COOKIE_SECURE = env_bool("COOKIE_SECURE", True)
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_TRUSTED_ORIGINS = [PUBLIC_BASE_URL]
CSRF_FAILURE_VIEW = "core.views.csrf_failure"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

LANGUAGE_CODE = "en-ca"
TIME_ZONE = "UTC"
USE_I18N = False
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

STATIC_URL = "/static/"
STATIC_ROOT = env("STATIC_ROOT") or str(REPO_DIR / "var" / "static")
FRONTEND_DIST = Path(env("FRONTEND_DIST") or str(REPO_DIR / "frontend" / "dist"))
STATICFILES_DIRS = [FRONTEND_DIST] if FRONTEND_DIST.is_dir() else []
WHITENOISE_ROOT = str(FRONTEND_DIST) if FRONTEND_DIST.is_dir() else None
WHITENOISE_MIMETYPES = {".webmanifest": "application/manifest+json"}  # REQ-030: browsers need it to install the app

_email_port = int(env("EMAIL_PORT", "587"))
MAILERS = {
    "default": {
        "BACKEND": env("EMAIL_BACKEND") or "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": env("EMAIL_HOST", "localhost"),
            "port": _email_port,
            "username": env("EMAIL_HOST_USER"),
            "password": env("EMAIL_HOST_PASSWORD"),
            "use_tls": env_bool("EMAIL_USE_TLS", _email_port == 587),
            "use_ssl": env_bool("EMAIL_USE_SSL", _email_port == 465),
            "timeout": 15,
        },
    }
}
DEFAULT_FROM_EMAIL = env("EMAIL_FROM", "haverhill@localhost")

SMS_PROVIDER = env("SMS_PROVIDER", "none")
NOTIFICATION_BACKOFF_SECONDS = env("NOTIFICATION_BACKOFF_SECONDS")  # e.g. "2,4,8" on staging; empty: 30 s, 2 min, 8 min
TWILIO_ACCOUNT_SID = env("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = env("TWILIO_AUTH_TOKEN")
TWILIO_FROM_NUMBER = env("TWILIO_FROM_NUMBER")
TWILIO_BASE_URL = env("TWILIO_BASE_URL", "https://api.twilio.com")
SMS_GATEWAY_URL = env("SMS_GATEWAY_URL")
SMS_GATEWAY_TOKEN = env("SMS_GATEWAY_TOKEN")

# Reminder channels (REQ-018 to REQ-020, REQ-033, REQ-034). Each is off when its settings are empty.
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN")
TELEGRAM_BOT_USERNAME = env("TELEGRAM_BOT_USERNAME")
TELEGRAM_API_BASE = env("TELEGRAM_API_BASE", "https://api.telegram.org").rstrip("/")
NTFY_BASE_URL = env("NTFY_BASE_URL").rstrip("/")
NTFY_INTERNAL_URL = env("NTFY_INTERNAL_URL", "http://127.0.0.1:2586").rstrip("/")
NTFY_ADMIN_TOKEN = env("NTFY_ADMIN_TOKEN")
VAPID_PUBLIC_KEY = env("VAPID_PUBLIC_KEY")
VAPID_PRIVATE_KEY = env("VAPID_PRIVATE_KEY")
VAPID_SUBJECT = env("VAPID_SUBJECT", "mailto:haverhill@localhost")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["accounts.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "EXCEPTION_HANDLER": "core.problems.exception_handler",
    "UNAUTHENTICATED_USER": None,
    "URL_FORMAT_OVERRIDE": None,  # reports read ?format=csv themselves (REQ-024)
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"request_id": {"()": "core.middleware.RequestIdFilter"}},
    "formatters": {
        "utc": {
            "()": "core.timefmt.UtcFormatter",
            "format": "%(asctime)s %(levelname)s %(name)s [%(request_id)s] %(message)s",
        }
    },
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "utc", "filters": ["request_id"]}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
}
