"""REQ-001: `manage.py create-admin --email … | --phone …` creates the first administrator.

Prints a one-time password-setup link (valid 72 hours). Refuses when an administrator exists, unless --force.
"""

from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from accounts.models import User
from accounts.services.identifiers import normalize_email, normalize_phone
from accounts.services.setup_links import create_setup_link


class Command(BaseCommand):
    help = "Create an administrator account and print a one-time password-setup link."

    def add_arguments(self, parser: CommandParser) -> None:
        target = parser.add_mutually_exclusive_group(required=True)
        target.add_argument("--email", help="administrator's email address")
        target.add_argument("--phone", help="administrator's mobile number (E.164, e.g. +14035550142)")
        parser.add_argument("--display-name", default="Administrator", help="name shown in the app")
        parser.add_argument("--force", action="store_true", help="create another administrator even if one exists")

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        if User.objects.filter(role="admin").exists() and not options["force"]:
            raise CommandError("An administrator already exists. Use --force to create another one.")
        email = normalize_email(options["email"]) if options["email"] else None
        phone = normalize_phone(options["phone"]) if options["phone"] else None
        if options["phone"] and phone is None:
            raise CommandError("The mobile number is not valid; use E.164 form such as +14035550142.")
        if email and "@" not in email:
            raise CommandError("The email address is not valid.")
        if (email and User.objects.filter(email=email).exists()) or (
            phone and User.objects.filter(phone_e164=phone).exists()
        ):
            raise CommandError("An account with that email address or mobile number already exists.")
        user = User(
            email=email,
            phone_e164=phone,
            display_name=options["display_name"],
            role="admin",
            status="active",
            mfa_channel="email" if email else "sms",
        )
        user.set_unusable_password()
        user.save()
        link = create_setup_link(user)
        self.stdout.write(f"Administrator created: {user.pk}")
        self.stdout.write(f"Password-setup link (single use, expires in 72 hours): {link}")
