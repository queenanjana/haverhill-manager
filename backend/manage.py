#!/usr/bin/env python3
"""Django management entry point. `create-admin` is accepted as the documented spelling of `create_admin`."""

import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    argv = list(sys.argv)
    if len(argv) > 1 and argv[1] == "create-admin":
        argv[1] = "create_admin"
    execute_from_command_line(argv)


if __name__ == "__main__":
    main()
