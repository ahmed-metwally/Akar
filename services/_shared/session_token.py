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
import uuid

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


# urlsafe_b64decode takes no `validate` argument, so the url-safe alphabet is
# translated to the standard one and validated there. Without validation the
# decoder discards any byte outside the alphabet, and a token can be rewritten
# — insert a `*`, a space or a newline — and still decode to the same payload
# and verify. Each rewrite is a different token string, and that string is what
# a per-token revocation or a per-device logout would be keyed on.
_URLSAFE_TO_STANDARD = str.maketrans("-_", "+/")


def _unb64(text: str) -> bytes:
    padded = text.translate(_URLSAFE_TO_STANDARD) + "=" * (-len(text) % 4)
    return base64.b64decode(padded, validate=True)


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
    # Second lock on the same door: only one spelling of a payload is accepted,
    # so the token string is one-to-one with what it carries. validate=True
    # above already rejects foreign bytes; this also rejects a re-padded or
    # otherwise differently-spelled encoding of the same bytes.
    if _b64(payload) != encoded:
        raise InvalidToken("malformed token")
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
    # An account id is a UUID everywhere in this system, and the interface
    # contract declares the field `format: uuid`. The Gateway serves `sub`
    # straight into that field, so anything else is a contract breach a
    # generated client cannot parse — refused here rather than served as 200.
    try:
        uuid.UUID(account_id)
    except ValueError as exc:
        raise InvalidToken("account in token is not a UUID") from exc
    expiry = claims.get("exp")
    if not isinstance(expiry, int):
        raise InvalidToken("no expiry in token")
    if expiry <= int(time.time()):
        raise ExpiredToken("token expired")
    return account_id
