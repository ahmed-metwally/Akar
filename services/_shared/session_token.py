"""The access-token format, shared by whoever issues it and whoever checks it.

The session is decided in `.scratch/01-registration-identity/spec.md` §الجلسة:
a short-lived access token carrying the account id, plus a refresh token. This
module is only the format, and it lives in `_shared` because two services hold
opposite ends of it — `identity` issues (issue #65) and the Gateway verifies
(issue #71) — and a format agreed in two places drifts.

Why signed-and-self-describing rather than a lookup: the Gateway owns no
database, so it cannot resolve an opaque token by itself. It therefore has to
be able to read the account id out of the token and verify that nobody wrote
it. That is all this format does — and deliberately no more. It does NOT say
whether the account is still allowed in: the same spec requires `is_blocked`
to be checked on every request, not at issue time, so a token that verifies
is a claim about identity and never about permission.

The signature is HMAC-SHA256 from the standard library. A JWT library would
add a dependency to vet and keep current for a format we would still have to
constrain ourselves, since JWT's alg field is itself a known footgun.
"""
import base64
import hashlib
import hmac
import json
import time

from django.conf import settings

VERSION = 1


class InvalidToken(Exception):
    """The token was not issued by us, or has been altered."""


class ExpiredToken(Exception):
    """The token was ours and is past its expiry.

    Separate from InvalidToken so the client can be told to refresh rather
    than to sign in again: only one of the two is fixed by a refresh token.
    """


def _key() -> bytes:
    key = getattr(settings, "SESSION_TOKEN_KEY", "")
    if not key:
        # Loud, not a weak default: a blank signing key would make every
        # forged token valid.
        raise RuntimeError("SESSION_TOKEN_KEY is not configured")
    return key.encode()


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload: bytes) -> str:
    return _b64(hmac.new(_key(), payload, hashlib.sha256).digest())


def issue_access_token(account_id: str, ttl_seconds: int = 900) -> str:
    payload = json.dumps(
        {"v": VERSION, "sub": account_id, "exp": int(time.time()) + ttl_seconds},
        separators=(",", ":"),
        sort_keys=True,
    ).encode()
    return f"{_b64(payload)}.{_sign(payload)}"


def verify_access_token(token: str) -> str:
    """Return the account id the token carries, or raise."""
    encoded, _, signature = token.partition(".")
    if not encoded or not signature:
        raise InvalidToken("malformed token")
    try:
        payload = _unb64(encoded)
    except Exception as exc:  # noqa: BLE001 - any decoding failure is the same
        raise InvalidToken("malformed token") from exc
    # compare_digest, not ==: an early-exit comparison leaks the signature one
    # byte at a time to anyone who can time the response.
    if not hmac.compare_digest(_sign(payload), signature):
        raise InvalidToken("bad signature")
    try:
        claims = json.loads(payload)
    except ValueError as exc:
        raise InvalidToken("malformed payload") from exc
    if claims.get("v") != VERSION:
        raise InvalidToken("unsupported token version")
    account_id = claims.get("sub")
    if not isinstance(account_id, str) or not account_id:
        raise InvalidToken("no account in token")
    expiry = claims.get("exp")
    if not isinstance(expiry, int):
        raise InvalidToken("no expiry in token")
    if expiry <= int(time.time()):
        raise ExpiredToken("token expired")
    return account_id
