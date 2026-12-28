"""The Gateway's one way of talking to Keycloak's token endpoint (MELK-0042).

Only the authorization-code exchange lives here. The keys used to verify a
token are fetched in `api/tokens.py`, which caches them; this module is the
one call that holds the client secret, so the web client never does.

Keycloak's own error answers are not relayed: `invalid_grant` says whether a
code was wrong, used or expired, and the browser has no use for the difference.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

from _shared.service_client import DownstreamUnavailable

SERVICE = "keycloak"
_MAX_BYTES = 64 * 1024


class GrantRejected(Exception):
    """Keycloak answered, and refused the code: wrong, used, expired or forged."""


def token_url() -> str:
    return f"{settings.KEYCLOAK_INTERNAL_URL}/protocol/openid-connect/token"


def exchange_code(*, code: str, code_verifier: str, redirect_uri: str) -> dict:
    """Authorization code + PKCE verifier -> Keycloak's token answer."""
    form = urllib.parse.urlencode({
        "grant_type": "authorization_code",
        "code": code,
        "code_verifier": code_verifier,
        "redirect_uri": redirect_uri,
        "client_id": settings.KEYCLOAK_CLIENT_ID,
        "client_secret": settings.KEYCLOAK_CLIENT_SECRET,
    }).encode("ascii")
    request = urllib.request.Request(
        token_url(), data=form, method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded",
                 "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=settings.KEYCLOAK_TIMEOUT_SECONDS) as r:
            raw = r.read(_MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        status = exc.code
        exc.close()
        # 400 is the spec's answer for a bad grant (RFC 6749 §5.2); 401 is a bad
        # client secret — ours, not the visitor's, so it is a 503 and not a refusal.
        if status == 400:
            raise GrantRejected("the authorization code was not accepted") from None
        raise DownstreamUnavailable(SERVICE, "status", f"HTTP {status}", status=status) from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise DownstreamUnavailable(SERVICE, "unreachable", str(exc)) from exc
    if len(raw) > _MAX_BYTES:
        raise DownstreamUnavailable(SERVICE, "malformed", "token answer too large")
    try:
        answer = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise DownstreamUnavailable(SERVICE, "malformed", "token answer is not JSON") from exc
    if not isinstance(answer, dict) or not answer.get("access_token"):
        raise DownstreamUnavailable(SERVICE, "malformed", "no access_token in the answer")
    return answer
