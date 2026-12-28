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
identity_state = {"blocked": False, "mode": "ok"}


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
os.environ.setdefault("SESSION_TOKEN_KEY", "test-signing-key")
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
    # التسجيل (#252 · #65): **غيرُ مُصادَقٍ بقصد**، لأن التسجيلَ يسبق الحسابَ فلا
    # رمزَ يُطلب فيه. وهما مع قياس الزيارة النقاطُ العامّةُ الوحيدة على هذا السطح.
    "/api/v1/registration/start",
    "/api/v1/registration/verify",
    # رفعُ المالك مستندَ ملكيته: **مُصادَقٌ**، والهويةُ من الرمز لا من الجسم —
    # فلا يرفع أحدٌ مستنداً باسم غيره.
    "/api/v1/evidence/documents",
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
token = issue_access_token("11111111-1111-1111-1111-111111111111")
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
# These are signed with the real key, so only the claims are wrong. The signing
# is re-implemented here from the documented format rather than imported from
# session_token: the format is the contract between this service and the
# issuer (#65), so a test that re-derives it independently can disagree with
# the module — which is the whole point — and it keeps this file off the
# module's private helpers, as `01-registration-identity/spec.md` §قرارات
# الاختبار requires.
def forge(claims: dict) -> str:
    payload = json.dumps(claims, separators=(",", ":"), sort_keys=True).encode()
    body = base64.urlsafe_b64encode(payload).decode().rstrip("=")
    mac = hmac.new(
        settings.SESSION_TOKEN_KEY.encode(), payload, hashlib.sha256
    ).digest()
    return f"{body}.{base64.urlsafe_b64encode(mac).decode().rstrip('=')}"


good_sub = "11111111-1111-1111-1111-111111111111"
later = int(time.time()) + 900
identity_state.update(blocked=False, mode="ok")

# The forging helper must be able to produce something that IS accepted, or
# every case below would pass for the wrong reason.
response = client.get(
    "/api/v1/me",
    headers={"authorization": f"Bearer {forge({'v': 1, 'sub': good_sub, 'exp': later})}"},
)
check("the independently forged well-formed token is accepted",
      response.status_code == 200, f"got {response.status_code}")

for label, claims in (
    ("an unsupported format version", {"v": 99, "sub": good_sub, "exp": later}),
    ("no account in the token", {"v": 1, "exp": later}),
    ("an account that is not a UUID", {"v": 1, "sub": "not-a-uuid", "exp": later}),
    ("an expiry that is text, not a number", {"v": 1, "sub": good_sub, "exp": "9999999999"}),
    ("no expiry at all", {"v": 1, "sub": good_sub}),
):
    response = client.get(
        "/api/v1/me", headers={"authorization": f"Bearer {forge(claims)}"}
    )
    check(f"a correctly signed token with {label} is refused",
          response.status_code == 401, f"got {response.status_code}")

print("\n=== 8d. the same token, rewritten ===")
# base64 decoding discards bytes outside its alphabet unless told not to, so a
# token can be rewritten without changing what it decodes to. Each rewrite is a
# different string, and the string is what a per-token revocation or a
# per-device logout (story 15) would be keyed on — so one accepted rewrite
# makes that key unbounded.
identity_state.update(blocked=False, mode="ok")
encoded, _, signature = token.partition(".")
for junk in ("*", "!", "%", " ", "\n"):
    rewritten = f"{encoded[:6]}{junk}{encoded[6:]}.{signature}"
    response = client.get(
        "/api/v1/me", headers={"authorization": f"Bearer {rewritten}"}
    )
    check(f"a token rewritten with {junk!r} is refused",
          response.status_code == 401, f"got {response.status_code}")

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

print("\n=== 10c. a dependency URL with no scheme refuses to start ===")
# One typo in one environment variable — identity.svc for http://identity.svc —
# otherwise passes start-up, answers /readyz with 200, and turns every
# authenticated request into a 500 the contract never declares.
for bad in ("identity.svc", "identity:8000/", ""):
    boot = subprocess.run(
        [sys.executable, "-c", "import django; django.setup()"],
        capture_output=True, text=True,
        env={**os.environ, "IDENTITY_BASE_URL": bad,
             "DJANGO_SETTINGS_MODULE": "config.settings",
             "PYTHONPATH": os.environ.get("PYTHONPATH", "")},
    )
    check(f"IDENTITY_BASE_URL={bad!r} stops the process at start-up",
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

identity.shutdown()

print(f"\n{ok} passed, {fail} failed")
raise SystemExit(1 if fail else 0)
