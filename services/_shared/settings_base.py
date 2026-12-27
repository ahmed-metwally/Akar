"""Shared Django settings factory for every MELK service.

One Django project per deploy unit (MELK-0014, MELK-0022). Each service connects
with its own non-owner role `akar_<service>` and reaches its own schema only:
cross-schema access is denied by database privileges, not by convention.

Three constraints are enforced here and must not be relaxed without reading
ADR-0005 and docs/adr/melk/0025 first:

1. ATOMIC_REQUESTS is off on purpose. The middleware owns the transaction; a
   Django per-view transaction wraps the view, not the middleware, so a
   SET LOCAL issued there would be gone before the view runs.
2. django.contrib.admin is never installed. Any path that bypasses the
   middleware runs with an empty identity, so every RLS policy silently matches
   nothing (MELK-0025).
3. search_path is not relied upon. Models qualify their tables with the owning
   schema, so a missing or reordered search_path cannot silently resolve a name
   to another service's table.
"""
import os


def database_config(service: str, gis: bool = False) -> dict:
    """Build the DATABASES entry for one service.

    The role is `akar_<service>`: login only, no table ownership, no bypassrls.
    A table owner is exempt from RLS, so granting ownership here would disable
    every policy in silence (ADR-0005 decision 3).
    """
    return {
        "default": {
            # Only the services that store geometry pull in the GIS backend;
            # it requires GDAL/GEOS on the host, and identity has no geometry.
            "ENGINE": (
                "django.contrib.gis.db.backends.postgis"
                if gis
                else "django.db.backends.postgresql"
            ),
            "NAME": os.environ.get("DB_NAME", "akar"),
            "USER": os.environ.get("SERVICE_DB_USER", f"akar_{service}"),
            "PASSWORD": os.environ.get("SERVICE_DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "localhost"),
            "PORT": os.environ.get("DB_PORT", "5433"),
            # The middleware owns the transaction. See point 1 above.
            "ATOMIC_REQUESTS": False,
            # Keep the search_path minimal and explicit. Models carry their own
            # schema, so nothing here resolves an unqualified name by accident.
            "OPTIONS": {"options": "-c search_path=pg_catalog"},
        }
    }


def base_settings(
    service: str,
    installed_apps: list[str] | None = None,
    gis: bool = False,
    stateless: bool = False,
) -> dict:
    """Return the settings every service shares, keyed by setting name.

    Call from a service's settings module and merge into globals().
    """
    debug = os.environ.get("DJANGO_DEBUG", "0") == "1"
    return {
        "SECRET_KEY": os.environ["DJANGO_SECRET_KEY"],
        "DEBUG": debug,
        "ALLOWED_HOSTS": os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(","),
        "USE_TZ": True,
        # Written into app.service on every connection; policies read it.
        "APP_SERVICE_NAME": service,
        # Whether this surface owns a schema. Readiness is answered differently
        # for one that does not — see _shared.health.
        "APP_OWNS_SCHEMA": not stateless,
        # No django.contrib.admin, ever. See point 2 above.
        "INSTALLED_APPS": [
            "django.contrib.contenttypes",
            "django.contrib.auth",
            # **ArrayField وغيرُها من حقول Postgres تلزمها هذه.** بدونها يرفض
            # `manage.py check` بـ`postgres.E005` — وهو فحصٌ محقّ: الحقلُ
            # يُولِّد SQL خاصاً بـPostgres. والمشروعُ على Postgres وحده
            # (PostGIS و RLS و`jsonb` في كل مخطط)، فلا تجريدَ يُفقَد هنا.
            "django.contrib.postgres",
            *(["django.contrib.gis"] if gis else []),
            "rest_framework",
            *(installed_apps or []),
        ],
        # The schema is owned by db/apply.sh alone, and a service role has no
        # CREATE on any schema. So `manage.py migrate` cannot run even if
        # someone tries: it dies creating django_migrations. None means "this
        # app has no migrations", so Django stops printing "14 unapplied
        # migration(s)" and nothing is created. Both entries are needed: auth
        # 0006 depends on contenttypes 0002. See #188.
        "MIGRATION_MODULES": {"auth": None, "contenttypes": None},
        "MIDDLEWARE": [
            "django.middleware.security.SecurityMiddleware",
            # Before the identity layer on purpose: liveness must not touch the
            # database. See _shared.health.
            "_shared.health.HealthMiddleware",
            "django.middleware.common.CommonMiddleware",
            # Sets the request identity on the connection inside the transaction.
            # An anonymous request is set to an explicit empty value rather than
            # left unset, so a pooled connection cannot leak the previous
            # request's identity (ADR-0005 decision 4).
            # A stateless surface has no connection to set it on, and installing
            # it there would open a transaction against a database that is not
            # configured.
            *([] if stateless else ["_shared.db_identity.DbIdentityMiddleware"]),
        ],
        # A stateless surface owns no schema and no connection role. The Gateway
        # is the case MELK-0014 creates: it holds the security boundary and the
        # contract, and every byte of state belongs to a service behind it.
        "DATABASES": {} if stateless else database_config(service, gis=gis),
        # **مسارا مكتبتَي GIS، حين تلزمان.** Django يقرؤهما من الإعدادات لا
        # من البيئة (`libgdal.py` يسأل `settings`)، فنجسر البيئةَ إليهما هنا.
        # ويُتركان غائبَين حين لا يُضبطان، فيبحث Django بنفسه في مسار النظام —
        # وهو ما يكفي على لينكس حيث تأتي المكتبتان من مدير الحزم. وعلى وِندوز
        # يضبطهما `run-service.ps1` من OSGeo4W.
        **(
            {"GDAL_LIBRARY_PATH": os.environ["GDAL_LIBRARY_PATH"]}
            if gis and os.environ.get("GDAL_LIBRARY_PATH")
            else {}
        ),
        **(
            {"GEOS_LIBRARY_PATH": os.environ["GEOS_LIBRARY_PATH"]}
            if gis and os.environ.get("GEOS_LIBRARY_PATH")
            else {}
        ),
        "DEFAULT_AUTO_FIELD": "django.db.models.BigAutoField",
        "REST_FRAMEWORK": {
            # JSON only: the browsable API renders templates and invites session
            # auth, and this surface is consumed by Flutter and the gateway.
            "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
            "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
            # Authentication is per service and added with the first protected
            # endpoint. Nothing is permitted by default.
            "DEFAULT_AUTHENTICATION_CLASSES": [],
            "DEFAULT_PERMISSION_CLASSES": ["_shared.permissions.DenyByDefault"],
            "UNAUTHENTICATED_USER": None,
        },
        "LOGGING": {
            "version": 1,
            "disable_existing_loggers": False,
            "handlers": {"console": {"class": "logging.StreamHandler"}},
            "root": {"handlers": ["console"], "level": "INFO"},
        },
    }
