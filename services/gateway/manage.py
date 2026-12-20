#!/usr/bin/env python
"""Management entry point for the Gateway.

This surface owns no schema and no database, so no migration command here has
anything to act on. What it is for is generating the interface contract:

    python manage.py spectacular --format openapi --fail-on-warn \
        --file ../../contracts/openapi.yaml
"""
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    # services/ on the path so `_shared` and `gateway` both import.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
