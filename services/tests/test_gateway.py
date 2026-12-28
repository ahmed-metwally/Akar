"""Tests for the Gateway's own HTTP boundary.

ADR-0005 made RLS the security boundary between modules; MELK-0014 moved that
boundary here. So request-level authentication and authorization are this
surface's own responsibility, not a side effect of a database policy, and the
tests below are at the Gateway's HTTP boundary — the seam the issue names.

No database: the Gateway owns no schema. Nothing here may reach Postgres.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# A stand-in for the identity service, on an ephemeral port. Not a mock: the
# Gateway must really cross the network to ask whether an account is blocked,
# because the behaviour under test is what happens when that crossing fails.
identity_state = {"blocked": False, "mode": "ok",
                  # حساباتٌ بلا صفٍّ بعد (أولُ دخولٍ بـKeycloak)، وما وصل لإنشائها.
                  "unprovisioned": set(), "provisioned": []}


class _Identity(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - BaseHTTPRequestHandler's own spelling
        mode = identity_state["mode"]
        # Only the contracted path. A stand-in that answers anything lets a
        # wrong URL in the client module pass every test and fail in
        # production, where the real service 404s.
        detail = re.fullmatch(r"/internal/accounts/([^/]+)", self.path)
        if detail:
            # الاسمُ والنوعُ لـ`/me` (صفحةُ الحساب). **و`detail_down` يُسقطه وحدَه**:
            # الحظرُ يُجاب فيُقبَل الرمز، ثم يسقط ما بعده — وهذا ما يُختبر.
            if identity_state.get("detail_down"):
                self._body(500, b'{"detail": "boom"}')
                return
            self._body(200, json.dumps({
                "account_id": detail.group(1),
                "name": {"given": "سلمى", "father": "محمود",
                         "grandfather": "فؤاد", "family": "الشربيني"},
                "display_name": "سلمى محمود فؤاد الشربيني",
                "account_type": "owner",
            }).encode())
            return
        status_path = re.fullmatch(r"/internal/accounts/([^/]+)/status", self.path)
        if not status_path:
            self._body(404, b'{"detail": "no such path"}')
            return
        if status_path.group(1) in identity_state["unprovisioned"]:
            self._body(404, b'{"detail": "no such account"}')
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

    def do_POST(self):  # noqa: N802 - BaseHTTPRequestHandler's own spelling
        # إنشاءُ الصفّ عند أول دخول (MELK-0042 · تذكرة 04) — المسارُ المتعاقَدُ وحدَه.
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        if self.path != "/internal/accounts":
            self._body(404, b'{"detail": "no such path"}')
            return
        body = json.loads(raw.decode("utf-8"))
        identity_state["provisioned"].append(body)
        identity_state["unprovisioned"].discard(body.get("account_id"))
        self._body(201, json.dumps({"account_id": body.get("account_id"),
                                    "created": True}).encode())

    def _body(self, status, payload):
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except ConnectionError:  # the caller gave up first, as the test asked
            return

    def log_message(self, *args):
        pass


class _QuietServer(ThreadingHTTPServer):
    """A client that gives up mid-answer is the point of several tests here.

    The stand-in then writes to a socket the caller has already closed. On
    Windows that raises ConnectionAbortedError (WinError 10053) and
    socketserver prints a full traceback — into a run where every single check
    passed. The traceback is not a failure, and a green run that prints one
    teaches its reader to ignore tracebacks, which is how a real one gets
    missed. Any other error still prints.
    """

    def handle_error(self, request, client_address):
        if issubclass(sys.exc_info()[0] or Exception, ConnectionError):
            return
        super().handle_error(request, client_address)


identity = _QuietServer(("127.0.0.1", 0), _Identity)
threading.Thread(target=identity.serve_forever, daemon=True).start()


# بديلٌ لـKeycloak (MELK-0042): مفاتيحُ JWKS ونقطةُ تبادل الرمز. **ومفاتيحُ الاختبار
# تُولَّد هنا** — بلا شبكةٍ ولا Keycloak حقيقيّ في الطقم (تذكرة 02).
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402
import jwt  # noqa: E402

SIGNING_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
KID = "test-kid-1"


def _public_jwk(key, kid):
    entry = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    entry.update(kid=kid, use="sig", alg="RS256")
    return entry


keycloak_state = {"mode": "ok", "jwks_hits": 0, "token_mode": "ok", "last_form": None}


class _Keycloak(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        if self.path != "/realms/melk/protocol/openid-connect/certs":
            self._body(404, b'{"error": "not found"}')
            return
        keycloak_state["jwks_hits"] += 1
        if keycloak_state["mode"] == "down":
            self._body(503, b'{"error": "down"}')
            return
        self._body(200, json.dumps({"keys": [_public_jwk(SIGNING_KEY, KID)]}).encode())

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("ascii") if length else ""
        if self.path != "/realms/melk/protocol/openid-connect/token":
            self._body(404, b'{"error": "not found"}')
            return
        from urllib.parse import parse_qs
        keycloak_state["last_form"] = {k: v[0] for k, v in parse_qs(raw).items()}
        mode = keycloak_state["token_mode"]
        if mode == "invalid_grant":
            self._body(400, b'{"error": "invalid_grant", "error_description": "Code not valid"}')
        elif mode == "down":
            self._body(500, b'{"error": "boom"}')
        else:
            self._body(200, json.dumps({
                "access_token": "issued-access-token", "expires_in": 900,
                "refresh_token": "never-relayed", "id_token": "issued-id-token",
                "token_type": "Bearer",
            }).encode())

    def _body(self, status, payload):
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except ConnectionError:
            return

    def log_message(self, *args):
        pass


keycloak = _QuietServer(("127.0.0.1", 0), _Keycloak)
threading.Thread(target=keycloak.serve_forever, daemon=True).start()
ISSUER = f"http://127.0.0.1:{keycloak.server_address[1]}/realms/melk"
AUDIENCE = "melk-gateway"


# بديلٌ لخدمة `analytics` (MELK-0051). **وما يُحفظ هنا هو الحمولةُ كما وصلت** —
# لأن ما يُفحَص ليس أن النداء وقع، بل **ماذا حمل**: عنوانٌ يأتي من الطلب لا من
# الجسم، وترويسةٌ مزوَّرةٌ لا تُقرأ ما لم تُسمَّ.
analytics_state = {"mode": "ok", "last": None}


class _Analytics(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802 - BaseHTTPRequestHandler's own spelling
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        # المسارُ المتعاقَدُ عليه وحدَه: بديلٌ يُجيب أيَّ مسارٍ يجعل عنواناً خاطئاً
        # في وحدة العميل يمرّ كلَّ اختبار ويسقط في الإنتاج.
        if self.path != "/internal/visit-events":
            self._body(404, b'{"detail": "no such path"}')
            return
        if analytics_state["mode"] == "down":
            self._body(500, b'{"detail": "boom"}')
            return
        try:
            analytics_state["last"] = json.loads(raw.decode("utf-8"))
        except ValueError:
            analytics_state["last"] = None
        self._body(201, json.dumps({
            "visitor_id": "11111111-1111-4111-8111-111111111111",
            "visit_id": "22222222-2222-4222-8222-222222222222",
            "visitor_is_new": True,
            "visit_is_new": True,
            "session_gap_minutes": 30,
        }).encode("utf-8"))

    def _body(self, status, payload):
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except ConnectionError:
            return

    def log_message(self, *args):
        pass


analytics = _QuietServer(("127.0.0.1", 0), _Analytics)
threading.Thread(target=analytics.serve_forever, daemon=True).start()

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
os.environ["KEYCLOAK_ISSUER"] = ISSUER
os.environ["KEYCLOAK_AUDIENCE"] = AUDIENCE
os.environ["KEYCLOAK_CLIENT_ID"] = "melk-web"
os.environ["KEYCLOAK_CLIENT_SECRET"] = "test-client-secret"
os.environ["KEYCLOAK_TIMEOUT_SECONDS"] = "0.5"
os.environ.pop("KEYCLOAK_INTERNAL_URL", None)
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "testserver")
os.environ["IDENTITY_BASE_URL"] = f"http://127.0.0.1:{identity.server_address[1]}"
os.environ["IDENTITY_TIMEOUT_SECONDS"] = "0.3"
os.environ["ANALYTICS_BASE_URL"] = f"http://127.0.0.1:{analytics.server_address[1]}"
os.environ["ANALYTICS_TIMEOUT_SECONDS"] = "0.5"
# **بلا ضبطٍ بقصد**: الافتراضُ ألّا تُقرأ ترويسةُ عنوانٍ، والقسمُ ١١ج يُثبته.
os.environ.pop("TRUSTED_CLIENT_IP_HEADER", None)
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

import django  # noqa: E402
import jsonschema  # noqa: E402
import yaml  # noqa: E402

django.setup()

from django.test import Client, override_settings  # noqa: E402

from api.tokens import keys as key_cache  # noqa: E402
from django.conf import settings  # noqa: E402
from django.core.exceptions import ImproperlyConfigured  # noqa: E402
from django.db import connection  # noqa: E402

ok = fail = 0


GOOD_SUB = "11111111-1111-1111-1111-111111111111"


def mint(sub=GOOD_SUB, *, key=None, kid=KID, alg="RS256", drop=(), ttl=900, **claims):
    """رمزٌ بشكل رمز وصول Keycloak، موقَّعٌ بمفتاح الاختبار — أو بما يُطلب كسرُه."""
    now = int(time.time())
    body = {"iss": ISSUER, "aud": [AUDIENCE, "account"], "sub": sub, "typ": "Bearer",
            "azp": "melk-web", "iat": now, "exp": now + ttl,
            "email": "salma@example.com", "phone": "01012345678",
            "given_name": "سلمى", "father_name": "محمود",
            "grandfather_name": "فؤاد", "family_name": "الشربيني",
            "account_type": "owner", **claims}
    for name in drop:
        body.pop(name, None)
    headers = {"kid": kid} if kid is not None else {}
    return jwt.encode(body, key if key is not None else SIGNING_KEY,
                      algorithm=alg, headers=headers)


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
# network scope. The risk is not today's URL list — it is a review route added
# here next month.
#
# So the guard is an allow-list over the deposited contract, not a word-list of
# forbidden names: a denylist only catches the names someone thought of, and
# `/api/v1/queue/<id>/decide` is a review route that passes any of them. An
# allow-list fails on *any* new path, so adding one is a deliberate act that
# shows up in this file and in the contract diff together.
#
# And it reads `contracts/openapi.yaml`, a file in the repository, rather than
# Django's URL resolver: `01-registration-identity/spec.md` §قرارات الاختبار
# allows external behaviour only, and the contract is this surface's published
# external description.
CONTRACT = yaml.safe_load(
    (Path(__file__).resolve().parents[2] / "contracts" / "openapi.yaml")
    .read_text(encoding="utf-8")
)
EXPECTED_PATHS = {
    "/api/v1/me",
    # مسارُ القراءة العام (تذكرة 01). ثلاثةٌ لا أكثر، ولا مسارَ لوحة مراجعةٍ
    # بينها ولا مسارٌ داخليّ: الوحدةُ خلف الـ Gateway تخدم `/internal/...`
    # ولا يُوجَّه من الخارج (MELK-0025).
    "/api/v1/listings",
    "/api/v1/listings/search",
    "/api/v1/listings/{listing_id}",
    # بايتاتُ الصورة (تذكرة 255): **عامّةٌ كالفهرس الذي تظهر فيه** — بطاقةٌ في
    # صفحةٍ تُفهرَس لا يمكن أن تطلب صورتَها خلف مصادقة. والصلاحيةُ في سياسة
    # القاعدة: صورةُ إعلانٍ غيرِ منشورٍ لا تُرجَع ولو عُرف معرّفُها.
    "/api/v1/listings/{listing_id}/photos/{photo_id}",
    # رقمُ واتساب (تذكرة 263): **خلف المصادقة وحدَه** — وهو المسارُ الوحيد
    # هنا الذي ليس عامّاً. MELK-0008 يسمح بواتساب ويشترط «أن لا يُعرض الرقمُ
    # افتراضياً»، ومسارٌ عامٌّ يُفرغ الفهرسَ أرقاماً في طلباتٍ متتابعة.
    "/api/v1/listings/{listing_id}/contact",
    # شجرةُ مصر الإدارية (MELK-0038 · MELK-0040): عامّةٌ كخلاصة الإعلانات، لأنها ما
    # يُبنى منه التصفُّحُ وفتاتُ الخبز — وصفحةٌ خلف تسجيلِ دخولٍ لا تُفهرَس
    # (MELK-0029). ولا تكشف شيئاً: أسماءُ قرى مصر مرجعٌ عام.
    "/api/v1/areas",
    "/api/v1/areas/shapes",
    "/api/v1/areas/with-listings",
    # قياسُ الزيارة (MELK-0051): **عامٌّ بقصدٍ معلن** لأن أكثرَ ما يُقاس زيارةُ
    # من لم يسجّل، وهي قناةُ الاكتساب كلُّها (MELK-0029). **وكتابةٌ فقط**: لا
    # مسارَ قراءةٍ هنا ولا في الخدمة خلفه — دورُها لا يملك `select` على ما يكتب
    # (MELK-0025). ولا مسارَ ربطٍ بحساب: الربطُ في مسار تسجيل الدخول، لأن نقطةً
    # عامّةً تربط زائراً بحسابٍ تجعل أيَّ أحدٍ ينسب تصفُّحَه إلى حسابِ غيره.
    "/api/v1/visits",
    # الجلسة (MELK-0042): رمزُ تفويضٍ من Keycloak ← رمزُ وصول. **غيرُ مُصادَقٍ
    # بقصد** لأنه الطريقُ إلى الرمز. والتسجيلُ صفحةُ Keycloak، فلا نقطةَ له هنا —
    # **ونقطتا الرمز لمرةٍ (`registration/start` و`verify`) سقطتا**: القرارُ ألغى الـOTP.
    "/api/v1/session",
}
declared = set(CONTRACT["paths"])
check("the published surface is exactly the paths this test expects",
      declared == EXPECTED_PATHS,
      f"declared={sorted(declared)} expected={sorted(EXPECTED_PATHS)}")
check("and it is not empty, so the check above is not vacuous",
      declared != set(), "no paths in the contract")

# What this does not close, said plainly: drf-spectacular documents DRF views,
# so a plain Django view added straight to the urlconf would appear in neither
# the contract nor this allow-list, and the 404 probes below only cover names
# somebody thought of. Closing that needs the URL resolver, which
# `01-registration-identity/spec.md` §قرارات الاختبار rules out. The residual
# gap is therefore a plain Django view on the Gateway — and a reviewer reading
# `config/urls.py` is what catches it, as MELK-0028 says of the checker itself.
#
# Evidence at the boundary as well: the Console's own shapes answer 404 here.
for console_path in (
    "/api/v1/reviews", "/api/v1/review-queue", "/api/v1/queue/1/decide",
    "/api/v1/verification/documents/1", "/api/v1/evidence/1", "/admin/",
):
    response = client.get(console_path)
    check(f"{console_path} is not served by the Gateway",
          response.status_code == 404, f"got {response.status_code}")

print("\n=== 3. a valid token is admitted ===")
identity_state.update(blocked=False, mode="ok")
token = mint()
response = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
check("a valid token is served, not refused",
      response.status_code == 200, f"got {response.status_code} {response.content[:120]}")
check("the answer names the account the token carries",
      response.json().get("account_id") == "11111111-1111-1111-1111-111111111111",
      repr(response.content[:120]))
check("ومعه الاسمُ الرباعيُّ ونوعُ الحساب من identity",
      response.json().get("display_name") == "سلمى محمود فؤاد الشربيني"
      and response.json().get("name", {}).get("family") == "الشربيني"
      and response.json().get("account_type") == "owner",
      repr(response.content[:200]))
identity_state["detail_down"] = True
response_down = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
identity_state["detail_down"] = False
check("وقراءةُ الحساب الساقطة ⇒ 503 معلنةٌ لا 500",
      response_down.status_code == 503, f"got {response_down.status_code}")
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
# أبعدُ من سماحية الساعة (`LEEWAY_SECONDS`)، وإلا قُبل بحقّ.
stale = mint(ttl=-120)
response = client.get("/api/v1/me", headers={"authorization": f"Bearer {stale}"})
check("an expired token is refused with 401", response.status_code == 401,
      f"got {response.status_code}")
check("expiry is said plainly, so the client signs in again instead of reporting a forgery",
      "expired" in response.content.decode().lower(), response.content.decode()[:120])

print("\n=== 6. the wrong scheme ===")
response = client.get("/api/v1/me", headers={"authorization": "Basic abc123"})
check("a non-Bearer credential is refused with 401",
      response.status_code == 401, f"got {response.status_code}")
check("and the refusal says what was expected, not just 'invalid'",
      "bearer" in response.content.decode().lower(),
      response.content.decode()[:140])
# RFC 9110 makes the scheme case-insensitive, and contracts/openapi.yaml
# declares it lowercase (`scheme: bearer`). A client that takes the literal
# value from the contract, or a proxy that normalises the header, must not be
# locked out by the capital letter.
identity_state.update(blocked=False, mode="ok")
for spelling in ("bearer", "BEARER", "bEaReR"):
    response = client.get(
        "/api/v1/me", headers={"authorization": f"{spelling} {token}"}
    )
    check(f"a valid token sent as {spelling!r} is accepted",
          response.status_code == 200, f"got {response.status_code}")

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

print("\n=== 8c. correctly signed tokens that still must not be accepted ===")
# Signed with the real test key, so only the claims are wrong. The first case
# proves the minting helper can produce something that IS accepted — or every
# refusal below would pass for the wrong reason. `iss` and `aud` were never
# checked under the shared key (it carried neither), so those are new coverage
# (ticket 02), not moved coverage.
identity_state.update(blocked=False, mode="ok")
response = client.get("/api/v1/me", headers={"authorization": f"Bearer {mint()}"})
check("the independently minted well-formed token is accepted",
      response.status_code == 200, f"got {response.status_code}")

for label, bad in (
    ("a foreign issuer", mint(iss="http://127.0.0.1:1/realms/other")),
    ("an issuer differing only by a trailing slash", mint(iss=ISSUER + "/")),
    ("a foreign audience", mint(aud=["account"])),
    ("no audience at all", mint(drop=("aud",))),
    ("no account in the token", mint(drop=("sub",))),
    ("an account that is not a UUID", mint(sub="not-a-uuid")),
    ("an expiry that is text, not a number", mint(exp="9999999999")),
    ("no expiry at all", mint(drop=("exp",))),
    ("an ID token, not an access token", mint(typ="ID")),
    ("a refresh token, not an access token", mint(typ="Refresh")),
):
    response = client.get("/api/v1/me", headers={"authorization": f"Bearer {bad}"})
    check(f"a correctly signed token with {label} is refused",
          response.status_code == 401, f"got {response.status_code}")

# **والخوارزميةُ من قائمتنا لا من الرأس.** الثغرتان المعروفتان في JWT: `none`،
# وHS256 يُتحقَّق منه بالمفتاح العامّ نفسِه سرّاً — وهو منشورٌ في JWKS لأيِّ أحد.
from cryptography.hazmat.primitives import serialization  # noqa: E402

public_pem = SIGNING_KEY.public_key().public_bytes(
    serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
header_b64 = base64.urlsafe_b64encode(
    json.dumps({"alg": "HS256", "kid": KID, "typ": "JWT"}).encode()).rstrip(b"=")
payload_b64 = mint().split(".")[1].encode()
confused = header_b64 + b"." + payload_b64
confused_sig = base64.urlsafe_b64encode(
    hmac.new(public_pem, confused, hashlib.sha256).digest()).rstrip(b"=")
unsigned_header = base64.urlsafe_b64encode(
    json.dumps({"alg": "none", "kid": KID}).encode()).rstrip(b"=")
for label, bad in (
    ("HS256 keyed with the published public key",
     (confused + b"." + confused_sig).decode()),
    ("alg none and no signature", (unsigned_header + b"." + payload_b64 + b".").decode()),
    ("alg none and a leftover signature",
     (unsigned_header + b"." + payload_b64 + b"." + confused_sig).decode()),
    ("a valid signature from a key that is not ours, under our key id",
     mint(key=OTHER_KEY)),
    ("no key id in the header", mint(kid=None)),
):
    response = client.get("/api/v1/me", headers={"authorization": f"Bearer {bad}"})
    check(f"a token with {label} is refused with 401",
          response.status_code == 401, f"got {response.status_code}")

print("\n=== 8d. the same token, rewritten ===")
# base64 decoding discards bytes outside its alphabet unless told not to, so a
# token can be rewritten without changing what it decodes to. Each rewrite is a
# different string, and the string is what a per-token revocation or a
# per-device logout (story 15) would be keyed on — so one accepted rewrite
# makes that key unbounded.
identity_state.update(blocked=False, mode="ok")
header_part, payload_part, signature = token.split(".")
for junk in ("*", "!", "%", " ", "\n"):
    # **في الحمولة**: هناك تُقرأ الهوية. وJWS يوقّع النصَّ المرمَّز، فالتوقيعُ هو ما
    # يُسقطه — وهذا القسمُ يبقى ليُمسك صيغةً توقّع ما بعد الفكّ إن عادت يوماً.
    rewritten = f"{header_part}.{payload_part[:6]}{junk}{payload_part[6:]}.{signature}"
    response = client.get(
        "/api/v1/me", headers={"authorization": f"Bearer {rewritten}"}
    )
    check(f"a token rewritten with {junk!r} is refused",
          response.status_code == 401, f"got {response.status_code}")

print("\n=== 8e. Keycloak's keys: warm, cold, and a key nobody knows ===")
# ticket 01's three states, said apart because mixing them reads as a session
# outliving a ban. The cache is reset to model a fresh process.
identity_state.update(blocked=False, mode="ok")
key_cache.clear()
keycloak_state["mode"] = "ok"
warm = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
check("a cold cache fetches the keys once and admits the token",
      warm.status_code == 200, f"got {warm.status_code}")
keycloak_state["mode"] = "down"
hits_before = keycloak_state["jwks_hits"]
still = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
check("with the key cached, Keycloak being down does not lock anybody out",
      still.status_code == 200, f"got {still.status_code}")
check("and the cached key is used without asking Keycloak again",
      keycloak_state["jwks_hits"] == hits_before,
      f"hits {hits_before} -> {keycloak_state['jwks_hits']}")
# **بعد نافذة إعادة الجلب**: داخلها أجاب Keycloak للتوّ بغير هذا المفتاح، فهو 401
# بحقّ (الفحصُ الأخير في هذا القسم). وما يُختبر هنا مفتاحٌ تدوَّر وKeycloak ساقط.
from api import tokens as tokens_module  # noqa: E402
_window = tokens_module.REFETCH_SECONDS
tokens_module.REFETCH_SECONDS = 0
unknown = client.get("/api/v1/me",
                     headers={"authorization": f"Bearer {mint(kid='rotated-kid')}"})
tokens_module.REFETCH_SECONDS = _window
check("a key id not in the cache, with Keycloak down, fails closed with 503",
      unknown.status_code == 503, f"got {unknown.status_code}")
key_cache.clear()
cold = client.get("/api/v1/me", headers={"authorization": f"Bearer {token}"})
check("a cold cache with Keycloak down fails closed with 503",
      cold.status_code == 503, f"got {cold.status_code}")
check("and says Keycloak is the dependency that failed",
      "keycloak" in cold.content.decode().lower(), cold.content.decode()[:160])
check("and does not let the request through", cold.status_code != 200)
keycloak_state["mode"] = "ok"
key_cache.clear()
first_unknown = client.get(
    "/api/v1/me", headers={"authorization": f"Bearer {mint(kid='nobody-kid')}"})
hits_after_first = keycloak_state["jwks_hits"]
for _ in range(5):
    client.get("/api/v1/me", headers={"authorization": f"Bearer {mint(kid='nobody-kid')}"})
check("a key id Keycloak does not publish is refused with 401",
      first_unknown.status_code == 401, f"got {first_unknown.status_code}")
check("and a burst of unknown key ids does not become a burst of calls to Keycloak",
      keycloak_state["jwks_hits"] == hits_after_first,
      f"{hits_after_first} -> {keycloak_state['jwks_hits']}")
key_cache.clear()

print("\n=== 8f. the account row is created at first sign-in, once ===")
# ticket 04: app_user.id = sub. A verified token for an account identity has no
# row for is the first request after registration in Keycloak.
fresh_sub = "22222222-2222-4222-8222-222222222222"
identity_state.update(blocked=False, mode="ok", provisioned=[])
identity_state["unprovisioned"] = {fresh_sub}
first = client.get("/api/v1/me", headers={"authorization": f"Bearer {mint(fresh_sub)}"})
check("the first request of a new account is served, not refused",
      first.status_code == 200, f"got {first.status_code} {first.content[:160]}")
sent = identity_state["provisioned"][0] if identity_state["provisioned"] else {}
check("the row is created under the token's subject as its id",
      sent.get("account_id") == fresh_sub, repr(sent)[:200])
check("with the four name parts, phone, email and type from the token",
      sent.get("given_name") == "سلمى" and sent.get("family_name") == "الشربيني"
      and sent.get("father_name") == "محمود" and sent.get("grandfather_name") == "فؤاد"
      and sent.get("phone") == "01012345678" and sent.get("email") == "salma@example.com"
      and sent.get("account_type") == "owner", repr(sent)[:300])
check("and nothing else from the token — no issuer, no realm (MELK-0042 migration plan)",
      not ({"iss", "realm", "azp", "aud"} & set(sent)), sorted(sent))
client.get("/api/v1/me", headers={"authorization": f"Bearer {mint(fresh_sub)}"})
check("a second request does not create it again",
      len(identity_state["provisioned"]) == 1, f"{len(identity_state['provisioned'])} creations")
identity_state["unprovisioned"] = {fresh_sub}
identity_state["blocked"] = True
banned_new = client.get("/api/v1/me", headers={"authorization": f"Bearer {mint(fresh_sub)}"})
check("creation does not skip the ban check: asked again after it, and 403",
      banned_new.status_code == 403, f"got {banned_new.status_code}")
identity_state.update(blocked=False, provisioned=[])
identity_state["unprovisioned"] = set()

print("\n=== 9. identity is gone entirely ===")
# Pointed at a port that was bound and released, rather than shutting the
# stand-in down: a shutdown here would silently decide what every later case in
# this file is allowed to assume.
identity_state.update(mode="ok")
probe = socket.socket()
probe.bind(("127.0.0.1", 0))
closed_port = probe.getsockname()[1]
probe.close()
with override_settings(IDENTITY_BASE_URL=f"http://127.0.0.1:{closed_port}"):
    response = client.get(
        "/api/v1/me", headers={"authorization": f"Bearer {token}"}
    )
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

print("\n=== 10b. a surface with no issuer or audience refuses to start ===")
# There is no signing secret any more (MELK-0042): the private key is Keycloak's.
# What a blank value would break now is the issuer or audience check — an empty
# audience accepts a token minted for any client of the realm. Caught at
# start-up, so a misconfiguration stops a deploy instead of a 500 per request.
for missing in ("KEYCLOAK_ISSUER", "KEYCLOAK_AUDIENCE", "KEYCLOAK_CLIENT_ID"):
    boot = subprocess.run(
        [sys.executable, "-c", "import django; django.setup()"],
        capture_output=True, text=True,
        env={**os.environ, missing: "",
             "DJANGO_SETTINGS_MODULE": "config.settings",
             "PYTHONPATH": os.environ.get("PYTHONPATH", "")},
    )
    check(f"the process refuses to start without {missing}",
          boot.returncode != 0, f"exited {boot.returncode}")
    check(f"and says {missing} is the missing setting",
          missing in boot.stderr, boot.stderr[-200:])

print("\n=== 10c. a dependency URL with no scheme refuses to start ===")
# One typo in one environment variable — identity.svc for http://identity.svc —
# otherwise passes start-up, answers /readyz with 200, and turns every
# authenticated request into a 500 the contract never declares.
for name, bad in (("IDENTITY_BASE_URL", "identity.svc"),
                  ("IDENTITY_BASE_URL", "identity:8000/"),
                  ("IDENTITY_BASE_URL", ""),
                  ("KEYCLOAK_ISSUER", "localhost:8080/realms/melk"),
                  ("KEYCLOAK_INTERNAL_URL", "keycloak:8080/realms/melk")):
    boot = subprocess.run(
        [sys.executable, "-c", "import django; django.setup()"],
        capture_output=True, text=True,
        env={**os.environ, name: bad,
             "DJANGO_SETTINGS_MODULE": "config.settings",
             "PYTHONPATH": os.environ.get("PYTHONPATH", "")},
    )
    check(f"{name}={bad!r} stops the process at start-up",
          boot.returncode != 0, f"exited {boot.returncode}")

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

print("\n=== 11b. قياسُ الزيارة: عامٌّ بلا مصادقة، والعنوانُ من الطلب ===")
analytics_state["mode"] = "ok"
analytics_state["last"] = None
visit = client.post(
    "/api/v1/visits",
    data=json.dumps({"kind": "search", "area_id": "EG007014",
                     "purpose": "sale", "ip": "1.2.3.4"}),
    content_type="application/json",
    REMOTE_ADDR="41.65.0.9",
    HTTP_X_FORWARDED_FOR="9.9.9.9",
)
check("طلبٌ بلا مصادقةٍ يُقبل (MELK-0029)", visit.status_code == 201,
      f"status={visit.status_code} body={visit.content[:160]!r}")
body = visit.json() if visit.status_code == 201 else {}
check("ويُرجع معرّفَي الزائر والجلسة",
      bool(body.get("visitor_id")) and bool(body.get("visit_id")), str(body))
# **المصدرُ واحد**: عمرُ كعكة الجلسة قيمةٌ في مخطط الخدمة لا رقمٌ في الواجهة.
check("وعمرَ كعكةِ الجلسة", body.get("session_gap_minutes") == 30, str(body))

sent = analytics_state["last"] or {}
# **`ip` في الجسم لا يُصدَّق**: لو صُدِّق لأعلن كلُّ زائرٍ جغرافيةً ليست له.
check("وعنوانُ الجسم المُلفَّق لا يَعبر", sent.get("ip") != "1.2.3.4", str(sent.get("ip")))
check("ونيّةُ البحث تَعبر كما هي",
      sent.get("area_id") == "EG007014" and sent.get("kind") == "search", str(sent))

print("\n=== 11c. وترويسةٌ غيرُ مُسمّاةٍ لا تُقرأ ===")
# ترويسةٌ يُوثَق بها بلا شرطٍ يكتبها الزائرُ بنفسه، فيزوّر جغرافيتَه بسطرٍ في
# `curl`. فبلا ضبطِ `TRUSTED_CLIENT_IP_HEADER` يبقى `REMOTE_ADDR` وحدَه.
check("X-Forwarded-For المزوَّرة مُهمَلة", sent.get("ip") == "41.65.0.9", str(sent.get("ip")))

with override_settings(TRUSTED_CLIENT_IP_HEADER="HTTP_X_FORWARDED_FOR"):
    client.post("/api/v1/visits", data=json.dumps({"kind": "page_view"}),
                content_type="application/json", REMOTE_ADDR="41.65.0.9",
                HTTP_X_FORWARDED_FOR="196.0.0.7, 10.0.0.1")
check("وتُقرأ حين تُسمَّى صراحةً، وأيسرُها هو الزائر",
      (analytics_state["last"] or {}).get("ip") == "196.0.0.7",
      str((analytics_state["last"] or {}).get("ip")))

print("\n=== 11d. ونوعٌ مجهولٌ يُرفض، وجارٌ ساقطٌ يصير 503 لا 500 ===")
bad = client.post("/api/v1/visits", data=json.dumps({"kind": "whatever"}),
                  content_type="application/json")
check("نوعُ حدثٍ خارجَ العقد يُرفض بـ400", bad.status_code == 400,
      f"status={bad.status_code}")

analytics_state["mode"] = "down"
gone = client.post("/api/v1/visits", data=json.dumps({"kind": "page_view"}),
                   content_type="application/json")
# **والقياسُ يسقط ولا تسقط الصفحة**: 500 غيرُ معلنةٍ في العقد تُقرأ عطباً في
# المنصة، و503 معلنةٌ تُقرأ جاراً غائباً.
check("وجارٌ ساقطٌ يصير 503 معلنةً في العقد", gone.status_code == 503,
      f"status={gone.status_code}")
analytics_state["mode"] = "ok"

print("\n=== 11e. the session: Keycloak's code for an access token ===")
VERIFIER = "v" * 43
CALLBACK = "http://localhost:3000/api/auth/callback"
keycloak_state.update(token_mode="ok", last_form=None)
made = client.post("/api/v1/session", data=json.dumps(
    {"code": "the-code", "code_verifier": VERIFIER, "redirect_uri": CALLBACK}),
    content_type="application/json")
check("a code Keycloak accepts becomes 201 with an access token",
      made.status_code == 201 and made.json().get("access_token") == "issued-access-token",
      f"{made.status_code} {made.content[:160]}")
check("with its lifetime and the ID token for sign-out",
      made.json().get("expires_in") == 900 and made.json().get("id_token") == "issued-id-token",
      repr(made.content[:200]))
check("and the refresh token is not handed to the browser",
      "refresh" not in made.content.decode(), made.content.decode()[:200])
form = keycloak_state["last_form"] or {}
check("the exchange carries the PKCE verifier and the client secret, from here only",
      form.get("code_verifier") == VERIFIER and form.get("client_secret") == "test-client-secret"
      and form.get("grant_type") == "authorization_code" and form.get("redirect_uri") == CALLBACK,
      repr({k: v for k, v in form.items() if k != "client_secret"}))
session_body = made.json()

keycloak_state["token_mode"] = "invalid_grant"
rejected = client.post("/api/v1/session", data=json.dumps(
    {"code": "used-code", "code_verifier": VERIFIER, "redirect_uri": CALLBACK}),
    content_type="application/json")
check("a code Keycloak refuses is 400", rejected.status_code == 400,
      f"got {rejected.status_code}")
check("and Keycloak's reason is not relayed",
      "invalid_grant" not in rejected.content.decode()
      and "Code not valid" not in rejected.content.decode(), rejected.content.decode()[:160])

keycloak_state["token_mode"] = "down"
down = client.post("/api/v1/session", data=json.dumps(
    {"code": "c", "code_verifier": VERIFIER, "redirect_uri": CALLBACK}),
    content_type="application/json")
check("Keycloak failing is 503, not the visitor's fault",
      down.status_code == 503, f"got {down.status_code}")
keycloak_state.update(token_mode="ok", last_form=None)
short = client.post("/api/v1/session", data=json.dumps(
    {"code": "c", "code_verifier": "short", "redirect_uri": CALLBACK}),
    content_type="application/json")
check("a verifier outside PKCE's 43-128 characters is refused here with 400",
      short.status_code == 400, f"got {short.status_code}")
check("without a call to Keycloak", keycloak_state["last_form"] is None,
      repr(keycloak_state["last_form"]))

print("\n=== 12. the served bytes match the deposited contract ===")
# §ت-6 asks for contract tests on real serialization snapshots rather than
# hand-written ones. So the subject here is `served_body` from case 3 — what
# the Gateway actually sent — checked against contracts/openapi.yaml.
account_schema = CONTRACT["components"]["schemas"]["Account"]
schema_error = None
try:
    # format_checker, or `format: uuid` in the contract is an annotation the
    # validator ignores — and the snapshot check would not see the one breach
    # a generated client cannot survive.
    # **و`components` معه** كي تنحلّ `$ref` (الاسمُ ونوعُ الحساب) على العقد
    # نفسه، لا أن يسقط التحقُّق على مرجعٍ لا يجده.
    jsonschema.validate(
        served_body, {**account_schema, "components": CONTRACT["components"]},
        format_checker=jsonschema.FormatChecker(),
    )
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

session_schema = CONTRACT["components"]["schemas"]["Session"]
session_error = None
try:
    jsonschema.validate(session_body, {**session_schema, "components": CONTRACT["components"]})
except jsonschema.ValidationError as exc:
    session_error = exc
check("the real session answer validates against the contract's Session schema",
      session_error is None, str(session_error)[:200])
check("and sends no field the contract does not declare",
      set(session_body) <= set(session_schema["properties"]),
      sorted(set(session_body) - set(session_schema["properties"])))

identity.shutdown()
keycloak.shutdown()

print(f"\n{ok} passed, {fail} failed")
raise SystemExit(1 if fail else 0)
