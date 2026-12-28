"""Liveness and readiness for every service, served before the identity layer.

Why a middleware and not a view: DbIdentityMiddleware opens a transaction and
sets the request identity on the connection for every request it sees. A view
behind it can never answer without touching the database, which would make
liveness depend on the database. An orchestrator would then restart a healthy
process during a brief database outage and turn a blip into an outage.

So health is answered here, ahead of the identity layer, and the two probes are
deliberately different:

* liveness  — the process is up. No database contact at all.
* readiness — this service can reach its own schema with its own role. It does
  not check any other service: a readiness probe that depends on a neighbour
  turns one outage into a cascade. It fails closed with 503, never with a
  traceback.

A surface that owns no schema — the Gateway (MELK-0014) — has no such thing to
check. It must not borrow its neighbours' readiness for the cascade reason
above, and it must not report itself unready forever either, or an orchestrator
never puts it behind the load balancer at all. So for that surface readiness is
exactly what is left to be true: the process is up and its configuration is
loaded.
"""
import json

from django.db import connections
from django.http import HttpResponse

LIVE_PATH = "/healthz"
READY_PATH = "/readyz"


def _json(payload: dict, status: int = 200) -> HttpResponse:
    return HttpResponse(
        json.dumps(payload), content_type="application/json", status=status
    )


def _readiness(service: str, owns_schema: bool = True, schemas=None) -> HttpResponse:
    """Every schema this unit owns, each over its own connection.

    A deploy unit may carry more than one schema with a role each (MELK-0022).
    Checking only the default alias would report ready while the second role is
    misconfigured, and the first request to that schema would be the discovery.
    """
    if not owns_schema:
        return _json({"status": "ready", "service": service})
    for alias, schema in (schemas or {"default": service}).items():
        try:
            with connections[alias].cursor() as cursor:
                cursor.execute(
                    "select 1 from pg_namespace where nspname = %s", [schema]
                )
                schema_present = cursor.fetchone() is not None
        except Exception:
            # Fail closed and quietly: the probe reports, it does not raise.
            return _json({"status": "not-ready", "database": "unreachable"}, 503)
        if not schema_present:
            return _json({"status": "not-ready", "schema": schema}, 503)

        # ═══ جاهزيةُ الحدود الجغرافية — قراءةٌ رخيصةٌ واحدة (MELK-0045 §4) ═══
        #
        # **ولوحدةِ `catalog` وحدَها**: الجاهزيةُ شرطٌ على مَن يُنشئ الإعلاناتِ
        # ويشتقُّ المنطقة. **ولا تُعلَّق خدمةٌ لا تلمس الجغرافيا** بفشلٍ في
        # بياناتٍ لا تستعملها — `identity` و`verification` و`gateway` لا تتأثر،
        # **وفحصُ جاهزيةِ خدمةٍ لا يفحص جارتَها** (MELK-0014).
        #
        # **ولا تُعيد الفحص**: `ST_IsValid` على أربع مئة مضلّعٍ كلَّ بضع ثوانٍ
        # يجعل النبضةَ حملاً على القاعدة، وهو بعينه ما بُنيت هذه الوحدةُ لتمنعه.
        # فالنتيجةُ تُحسَب مرةً في التهيئة وتُقرأ هنا بصفٍّ واحد.
        if schema == "catalog":
            try:
                with connections[alias].cursor() as cursor:
                    cursor.execute("select catalog.boundary_ready(),"
                                   " catalog.boundary_failure()")
                    ready, failure = cursor.fetchone()
            except Exception:
                return _json({"status": "not-ready", "database": "unreachable"}, 503)
            if not ready:
                # والسببُ يُقال: مشغِّلٌ يرى «غيرُ جاهزة» بلا سببٍ يُعيد
                # التحميلَ عشواً. ولا يُستقبَل طلبُ نشرٍ على هذه الحال.
                return _json({"status": "not-ready", "boundaries": failure}, 503)
    return _json({"status": "ready", "service": service})


class HealthMiddleware:
    """Answers the two probes and short-circuits the rest of the stack.

    Must sit before DbIdentityMiddleware in MIDDLEWARE, or liveness inherits a
    database dependency it must not have.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        from django.conf import settings

        self.service = getattr(settings, "APP_SERVICE_NAME", "") or ""
        self.owns_schema = getattr(settings, "APP_OWNS_SCHEMA", True)
        self.schemas = getattr(settings, "APP_SCHEMAS", None)

    def __call__(self, request):
        if request.path == LIVE_PATH:
            return _json({"status": "live", "service": self.service})
        if request.path == READY_PATH:
            return _readiness(self.service, self.owns_schema, self.schemas)
        return self.get_response(request)
