#!/usr/bin/env python
"""Management entry point for the `identity` service.

Note on migrations: this project's models are `managed = False` and the schema
is owned by hand-written SQL under db/identity/migrations (ADR-0005 decision 1).
`makemigrations` and `migrate` are therefore not part of the workflow; the
schema is applied by db/apply.sh.
"""
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    # services/ on the path so `_shared` and `identity` both import.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
