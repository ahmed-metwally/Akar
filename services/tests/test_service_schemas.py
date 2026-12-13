"""حدّ المخططات والأدوار: مخططٌ لكل خدمة، ودورُ اتصالٍ غير مالكٍ لا يكتب في مخطط غيره.

المرجع: `PRODUCT-SPEC.md` §ت-2 (السلسلة الواحدة ساقطة — لكل خدمة سلسلتها) ·
MELK-0022 (الكتابة في مخطط الآخر ممنوعةٌ بصلاحيات قاعدة البيانات لا بالاتفاق) ·
ADR-0005 قرار 3 (دورٌ غير مالك، وإلا كان RLS معلَناً لا نافذاً).

تذكرة توسيعٍ لا ترحيل: المخططات هنا فارغة، وتذاكرُ الترحيل تملؤها. فالفحوص
المعلنة أدناه — الصلاحيةُ الافتراضية خاصةً — هي ما يُبقي الحدّ نافذاً حين تُملأ.
"""
import os
import psycopg2

SERVICES = [
    "identity", "verification", "catalog", "listings", "payments",
    "messaging", "discovery", "moderation", "analytics",
]

DENIED = "42501"   # insufficient_privilege

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def _connect(user, password):
    c = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=user,
        password=password,
        dbname=os.environ.get("DB_NAME", "akar"),
    )
    return c


owner = _connect("postgres", os.environ.get("POSTGRES_PASSWORD", ""))
owner.autocommit = True


def svc_conn(service):
    """اتصالٌ بدور الخدمة نفسها، لا بدور المالك ولا بدور التطبيق العام."""
    return _connect(f"akar_{service}", os.environ.get("SERVICE_DB_PASSWORD", ""))


def q(sql, params=None):
    # params=None لا []: قائمةٌ فارغة تجعل psycopg2 يفسّر % علامةَ استبدال.
    # ومع params يُكتب % في أنماط like مضاعَفاً.
    with owner.cursor() as c:
        c.execute(sql, params)
        return c.fetchall()


def denied(conn, sql):
    """ينفّذ متوقّعاً رفضاً بـ 42501، ويترك الاتصال نظيفاً بعده.

    rollback شرطٌ لا تنظيف: بغيره يرث الاستعلامُ التالي معاملةً فاشلة فيرجع
    25P02، فيُقرأ الحدُّ نافذاً وهو لم يُختبر — وهذا بالضبط صنف «تغطيةٍ معلنة
    على منظومةٍ غير نافذة».
    """
    try:
        with conn.cursor() as c:
            c.execute(sql)
    except psycopg2.Error as e:
        conn.rollback()
        return e.pgcode == DENIED
    conn.rollback()
    return False


def allowed(conn, sql):
    try:
        with conn.cursor() as c:
            c.execute(sql)
    except psycopg2.Error:
        conn.rollback()
        return False
    conn.commit()
    return True


print("\n— المخططات التسعة —")
present = {r[0] for r in q("select nspname from pg_namespace")}
check("المخططات التسعة موجودة بأسمائها",
      not [s for s in SERVICES if s not in present],
      f"الناقص: {[s for s in SERVICES if s not in present]}")

print("\n— دورُ اتصالٍ غير مالكٍ لكل مخطط —")
roles = {r[0]: r for r in q(
    "select rolname, rolsuper, rolbypassrls, rolcanlogin, rolcreatedb, rolcreaterole"
    " from pg_roles where rolname like 'akar\\_%'")}
absent = [s for s in SERVICES if f"akar_{s}" not in roles]
check("لكل خدمة دورُ اتصالها", not absent, f"الناقص: {absent}")
check("لا دورَ يتجاوز RLS (superuser أو bypassrls)",
      not [n for n, r in roles.items() if r[1] or r[2]],
      [n for n, r in roles.items() if r[1] or r[2]])
check("كلُّ دورٍ يصلح للاتصال",
      all(roles[f"akar_{s}"][3] for s in SERVICES if f"akar_{s}" in roles))
check("لا دورَ يُنشئ قواعد أو أدواراً",
      not [n for n, r in roles.items() if r[4] or r[5]],
      [n for n, r in roles.items() if r[4] or r[5]])
owned = q("select r.rolname, c.relname from pg_class c"
          " join pg_roles r on r.oid = c.relowner"
          " where r.rolname like 'akar\\_%' and c.relkind = 'r'")
