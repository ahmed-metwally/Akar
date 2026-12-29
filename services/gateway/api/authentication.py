"""Who the caller is, decided at the Gateway.

ADR-0005 made a database policy the boundary between modules. MELK-0014 moved
that boundary here, so an unauthenticated or banned request is refused by this
class — not by a policy further down that may or may not be enforced.

Two refusals that must stay distinguishable to the client:

* 401 — you have not identified yourself, or your token is no longer good.
  Fixed by refreshing or signing in again.
* 403 — you have identified yourself, and you may not come in. Signing in
  again changes nothing.

And one that is neither: if identity cannot be reached, the Gateway does not
know whether this account is banned, so it refuses with 503 and lets nobody
through. Failing open here would mean a ban stops being enforced exactly when
the service that records bans is in trouble. The same holds for Keycloak's
keys (MELK-0042): with none cached and Keycloak unreachable, 503.

The token is Keycloak's (MELK-0042, `.scratch/23-identity-keycloak/` ticket
01), verified against its published keys in `api/tokens.py`. And the account
row is created here on first sight (ticket 04): a verified token for an
account identity has no row for is the first request after registration.
"""
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import APIException, AuthenticationFailed, PermissionDenied

from _shared.service_client import DownstreamError
from api.tokens import ExpiredToken, InvalidToken, KeysUnavailable, verify_access_token
from clients.identity import account_status, provision_account

SCHEME = "Bearer"


class Account:
    """The caller, as far as this surface knows: an id and nothing else.

    Not a Django user: the Gateway has no database and no auth tables, and a
    request must never cause one to be queried here.
    """

    is_authenticated = True

    def __init__(self, account_id: str):
        self.account_id = account_id

    def __str__(self) -> str:
        return self.account_id


class DependencyUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_code = "dependency_unavailable"


def _provision_payload(claims: dict) -> dict:
    """What identity stores from the token — and `sub` only as the row's id."""
    return {
        "account_id": claims["sub"],
        "email": claims.get("email") or "",
        "phone": claims.get("phone") or "",
        "given_name": claims.get("given_name") or "",
        "father_name": claims.get("father_name") or "",
        "grandfather_name": claims.get("grandfather_name") or "",
        "family_name": claims.get("family_name") or "",
        "account_type": claims.get("account_type") or "",
    }


def _standing(account_id: str, claims: dict) -> dict:
    """Is this account blocked — creating its row first if it has none yet."""
    try:
        return account_status(account_id)
    except DownstreamError as exc:
        if getattr(exc, "status", None) != 404:
            raise
    # **مرةً واحدة، ثم يُسأل ثانيةً**: الإنشاءُ لا يقول شيئاً عن الحظر، والسؤالُ
    # بعده هو ما يقرّر. وحسابٌ لا يُنشأ (ادّعاءٌ ناقص) يصير 503 لا دخولاً بلا صفّ.
    provision_account(_provision_payload(claims))
    return account_status(account_id)


class SessionTokenAuthentication(BaseAuthentication):
    """Verifies Keycloak's access token, then asks whether it still counts."""

    def authenticate(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if not header:
            return None
        scheme, _, raw = header.partition(" ")
        # Case-insensitive: RFC 9110 says the scheme is, and
        # contracts/openapi.yaml declares it lowercase. A client built from the
        # contract would otherwise be locked out by the capital letter.
        if scheme.lower() != SCHEME.lower() or not raw.strip():
            raise AuthenticationFailed("expected an Authorization: Bearer token")

        try:
            claims = verify_access_token(raw.strip())
        except ExpiredToken:
            raise AuthenticationFailed("the access token has expired") from None
        except InvalidToken:
            raise AuthenticationFailed("the access token is not valid") from None
        except KeysUnavailable as exc:
            raise DependencyUnavailable(
                "keycloak could not be reached and its signing keys are not "
                "cached, so this request cannot be authorised"
            ) from exc
        account_id = claims["sub"]

        # Every request, not only at issue time: a ban must not wait for a
        # session to expire (`01-registration-identity/spec.md` story 18).
        try:
            standing = _standing(account_id, claims)
        except DownstreamError as exc:
            raise DependencyUnavailable(
                f"{exc.service} could not be reached ({exc.reason}), "
                "so this request cannot be authorised"
            ) from exc

        if standing.get("is_blocked") is not False:
            # Anything that is not an explicit False is treated as blocked: a
            # missing or unexpected field must not become an open door.
            raise PermissionDenied("this account is blocked")

        return (Account(account_id), raw)

    def authenticate_header(self, request):
        # Returning a challenge is what makes DRF answer 401 instead of 403.
        return SCHEME
