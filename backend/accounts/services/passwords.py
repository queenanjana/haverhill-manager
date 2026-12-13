"""New-password rules: at least 12 characters and not on the bundled breached-password list (no outbound call)."""

from functools import cache
from pathlib import Path

MIN_LENGTH = 12
LIST_PATH = Path(__file__).resolve().parent.parent / "data" / "breached-passwords.txt"


@cache
def breached() -> frozenset[str]:
    lines = LIST_PATH.read_text("utf-8").splitlines() if LIST_PATH.is_file() else []
    return frozenset(line.strip().lower() for line in lines if line.strip() and not line.startswith("#"))


def password_problems(password: str) -> list[str]:
    problems: list[str] = []
    if len(password) < MIN_LENGTH:
        problems.append(f"Use at least {MIN_LENGTH} characters.")
    if password.lower() in breached() or len(set(password)) <= 2:
        problems.append("This password is too common; choose another.")
    return problems
