"""Teaches the schema generator about this surface's own authentication.

Without this the generator cannot describe how a client authenticates, and the
generated client would be built with no way to send a token at all.
"""
from drf_spectacular.extensions import OpenApiAuthenticationExtension


class SessionTokenScheme(OpenApiAuthenticationExtension):
    target_class = "api.authentication.SessionTokenAuthentication"
    name = "sessionToken"

    def get_security_definition(self, auto_schema):
        return {
            "type": "http",
            "scheme": "bearer",
            "description": (
                "The short-lived access token issued by the identity service. "
                "Sent as `Authorization: Bearer <token>`."
            ),
        }
