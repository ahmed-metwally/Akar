"""Tests for the shared service runtime: health probes and settings guardrails.

These run without a database on purpose. Liveness must answer while the
database is down, and readiness must fail closed rather than raise — neither
can be proved on a healthy database.
"""
import os

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "testserver")
# Point the service at a port nothing listens on, so readiness is exercised
# against an unreachable database rather than a real one.
os.environ["DB_PORT"] = os.environ.get("RUNTIME_TEST_DEAD_PORT", "59999")
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.test import Client  # noqa: E402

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

print("\n=== 1. liveness does not depend on the database ===")
response = client.get("/healthz")
check("liveness answers 200 with the database down", response.status_code == 200,
      f"got {response.status_code}")
check("liveness names the service", response.json().get("service") == "identity")

print("\n=== 2. readiness fails closed ===")
response = client.get("/readyz")
check("readiness answers 503, not a traceback", response.status_code == 503,
      f"got {response.status_code}")
check("readiness reports the database as the cause",
      response.json().get("database") == "unreachable")

print("\n=== 3. settings guardrails ===")
check("django.contrib.admin is not installed (MELK-0025)",
      "django.contrib.admin" not in settings.INSTALLED_APPS)
check("ATOMIC_REQUESTS is off: the middleware owns the transaction",
      settings.DATABASES["default"]["ATOMIC_REQUESTS"] is False)
check("the service connects as its own non-owner role",
      settings.DATABASES["default"]["USER"] == "akar_identity",
      settings.DATABASES["default"]["USER"])
check("search_path is not relied upon",
      "search_path=pg_catalog" in settings.DATABASES["default"]["OPTIONS"]["options"])
check("DRF denies by default",
      settings.REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"]
      == ["_shared.permissions.DenyByDefault"])
# `identity` will issue tokens (#65), so it is a holder of the key — but it must
# receive it from its own settings module, not from the shared factory. What is
# asserted here is the factory, not this service's entitlement.
#
# **والمصنعُ يُسأل وحدَه، لا الإعداداتُ المدموجة.** كان هذا الفحصُ يقرأ
# `settings.SESSION_TOKEN_KEY` — وهي حصيلةُ المصنعِ ووحدةِ الخدمةِ معاً، فلا
# تفرّق أيَّهما سلّم المفتاح. فلمّا صار `identity` يُصدر الرمزَ فعلاً (#65)
# ويقرأ المفتاحَ في وحدته، احمرَّ الفحصُ على ما كان تعليقُه يُجيزه بالنصّ.
# فيُستدعى المصنعُ مباشرةً: هذه هي المسألةُ التي أراد قياسَها.
from _shared.settings_base import base_settings  # noqa: E402

_factory = base_settings(service="identity", installed_apps=["identity.api"])
check("the shared settings factory does not hand out the signing key",
      not _factory.get("SESSION_TOKEN_KEY"),
      "set in base_settings, so every service built on it holds it")
check("  and `identity` holds it from its own module (#65)",
      bool(getattr(settings, "SESSION_TOKEN_KEY", "")),
      "identity issues access tokens, so a blank key here means a forged token verifies")
check("the identity layer runs after the health layer",
      settings.MIDDLEWARE.index("_shared.health.HealthMiddleware")
      < settings.MIDDLEWARE.index("_shared.db_identity.DbIdentityMiddleware"))

print(f"\n{ok} passed, {fail} failed")
raise SystemExit(1 if fail else 0)
