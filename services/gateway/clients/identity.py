"""The Gateway's one way of talking to `identity`.

One module per inter-service dependency (issue #71, ADR-0005 decision 7): every
call to identity goes through here, so the timeout, the error and the malformed
answer are handled in one place and tested in one place.
"""
from urllib.parse import quote

from django.conf import settings

from _shared.service_client import ServiceClient

SERVICE = "identity"


def _client() -> ServiceClient:
    return ServiceClient(
        service=SERVICE,
        base_url=settings.IDENTITY_BASE_URL,
        timeout=settings.IDENTITY_TIMEOUT_SECONDS,
    )


def account_status(account_id: str) -> dict:
    """Whether this account may still be let in.

    The contract identity serves (issue #65):
        GET /internal/accounts/<id>/status -> {"is_blocked": bool}
    """
    return _client().get_json(f"/internal/accounts/{quote(account_id, safe='')}/status")
