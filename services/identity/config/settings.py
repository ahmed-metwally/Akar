"""Settings for the `identity` service.

Deploy unit of its own (MELK-0014). Owns app_user, device_binding,
phone_challenge and push_token, and nothing else. No geometry, so no GIS.
"""
from _shared.settings_base import base_settings

globals().update(
    base_settings(
        service="identity",
        installed_apps=["identity.api"],
    )
)

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
