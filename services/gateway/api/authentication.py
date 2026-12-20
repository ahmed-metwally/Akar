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
the service that records bans is in trouble.
"""
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import APIException, AuthenticationFailed, PermissionDenied

from _shared.service_client import DownstreamError
from _shared.session_token import ExpiredToken, InvalidToken, verify_access_token
from clients.identity import account_status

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


class SessionTokenAuthentication(BaseAuthentication):
    """Reads the access token identity issued, then asks whether it still counts."""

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
            account_id = verify_access_token(raw.strip())
        except ExpiredToken:
            raise AuthenticationFailed("the access token has expired") from None
        except InvalidToken:
            raise AuthenticationFailed("the access token is not valid") from None

        # Every request, not only at issue time: a ban must not wait for a
        # session to expire (`01-registration-identity/spec.md` story 18).
        try:
            standing = account_status(account_id)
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
