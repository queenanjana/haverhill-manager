"""Settings for unit tests and type checks: in-memory database, local email outbox, no real services."""

from config.settings import *  # noqa: F403

SECRET_KEY = "unit-tests-only-not-a-secret"  # noqa: S105
ALLOWED_HOSTS = ["testserver", "localhost"]
ALLOWED_NETWORKS = ["127.0.0.0/8"]
PUBLIC_BASE_URL = "https://testserver"
CSRF_TRUSTED_ORIGINS = [PUBLIC_BASE_URL]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # speed; production uses Argon2
HUEY = {"huey_class": "huey.MemoryHuey", "name": "haverhill-test", "immediate": True}
TEST_HOOKS_ENABLED = True
SMS_PROVIDER = "none"
STATICFILES_DIRS = []
WHITENOISE_ROOT = None
