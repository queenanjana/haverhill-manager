"""Password step of sign-in (REQ-004) with throttling (REQ-009)."""

from functools import cache

from django.contrib.auth.hashers import check_password, make_password

from accounts.models import User
from accounts.services import throttle
from accounts.services.identifiers import normalize_email, normalize_phone
from core.problems import ProblemError


@cache
def _dummy_hash() -> str:
    return make_password("not-a-real-password-used-only-for-timing")


def find_user(identifier: str) -> User | None:
    value = identifier.strip()
    if "@" in value:
        return User.objects.filter(email=normalize_email(value)).first()
    phone = normalize_phone(value)
    return User.objects.filter(phone_e164=phone).first() if phone else None


def invalid_credentials() -> ProblemError:
    """The same answer whether or not the account exists."""
    return ProblemError(
        401, "The email, mobile number or password is not right.", slug="invalid-credentials", title="Sign-in failed"
    )


def check_credentials(identifier: str, password: str, address: str) -> User:
    throttle.check_signin(identifier, address)
    user = find_user(identifier)
    if user is None or not user.has_usable_password():
        check_password(password, _dummy_hash())
        valid = False
    else:
        valid = user.check_password(password)
    if not valid or user is None or not user.is_active:
        throttle.record_signin_failure(identifier, address)
        raise invalid_credentials()
    return user