check("لا دورَ يملك جدولاً", not owned, owned)

print("\n— الكتابة في مخطط الآخر: ممنوعةٌ بالصلاحيات لا بالاتفاق —")
# MELK-0022، وإثباتُه سلوكيٌّ لا إعلاني. والزوج `catalog`/`listings` مقصودٌ:
# وحدةُ النشر واحدةٌ والمخططان اثنان، فهذا موضعُ سقوط الحدّ لو كان اتفاقاً.
PROBE = "catalog.boundary_probe"
with owner.cursor() as c:
    c.execute(f"create table {PROBE} (id int primary key)")
try:
    cat = svc_conn("catalog")
    lst = svc_conn("listings")
    try:
        check("دورُ المخطط يكتب في مخططه",
              allowed(cat, f"insert into {PROBE} (id) values (1)"))
        # «لا حذف من قاعدة البيانات» على مستوى الصلاحية لا اتفاقاً بين المطورين
        check("ولا يحذف منه", denied(cat, f"delete from {PROBE}"))
        check("دورُ `listings` لا يكتب في مخطط `catalog`",
              denied(lst, f"insert into {PROBE} (id) values (2)"))
        check("ولا يقرأ منه بانضمامٍ مباشر",
              denied(lst, f"select 1 from {PROBE}"))
    finally:
        cat.close()
        lst.close()
finally:
    with owner.cursor() as c:
        c.execute(f"drop table {PROBE}")

print("\n— والصلاحية معلنةٌ كذلك، لا سلوكاً على جدولٍ واحد —")
crossing = q(
    "select g.grantee, g.table_schema, g.table_name, g.privilege_type"
    " from information_schema.role_table_grants g"
    " where g.grantee like 'akar\\_%%'"
    "   and g.table_schema = any(%s)"
    "   and g.grantee <> 'akar_' || g.table_schema",
    (SERVICES,))
check("لا دورَ يملك صلاحيةً على جدولٍ في مخطط غيره", not crossing, crossing)

deletes = q("select grantee, table_schema, table_name"
            " from information_schema.role_table_grants"
            " where grantee like 'akar\\_%' and privilege_type = 'DELETE'")
check("لا دورَ يملك delete على أي جدول", not deletes, deletes)

cross_usage = [
    (f"akar_{a}", b)
    for a in SERVICES for b in SERVICES if a != b
    if q("select has_schema_privilege(%s, %s, 'USAGE')", (f"akar_{a}", b))[0][0]
]
check("لا دورَ يملك usage على مخطط غيره", not cross_usage, cross_usage[:5])

own_create = [f"akar_{a}" for a in SERVICES
              if q("select has_schema_privilege(%s, %s, 'CREATE')",
                   (f"akar_{a}", a))[0][0]]
check("ولا create على مخططه هو", not own_create, own_create)

# الجداولُ القادمة تحكمها الصلاحيةُ الافتراضية، فخطؤها خطأٌ مؤجَّل لا حاضر:
# تذكرةُ ترحيلٍ تُنشئ جدولاً فيرثه الدورُ الخطأ، بلا سطرٍ واحدٍ يُراجَع.
default_acl = q(
    "select n.nspname, pg_get_userbyid(a.grantee) as grantee, a.privilege_type"
    " from pg_default_acl d"
    " join pg_namespace n on n.oid = d.defaclnamespace"
    " cross join lateral aclexplode(d.defaclacl) a"
    " where n.nspname = any(%s) and d.defaclobjtype = 'r'",
    (SERVICES,))
wrong_target = [(n, g, p) for n, g, p in default_acl if g != f"akar_{n}"]
check("الصلاحيةُ الافتراضية في كل مخطط تستهدف دورَه وحده",
      not wrong_target, wrong_target)
check("ولا تمنح delete على جدولٍ قادم",
      not [r for r in default_acl if r[2] == "DELETE"],
      [r for r in default_acl if r[2] == "DELETE"])
check("ولكل مخططٍ صلاحيةٌ افتراضية مُسجَّلة",
      {n for n, _, _ in default_acl} == set(SERVICES),
      sorted(set(SERVICES) - {n for n, _, _ in default_acl}))

print(f"\n{'=' * 48}\nنجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
