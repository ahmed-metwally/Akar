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

print("\n— الفاحصُ يمتدّ إلى مخططات الخدمات —")
# بغير هذا تنقل تذاكرُ الترحيل الجداولَ إلى مخططاتها **خارج تغطية الفاحص بصمت**:
# يبقى `apply.sh` يقول «صفر مشاكل» والجداول المنقولة بلا RLS أصلاً.
check("لا مشكلةَ على الحال القائم", not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))

COVER = "listings.coverage_probe"
with owner.cursor() as c:
    c.execute(f"create table {COVER} (id int primary key)")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("جدولٌ بلا RLS في مخطط خدمة يُرصد",
          any("coverage_probe" in p for p in probs), probs[:3])

    with owner.cursor() as c:
        c.execute(f"alter table {COVER} enable row level security")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وبـ RLS بلا force لا يزال يُرصد",
          any("coverage_probe" in p for p in probs), probs[:3])

    with owner.cursor() as c:
        c.execute(f"alter table {COVER} force row level security")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وبـ force وبلا سياسةٍ واحدة يُرصد: محجوبٌ كلياً خللٌ لا تحصين",
          any("coverage_probe" in p for p in probs), probs[:3])

    with owner.cursor() as c:
        c.execute(f"create policy probe_read on {COVER} for select using (true)")
    check("ويسكت حين تكتمل الثلاثة",
          not [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
               if "coverage_probe" in p])
finally:
    with owner.cursor() as c:
        c.execute(f"drop table {COVER}")

check("وصفر مشاكل بعد إزالته", not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))

print("\n— والفاحصُ يرصد الصلاحيةَ الزائدة على حالها لا على مصدرها —")
# `grant … on all tables` في الهجرة لا أثرَ له اليوم: المخططات فارغة. وأثرُه يبدأ مع
# أول تذكرةِ ترحيلٍ تُنشئ جدولاً ثم يُعاد تطبيقُ السلسلة. فالمرصود هنا **الحالُ
# الناتج** لا السطرُ المنتج له: delete على جدول، أو صلاحيةٌ عابرةٌ للمخططات.
GRANTED = "payments.grant_probe"
with owner.cursor() as c:
    c.execute(f"create table {GRANTED} (id int primary key)")
    c.execute(f"alter table {GRANTED} enable row level security")
    c.execute(f"alter table {GRANTED} force row level security")
    c.execute(f"create policy grant_probe_read on {GRANTED} for select using (true)")
try:
    check("نظيفٌ قبل أي منحٍ زائد",
          not [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
               if "grant_probe" in p])

    with owner.cursor() as c:
        c.execute(f"grant delete on {GRANTED} to akar_payments")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("delete لدور المخطط نفسه يُرصد",
          any("grant_probe" in p and "delete" in p for p in probs), probs[:3])
    with owner.cursor() as c:
        c.execute(f"revoke delete on {GRANTED} from akar_payments")

    # إنفاذُ MELK-0022 حيث يقع الخطأ فعلاً: grant عابرةٌ في هجرةٍ قادمة
    with owner.cursor() as c:
        c.execute(f"grant select on {GRANTED} to akar_catalog")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وصلاحيةٌ لدورٍ من مخططٍ آخر تُرصد",
          any("grant_probe" in p and "خارج مخططه" in p for p in probs), probs[:3])
    with owner.cursor() as c:
        c.execute(f"revoke select on {GRANTED} from akar_catalog")

    # ودورٌ يُمنح create على مخططٍ محروس يصير مالكاً لما يُنشئ، فيفلت من RLS
    with owner.cursor() as c:
        c.execute("grant create on schema payments to akar_payments")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وcreate على مخططٍ محروس يُرصد",
          any("create على المخطط payments" in p for p in probs), probs[:3])
    with owner.cursor() as c:
        c.execute("revoke create on schema payments from akar_payments")

    # PUBLIC أخطرُ من أي دور: صلاحيةٌ له تسري على كل دورٍ في العنقود، فتُبطل
    # تقسيمَ الأدوار كلَّه. و`revoke all … from public` في كل سلسلةٍ يمنع الحال،
    # وهذا يرصده لو أعادته يدٌ لاحقة.
    with owner.cursor() as c:
        c.execute("grant usage on schema moderation to public")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وusage لـ PUBLIC على مخططٍ محروس يُرصد",
          any("PUBLIC" in p and "moderation" in p for p in probs), probs[:3])
    with owner.cursor() as c:
        c.execute("revoke usage on schema moderation from public")

    with owner.cursor() as c:
        c.execute(f"grant select on {GRANTED} to public")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وصلاحيةُ PUBLIC على جدولٍ محروسٍ تُرصد",
          any("PUBLIC" in p and "grant_probe" in p for p in probs), probs[:3])
    with owner.cursor() as c:
        c.execute(f"revoke select on {GRANTED} from public")

    check("ويسكت بعد سحب الخمسة",
          not [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
               if "grant_probe" in p or "payments" in p or "moderation" in p])
finally:
    with owner.cursor() as c:
        c.execute(f"drop table {GRANTED}")

print(f"\n{'=' * 48}\nنجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
