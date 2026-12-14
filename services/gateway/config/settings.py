"""Settings for the Gateway.

Not a boundary of its own in the nine: the Gateway owns no schema, no tables
and no connection role. ADR 0014 moved the security boundary between services
out of the database and onto this surface, so what it owns is the contract and
the request-level decision about who the caller is and what they may ask for.
"""
import os

from django.core.exceptions import ImproperlyConfigured

from _shared.settings_base import base_settings

globals().update(
    base_settings(
        service="gateway",
        installed_apps=["api"],
        stateless=True,
    )
)

# A blank signing key would make every forged token verify, so this surface
# refuses to start rather than starting and refusing every request with an
# unhandled error. A misconfiguration should be visible at deploy time, not as
# a 500 per request afterwards.
if not globals().get("SESSION_TOKEN_KEY"):
    raise ImproperlyConfigured(
        "SESSION_TOKEN_KEY must be set: the Gateway verifies access tokens with it"
    )

# The one dependency this surface has so far, and how long it may wait for it.
# A short timeout on purpose: every authenticated request pays it, and a slow
# neighbour must become a 503 quickly rather than holding a worker open.
IDENTITY_BASE_URL = os.environ.get("IDENTITY_BASE_URL", "http://identity:8000")
IDENTITY_TIMEOUT_SECONDS = float(os.environ.get("IDENTITY_TIMEOUT_SECONDS", "2.0"))

# The contract generator. Only this surface generates one: with ADR 0014 the
# contract is the Gateway's, not any single service's (§ت-6).
INSTALLED_APPS = [*INSTALLED_APPS, "drf_spectacular"]
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Akar API",
    "DESCRIPTION": (
        "The one surface the client talks to. The number of services behind "
        "it, and where their boundaries fall, is not part of this contract: "
        "splitting one later must not reach the app."
    ),
    "VERSION": "0.1.0",
    # The schema is a file in the repository, not an endpoint: it is generated,
    # reviewed and deposited, and serving it live would invite a client to
    # build against an unreviewed one.
    "SERVE_INCLUDE_SCHEMA": False,
    "SORT_OPERATIONS": True,
    "COMPONENT_SPLIT_REQUEST": True,
}

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
