"""Normalize sign-in identifiers (email address or mobile number) and mask them for display."""

import re

E164 = re.compile(r"^\+[1-9]\d{7,14}$")


def normalize_email(value: str) -> str:
    return value.strip().lower()


def normalize_phone(value: str) -> str | None:
    """E.164 form, assuming North America (+1) for a bare 10-digit number; None if it is not a phone number."""
    digits = re.sub(r"[\s().-]", "", value.strip())
    if re.fullmatch(r"\d{10}", digits):
        digits = "+1" + digits
    elif re.fullmatch(r"1\d{10}", digits):
        digits = "+" + digits
    return digits if E164.match(digits) else None


def mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    return f"{local[:2]}•••@{domain}"


def mask_phone(phone: str) -> str:
    return f"{phone[:2]} ••• ••• ••{phone[-2:]}"


def mask(channel: str, destination: str) -> str:
    return mask_phone(destination) if channel == "sms" else mask_email(destination)
