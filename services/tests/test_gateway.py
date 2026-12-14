"""Tests for the Gateway's own HTTP boundary.

ADR-0005 made RLS the security boundary between modules; ADR 0014 moved that
boundary here. So request-level authentication and authorization are this
surface's own responsibility, not a side effect of a database policy, and the
tests below are at the Gateway's HTTP boundary — the seam the issue names.

No database: the Gateway owns no schema. Nothing here may reach Postgres.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# A stand-in for the identity service, on an ephemeral port. Not a mock: the
# Gateway must really cross the network to ask whether an account is blocked,
# because the behaviour under test is what happens when that crossing fails.
identity_state = {"blocked": False, "mode": "ok"}


class _Identity(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - BaseHTTPRequestHandler's own spelling
        mode = identity_state["mode"]
        # Only the contracted path. A stand-in that answers anything lets a
        # wrong URL in the client module pass every test and fail in
        # production, where the real service 404s.
        if not re.fullmatch(r"/internal/accounts/[^/]+/status", self.path):
            self._body(404, b'{"detail": "no such path"}')
            return
        if mode == "hang":
            time.sleep(2)
            self._body(200, b'{"is_blocked": false}')
        elif mode == "error":
            self._body(500, b'{"detail": "boom"}')
        elif mode == "garbage":
            self._body(200, b"<html>not json</html>")
        elif mode == "silent":
            self._body(200, b"{}")
        else:
            self._body(
                200,
                json.dumps({"is_blocked": identity_state["blocked"]}).encode(),
            )

    def _body(self, status, payload):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


identity = ThreadingHTTPServer(("127.0.0.1", 0), _Identity)
threading.Thread(target=identity.serve_forever, daemon=True).start()

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
os.environ.setdefault("SESSION_TOKEN_KEY", "test-signing-key")
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "testserver")
os.environ["IDENTITY_BASE_URL"] = f"http://127.0.0.1:{identity.server_address[1]}"
os.environ["IDENTITY_TIMEOUT_SECONDS"] = "0.3"
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

import django  # noqa: E402
import jsonschema  # noqa: E402
import yaml  # noqa: E402

django.setup()

from django.test import Client  # noqa: E402
from django.urls import get_resolver  # noqa: E402

from _shared.session_token import issue_access_token  # noqa: E402
from django.conf import settings  # noqa: E402
from django.core.exceptions import ImproperlyConfigured  # noqa: E402
from django.db import connection  # noqa: E402

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


client = Client()

print("\n=== 1. nothing is open by default ===")
response = client.get("/api/v1/me")
check("an unauthenticated request is refused with 401, not served",
      response.status_code == 401, f"got {response.status_code}")

print("\n=== 2. the Reviewer Console is not reachable from here ===")
# ARCHITECTURE.md §4 / MELK-0025: the Console is a separate surface on its own
# network scope. The risk this guards is not today's URL list — it is someone
# adding a review route here next month, so the assertion is on the whole
# resolved surface, not on a handful of invented paths.
FORBIDDEN = (
    "review", "reviewer", "console", "document", "evidence", "verification",
    "مراجعة", "admin",
)


def declared_routes(resolver, prefix=""):
    found = []
    for entry in resolver.url_patterns:
        pattern = prefix + str(entry.pattern)
        if hasattr(entry, "url_patterns"):
            found.extend(declared_routes(entry, pattern))
        else:
            found.append(pattern)
    return found


routes = declared_routes(get_resolver())
offending = [
    r for r in routes if any(word in r.lower() for word in FORBIDDEN)
]
check("no route on the public Gateway touches the review surface",
      offending == [], f"found {offending}")
check("the Gateway does declare routes, so the check above is not vacuous",
      routes != [], f"routes={routes}")

print("\n=== 3. a valid token is admitted ===")
identity_state.update(blocked=False, mode="ok")
token = issue_access_token("11111111-1111-1111-1111-111111111111")
response = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
check("a valid token is served, not refused",
      response.status_code == 200, f"got {response.status_code} {response.content[:120]}")
check("the answer names the account the token carries",
      response.json().get("account_id") == "11111111-1111-1111-1111-111111111111",
      repr(response.content[:120]))
# Kept for case 12: the contract is measured against this, the actual bytes the
# server produced, and never against an example written by hand.
served_body = response.json()

print("\n=== 4. a token nobody signed ===")
forged = token[:-4] + ("aaaa" if not token.endswith("aaaa") else "bbbb")
response = client.get("/api/v1/me", headers={"authorization": f"Bearer {forged}"})
check("an altered signature is refused with 401",
      response.status_code == 401, f"got {response.status_code}")
check("the refusal does not say which part of the token was wrong",
      "signature" not in response.content.decode().lower(),
      response.content.decode()[:120])

print("\n=== 5. a token past its expiry ===")
stale = issue_access_token("11111111-1111-1111-1111-111111111111", ttl_seconds=-1)
response = client.get("/api/v1/me", headers={"authorization": f"Bearer {stale}"})
check("an expired token is refused with 401", response.status_code == 401,
      f"got {response.status_code}")
check("expiry is said plainly, so the client refreshes instead of signing in again",
      "expired" in response.content.decode().lower(), response.content.decode()[:120])

print("\n=== 6. the wrong scheme ===")
response = client.get("/api/v1/me", headers={"authorization": "Basic abc123"})
check("a non-Bearer credential is refused with 401",
      response.status_code == 401, f"got {response.status_code}")
check("and the refusal says what was expected, not just 'invalid'",
      "bearer" in response.content.decode().lower(),
      response.content.decode()[:140])

print("\n=== 7. a ban takes effect on the next request, not at expiry ===")
# `01-registration-identity/spec.md` story 18: the ban must not wait for the
# session to run out. The same token is used twice, and only identity's answer
# changes between them.
identity_state.update(blocked=False, mode="ok")
first = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
identity_state.update(blocked=True)
second = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
check("the same token was admitted before the ban", first.status_code == 200,
      f"got {first.status_code}")
check("and refused with 403 after it, without the token changing",
      second.status_code == 403, f"got {second.status_code}")
check("403 not 401: signing in again would not help",
      second.status_code != 401, f"got {second.status_code}")

print("\n=== 8. identity says something unusable ===")
for mode, label in (("hang", "does not answer in time"),
                    ("error", "answers 500"),
                    ("garbage", "answers with something that is not JSON")):
    identity_state.update(blocked=False, mode=mode)
    response = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
    check(f"identity {label} -> 503, a defined answer and not a generic 500",
          response.status_code == 503, f"got {response.status_code}")
    check(f"identity {label} -> nobody is let through",
          response.status_code != 200, f"got {response.status_code}")

print("\n=== 8b. identity answers without saying anything about the ban ===")
# The field is absent, so the Gateway does not know. An absent answer must not
# read as "not blocked": that is how a ban quietly stops being enforced.
identity_state.update(blocked=False, mode="silent")
response = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
check("a missing is_blocked field does not open the door",
      response.status_code != 200, f"got {response.status_code}")

print("\n=== 8c. a token from a future format ===")
# `00-product-spec/spec.md` §الحدّ asks the same of event contracts: a payload
# on an unsupported version is refused out loud, not ignored quietly.
import json as _json  # noqa: E402

from _shared import session_token as _st  # noqa: E402

_payload = _json.dumps(
    {"v": 99, "sub": "11111111-1111-1111-1111-111111111111",
     "exp": int(time.time()) + 900},
    separators=(",", ":"), sort_keys=True,
).encode()
future = f"{_st._b64(_payload)}.{_st._sign(_payload)}"
identity_state.update(blocked=False, mode="ok")
response = client.get("/api/v1/me", headers={"authorization": f"Bearer {future}"})
check("a correctly signed token on an unsupported version is still refused",
      response.status_code == 401, f"got {response.status_code}")

print("\n=== 9. identity is gone entirely ===")
identity_state.update(mode="ok")
identity.shutdown()
response = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
check("a refused connection becomes 503, not a traceback",
      response.status_code == 503, f"got {response.status_code}")
check("the answer names the dependency that failed, not the internals",
      "identity" in response.content.decode().lower(),
      response.content.decode()[:160])

print("\n=== 10. the Gateway owns no state ===")
# Django does not leave DATABASES empty: it fills in the dummy backend, which
# raises on any query. That is stronger than an empty dict, so the assertion is
# on what happens if code here ever tries to read a row.
check("the configured backend is the dummy one, which cannot reach Postgres",
      settings.DATABASES["default"]["ENGINE"] == "django.db.backends.dummy",
      repr(settings.DATABASES["default"]["ENGINE"]))
query_error = None
try:
    with connection.cursor() as cursor:
        cursor.execute("select 1")
except Exception as exc:  # noqa: BLE001 - any refusal is the point
    query_error = exc
check("a query from this surface raises instead of quietly finding a database",
      isinstance(query_error, ImproperlyConfigured), f"got {query_error!r}")
check("the identity middleware is absent: there is no connection to set it on",
      "_shared.db_identity.DbIdentityMiddleware" not in settings.MIDDLEWARE)
check("django.contrib.admin is not installed (MELK-0025)",
      "django.contrib.admin" not in settings.INSTALLED_APPS)

print("\n=== 10b. a surface with no signing key refuses to start ===")
# A blank key would make every forged token verify. Caught at start-up rather
# than per request: a misconfiguration should stop a deploy, not turn into a
# 500 on every call afterwards.
boot = subprocess.run(
    [sys.executable, "-c", "import django; django.setup()"],
    capture_output=True, text=True,
    env={**os.environ, "SESSION_TOKEN_KEY": "",
         "DJANGO_SETTINGS_MODULE": "config.settings",
         "PYTHONPATH": os.environ.get("PYTHONPATH", "")},
)
check("the process refuses to start without a signing key",
      boot.returncode != 0, f"exited {boot.returncode}")
check("and says which setting is missing",
      "SESSION_TOKEN_KEY" in boot.stderr, boot.stderr[-200:])

print("\n=== 11. the probes on a surface with no schema ===")
# Readiness must not be answered by asking a neighbour (_shared/health.py: a
# readiness probe that depends on a neighbour turns one outage into a cascade),
# and there is no schema of its own to check either. So for this surface
# readiness means: the process is up and its configuration loaded.
response = client.get("/healthz")
check("liveness answers 200", response.status_code == 200, f"got {response.status_code}")
check("liveness names the surface", response.json().get("service") == "gateway",
      repr(response.content[:120]))
response = client.get("/readyz")
check("readiness answers 200 on a surface that owns no schema",
      response.status_code == 200, f"got {response.status_code} {response.content[:120]}")
check("readiness does not claim a schema it does not have",
      response.json().get("schema") is None, repr(response.content[:120]))

print("\n=== 12. the served bytes match the deposited contract ===")
# §ت-6 asks for contract tests on real serialization snapshots rather than
# hand-written ones. So the subject here is `served_body` from case 3 — what
# the Gateway actually sent — checked against contracts/openapi.yaml.
contract = yaml.safe_load(
    (Path(__file__).resolve().parents[2] / "contracts" / "openapi.yaml")
    .read_text(encoding="utf-8")
)
account_schema = contract["components"]["schemas"]["Account"]
schema_error = None
try:
    jsonschema.validate(served_body, account_schema)
except jsonschema.ValidationError as exc:
    schema_error = exc
check("the real response validates against the contract's Account schema",
      schema_error is None, str(schema_error)[:200])
# OpenAPI leaves additionalProperties open, so validation alone would not
# notice a field the contract never declared. The client is generated from the
# contract, so an undeclared field is a field no client can read.
undeclared = set(served_body) - set(account_schema["properties"])
check("the response sends no field the contract does not declare",
      undeclared == set(), f"undeclared: {sorted(undeclared)}")
missing = set(account_schema.get("required", [])) - set(served_body)
check("the response sends every field the contract marks required",
      missing == set(), f"missing: {sorted(missing)}")

print(f"\n{ok} passed, {fail} failed")
raise SystemExit(1 if fail else 0)
