"""حدّ المخططات والأدوار: مخططٌ لكل خدمة، ودورُ اتصالٍ غير مالك لا يكتب في مخطط غيره.

المرجع: `PRODUCT-SPEC.md` §ت-2 (لكل خدمة سلسلة هجراتها الخاصة) · MELK-0022 (الكتابة في مخطط
الآخر ممنوعة بصلاحيات قاعدة البيانات لا بالاتفاق) · ADR-0005 قرار 3 (دورٌ غير مالك، وإلا كان
RLS معلَناً لا نافذاً).
"""
import os
import psycopg2

SERVICES = [
    "identity", "verification", "catalog", "listings", "payments",
    "messaging", "discovery", "moderation", "analytics",
]

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def owner_conn():
    c = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user="postgres",
        password=os.environ.get("POSTGRES_PASSWORD", ""),
        dbname=os.environ.get("DB_NAME", "akar"),
    )
    c.autocommit = True
    return c


owner = owner_conn()


def q(sql, params=None):
    # params=None لا [] — قائمةٌ فارغة تجعل psycopg2 يفسّر % علامةَ استبدال
    with owner.cursor() as c:
        c.execute(sql, params)
        return c.fetchall()


print("\n— المخططات التسعة —")
present = {r[0] for r in q("select nspname from pg_namespace")}
missing = [s for s in SERVICES if s not in present]
check("المخططات التسعة موجودة بأسمائها", not missing, f"الناقص: {missing}")

print("\n— دورُ اتصالٍ غير مالكٍ لكل مخطط —")
roles = {r[0]: r for r in q(
    "select rolname, rolsuper, rolbypassrls, rolcanlogin, rolcreatedb, rolcreaterole"
    " from pg_roles where rolname like 'akar\\_%'")}
absent = [s for s in SERVICES if f"akar_{s}" not in roles]
check("لكل خدمة دورُ اتصالها", not absent, f"الناقص: {absent}")

bypass = [n for n, r in roles.items() if r[1] or r[2]]
check("لا دورَ يتجاوز RLS (superuser أو bypassrls)", not bypass, bypass)

nologin = [f"akar_{s}" for s in SERVICES
           if f"akar_{s}" in roles and not roles[f"akar_{s}"][3]]
check("كلُّ دورٍ يصلح للاتصال", not nologin, nologin)

elevated = [n for n, r in roles.items() if r[4] or r[5]]
check("لا دورَ يُنشئ قواعد أو أدواراً", not elevated, elevated)

owned = q("select r.rolname, c.relname from pg_class c"
          " join pg_roles r on r.oid = c.relowner"
          " where r.rolname like 'akar\\_%' and c.relkind = 'r'")
check("لا دورَ يملك جدولاً", not owned, owned)

print(f"\n{'=' * 48}\nنجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
