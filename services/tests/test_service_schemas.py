"""حدّ المخططات والأدوار: مخططٌ لكل خدمة، ودورُ اتصالٍ غير مالكٍ لا يكتب في مخطط غيره.

المرجع: `.scratch/00-product-spec/spec.md` §ت-2 (السلسلة الواحدة ساقطة — لكل خدمة سلسلتها) ·
MELK-0022 (الكتابة في مخطط الآخر ممنوعةٌ بصلاحيات قاعدة البيانات لا بالاتفاق) ·
`.scratch/00-product-spec/spec.md` §الحدّ (دورٌ غير مالك، وإلا كان RLS
معلَناً لا نافذاً).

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
# من `pg_class.relacl` لا من `information_schema`: الأخيرة تُرشّح على أدوار
# المنادي، وهي المصدر الذي يعلن رأسُ 0006 أنه غير صالح — فلا يُستعمل هنا كذلك
# ولو كان هذا الفحصُ يتصل بدور المالك اليوم.
# و`akar_app` مستثنىً من فحص العبور وحدَه، مُطابقةً لما يعلنه رأسُ 0006: دورٌ
# موروثٌ يُعفى «ما دامت تذاكرُ الترحيل تنقل جداولَه»، ويسقط الإعفاءُ بسقوط الدور
# في آخر تذكرةِ ترحيل. وبغيره تحمرّ البوابةُ على أول دفعةٍ من التذكرة 02، وهي
# تشترط «أخضرُ في كل دفعة».
#
# **والإعفاءُ لا يعني أن له صلاحيةً حيث شاء**: `catalog` سحبتها منه (إسقاطٌ محليٌّ
# يُغني عن القراءة العابرة)، و`identity` أبقتها (يقرأ `app_user` من مسارٍ قائمٍ
# تحت سياسة `user_self`). فالمثبَّتُ أدناه هو هذا التوزيعُ بعينه: إعفاءٌ عامٌّ
# يُخفي عودةَ الصلاحية إلى `catalog` بصمت، والتثبيتُ يمنعها.
crossing = q(
    "select pg_get_userbyid(x.grantee), n.nspname, c.relname, x.privilege_type"
    " from pg_class c"
    " join pg_namespace n on n.oid = c.relnamespace"
    " cross join lateral aclexplode(c.relacl) x"
    " where n.nspname = any(%s)"
    "   and pg_get_userbyid(x.grantee) like 'akar%%'"
    "   and pg_get_userbyid(x.grantee) <> 'akar_' || n.nspname"
    "   and pg_get_userbyid(x.grantee) <> 'akar_app'",
    (SERVICES,))
check("لا دورَ يملك صلاحيةً على جدولٍ في مخطط غيره", not crossing, crossing)

# **والإعفاءُ محدودٌ بما له مسارٌ قائم، لا بكل ما نُقل.** الدورُ الموروث يملك على
# جداولِ `identity` وحدها: مسارُه يقرأ `app_user` فعلاً تحت سياسة `user_self`.
# و`catalog` و`listings` و`verification` سحبت كلُّها صلاحيتَه — الأوليان بإسقاطٍ
# محليٍّ يُغني عن القراءة العابرة، والثالثةُ لأن لا نقطةَ تمسّ التحقّقَ بعد،
# فالصلاحيةُ كانت بقيّةً من زمن المونوليث بلا مستعمل.
#
# والتثبيتُ على **المخططات** لا على أسماء الجداول: قائمةُ أسماءٍ تصير عبئاً على كل
# تذكرةِ ترحيل، والخاصيةُ التي تحمي هي أن الخدمةَ التي سحبت تبقى ساحبة.
MIGRATED_FOR_APP = {"identity"}
REVOKED_FOR_APP = ("catalog", "listings", "verification")
inherited = q(
    "select n.nspname, c.relname from pg_class c"
    " join pg_namespace n on n.oid = c.relnamespace"
    " cross join lateral aclexplode(c.relacl) x"
    " where n.nspname = any(%s) and pg_get_userbyid(x.grantee) = 'akar_app'"
    " group by 1, 2 order by 1, 2",
    (SERVICES,))
check("والدورُ الموروث في مخططاتٍ نقلتها تذاكرُ الترحيل وحدها",
      {n for n, _ in inherited} <= MIGRATED_FOR_APP, inherited)
check("ولا شيءَ له حيث سحبته الخدمة",
      not [r for r in inherited if r[0] in REVOKED_FOR_APP], inherited)

# ولا على جدولٍ موثَّقٍ «بالدوالّ وحدها»، لأيِّ دورٍ كان: الحارسُ هناك هو انعدامُ
# الصلاحية نفسُه، لا سياسةٌ تحرس صاحبَ صلاحية.
fn_only = q(
    "select n.nspname, c.relname, pg_get_userbyid(x.grantee) from pg_class c"
    " join pg_namespace n on n.oid = c.relnamespace"
    " cross join lateral aclexplode(c.relacl) x"
    " where coalesce(obj_description(c.oid, 'pg_class'), '')"
    "       like '%%ACCESS: functions only%%'"
    "   and pg_get_userbyid(x.grantee) like 'akar%%'"
    " order by 1, 2, 3")
check("ولا صلاحيةَ مباشرةً على جدولٍ «بالدوالّ وحدها»", not fn_only, fn_only)

deletes = q("select pg_get_userbyid(x.grantee), n.nspname, c.relname"
            " from pg_class c"
            " join pg_namespace n on n.oid = c.relnamespace"
            " cross join lateral aclexplode(c.relacl) x"
            " where pg_get_userbyid(x.grantee) like 'akar%'"
            "   and x.privilege_type in ('DELETE', 'TRUNCATE')")
check("لا دورَ يملك حذفاً على أي جدول", not deletes, deletes)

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

print("\n— والدوالُّ حدٌّ كالجداول: لا تُترك لـ PUBLIC —")
# الحدُّ الأول في `ARCHITECTURE.md` §4: «`verification` تملك المفاتيح وحدها، ولا تصل
# خدمةٌ أخرى إليه بأي كود». ودوالُّ SECURITY DEFINER تعمل بصلاحية مالكها، و
# `grant execute … to akar_app` وحدها لا تكفي: الافتراضُ في Postgres أن PUBLIC يملك
# EXECUTE، فكلُّ دورٍ جديدٍ في العنقود يرثه — وتسعةُ أدوارٍ أُضيفت في هذه التذكرة.
# وهي في مخطط `verification` منذ تذكرة 04، فالتوقيعُ مؤهَّل: اسمٌ غيرُ مؤهَّلٍ هنا
# لا يُحَلّ أصلاً، فيسقط `has_function_privilege` بخطأٍ بدل أن يُجيب بـfalse —
# وهذا ما وقع عند أول تشغيلٍ بعد النقل.
DOC_FN = [
    "verification.authorize_document_read(uuid)",
    "verification.read_verification_document(uuid, uuid)",
    "verification.withdraw_consent(uuid, text)",
    "verification.active_consent_id(uuid, consent_kind)",
    "verification.current_retention_policy()",
]
# ويبقى في `public`: خريطةُ مواضع الضعف ليست مِلكَ خدمةٍ بعينها، ودورُ التطبيق
# ينادي بها في البوابة.
PLATFORM_FN = ["rls_enforcement_problems()"]
BOUNDARY_FN = DOC_FN + PLATFORM_FN
SHARED_FN = ["app_current_user()", "app_is_admin()"]


def can_exec(role, sig):
    return q("select has_function_privilege(%s, %s, 'EXECUTE')", (role, sig))[0][0]


public_exec = [sig for sig in BOUNDARY_FN + SHARED_FN if can_exec("public", sig)]
check("لا PUBLIC يملك execute على دوالّ المشروع", not public_exec, public_exec)

leaky = [(f"akar_{s}", sig) for s in SERVICES for sig in BOUNDARY_FN
         if s != "verification" and can_exec(f"akar_{s}", sig)]
check("ولا دورُ خدمةٍ يملك execute على دالةِ حدٍّ ليست له", not leaky, leaky[:5])

# **وانتقل المنحُ مع الدالّة، لم يُنسَخ.** `0006` الفرع (س) لا يُعفي الدورَ الموروثَ
# من عبور الدوالّ بقصد: «نقلُ دالةٍ إلى مخططها نقلٌ للحدّ نفسه». فدالّةُ
# `security definer` تعمل بصلاحية مالكها، والصلاحيةُ عليها هي الحدُّ الوحيد — لا
# RLS ولا صلاحيةُ جدول. فبقاءُ `execute` لدور التطبيق بعد النقل يُبقي البابَ
# الذي نُقل ليُغلق.
check("ودورُ verification يملك دوالَّ المستندات",
      all(can_exec("akar_verification", sig) for sig in DOC_FN),
      [sig for sig in DOC_FN if not can_exec("akar_verification", sig)])
check("ولم يبقَ لدور التطبيق نداءٌ عليها",
      not any(can_exec("akar_app", sig) for sig in DOC_FN),
      [sig for sig in DOC_FN if can_exec("akar_app", sig)])
check("ويبقى على دوالّ المنصّة",
      all(can_exec("akar_app", sig) for sig in PLATFORM_FN),
      [sig for sig in PLATFORM_FN if not can_exec("akar_app", sig)])
check("وكلُّ دورٍ يملك دوالَّ الهوية التي تقوم عليها السياسات",
      all(can_exec(f"akar_{s}", sig) for s in SERVICES for sig in SHARED_FN),
      [(s, sig) for s in SERVICES for sig in SHARED_FN
       if not can_exec(f"akar_{s}", sig)][:5])

# والإثباتُ سلوكي لا إعلاني. والرفضُ المطلوب 42501 على **النداء نفسه**: لو كان
# `execute` مملوكاً لرجع الخطأُ من جسد الدالة (P0001: «لا هوية مضبوطة» أو «مستند
# غير موجود») — أي أن الدالة عملت، وما بقي بين الدور والمفتاح إلا معرِّفٌ صحيح.
# ولا يلزم صفُّ بياناتٍ لذلك: الحدُّ يقع قبل الجسد، فالاختبارُ قائمٌ بنفسه.
cat = svc_conn("catalog")
try:
    check("ودورُ `catalog` لا ينده بوابةَ مستندات `verification`",
          denied(cat, "select verification.authorize_document_read"
                      "('00000000-0000-0000-0000-000000000000'::uuid)"))
    check("ولا يقرأ مستنداً بإذنٍ مفتعَل",
          denied(cat, "select * from verification.read_verification_document"
                      "('00000000-0000-0000-0000-000000000000'::uuid,"
                      " '00000000-0000-0000-0000-000000000000'::uuid)"))
finally:
    cat.close()

print("\n— والفاحصُ يرصد صلاحيةَ الدوالّ كذلك —")
# والسحبُ في `finally` كغيره في هذا الملف: استثناءٌ بين المنح والسحب يترك PUBLIC
# مالكاً لـ `execute` على حدّ مفاتيح المستندات — أسوأُ أثرٍ يتركه اختبارٌ فاشل هنا.
RVD = "verification.read_verification_document(uuid, uuid)"
for grantee, label in (("public", "execute لـ PUBLIC على دالةِ حدٍّ يُرصد"),
                       ("akar_catalog", "وexecute لدورٍ من مخططٍ آخر يُرصد")):
    with owner.cursor() as c:
        c.execute(f"grant execute on function {RVD} to {grantee}")
    try:
        probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
        needle = "PUBLIC" if grantee == "public" else grantee
        check(label,
              any(needle in p and "read_verification_document" in p for p in probs),
              probs[:3])
    finally:
        with owner.cursor() as c:
            c.execute(f"revoke execute on function {RVD} from {grantee}")

check("ويسكت بعد سحبهما", not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))

print("\n— وجوابُ الفاحص واحدٌ لكل منادٍ —")
# `information_schema.role_table_grants` مُرشَّحٌ على أدوار المنادي، فالفاحصُ المبنيُّ
# عليها يرجع **صفر مشاكل** لـ `akar_app` على قاعدةٍ فيها ثغرتان — وهو الدورُ المقصود
# بالمنح. وفاحصٌ يُطمئن من يناديه ليس فاحصاً.
app = _connect("akar_app", os.environ.get("APP_DB_PASSWORD", ""))
app.autocommit = True
HOLE = "payments.answer_probe"
with owner.cursor() as c:
    c.execute(f"create table {HOLE} (id int primary key)")
    c.execute(f"alter table {HOLE} enable row level security")
    c.execute(f"alter table {HOLE} force row level security")
    c.execute(f"create policy answer_probe_read on {HOLE} for select using (true)")
    c.execute(f"grant delete on {HOLE} to akar_payments")
    c.execute(f"grant select on {HOLE} to akar_identity")
try:
    as_owner = {r[0] for r in q("select * from rls_enforcement_problems()")}
    with app.cursor() as c:
        c.execute("select * from rls_enforcement_problems()")
        as_app = {r[0] for r in c.fetchall()}
    check("المنادي بدور التطبيق يرى ما يراه المالك", as_owner == as_app,
          sorted(as_owner ^ as_app)[:3])
    check("وكلاهما يرى الثغرتين", len(as_owner) >= 2, sorted(as_owner)[:4])
finally:
    app.close()
    with owner.cursor() as c:
        c.execute(f"drop table {HOLE}")

print("\n— وطرقٌ تفلت من ترشيحٍ ساذج —")
# جدولٌ مقسَّم: الأبُ `relkind='p'`، واستعلامٌ عبره يرجع كلَّ الصفوف ولو كانت كلُّ
# قسمةٍ بسياسةٍ نافذة. فترشيحُ `'r'` وحده يترك أوسعَ بابٍ في المخطط.
with owner.cursor() as c:
    c.execute("create table listings.part_probe (id int, at date) partition by range (at)")
    c.execute("create table listings.part_probe_a partition of listings.part_probe"
              " for values from ('2026-01-01') to ('2027-01-01')")
    c.execute("alter table listings.part_probe_a enable row level security")
    c.execute("alter table listings.part_probe_a force row level security")
    c.execute("create policy part_probe_a_read on listings.part_probe_a"
              " for select using (true)")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("الأبُ المقسَّم بلا RLS يُرصد",
          any("part_probe" in p and "بلا RLS" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("drop table listings.part_probe")

# منظورٌ بلا security_invoker يعمل بصلاحية مالكه، فيقرأ عبر الحدّ بلا RLS
with owner.cursor() as c:
    c.execute("create view catalog.view_probe as select id, phone from identity.app_user")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("ومنظورٌ بلا security_invoker يُرصد",
          any("view_probe" in p for p in probs), probs[:3])
    with owner.cursor() as c:
        c.execute("alter view catalog.view_probe set (security_invoker = true)")
    check("ويسكت حين يصير بصلاحية المستعلِم",
          not [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
               if "view_probe" in p])
finally:
    with owner.cursor() as c:
        c.execute("drop view catalog.view_probe")

# عضويةٌ في دورٍ آخر: `noinherit` تمنع الوراثة الضمنية، و`set role` تتخطّاها
with owner.cursor() as c:
    c.execute("grant akar_payments to akar_catalog")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وعضويةُ دورٍ في دورٍ تُرصد",
          any("akar_catalog" in p and "عضو" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke akar_payments from akar_catalog")

# `usage` عابرة: تبقى بعد إعادة تطبيق السلسلة، فلا يكشفها إلا فحصٌ معلن
with owner.cursor() as c:
    c.execute("grant usage on schema listings to akar_catalog")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وusage على مخطط خدمةٍ أخرى تُرصد",
          any("akar_catalog" in p and "usage" in p and "listings" in p for p in probs),
          probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke usage on schema listings from akar_catalog")

# صلاحيةٌ افتراضية بلا مخطط: `defaclnamespace = 0`، تسري على كل مخططٍ قادم
with owner.cursor() as c:
    c.execute("alter default privileges grant delete on tables to akar_catalog")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وصلاحيةٌ افتراضية بلا مخطط تُرصد",
          any("بلا مخطط" in p and "akar_catalog" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("alter default privileges revoke delete on tables from akar_catalog")

# و`truncate` حذفٌ كـ `delete`
with owner.cursor() as c:
    c.execute("create table moderation.trunc_probe (id int primary key)")
    c.execute("alter table moderation.trunc_probe enable row level security")
    c.execute("alter table moderation.trunc_probe force row level security")
    c.execute("create policy trunc_probe_read on moderation.trunc_probe"
              " for select using (true)")
    c.execute("grant truncate on moderation.trunc_probe to akar_moderation")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وtruncate يُرصد كما يُرصد delete",
          any("trunc_probe" in p and "truncate" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("drop table moderation.trunc_probe")

check("ويسكت بعد إزالة الطرق كلِّها",
      not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))

print("\n— والصلاحيةُ الافتراضية الخطأ تُرصد داخل المخطط كذلك —")
# الفرعان (ي) و(ك): خطأٌ مؤجَّل — لا جدولَ اليوم، والجداولُ القادمة ترثه.
with owner.cursor() as c:
    c.execute("alter default privileges in schema catalog"
              " grant select on tables to akar_listings")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("صلاحيةٌ افتراضية تستهدف دورَ خدمةٍ أخرى تُرصد",
          any("الصلاحية الافتراضية في catalog" in p and "akar_listings" in p
              for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("alter default privileges in schema catalog"
                  " revoke select on tables from akar_listings")

with owner.cursor() as c:
    c.execute("alter default privileges in schema catalog"
              " grant delete on tables to akar_catalog")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وصلاحيةٌ افتراضية تمنح delete تُرصد",
          any("الصلاحية الافتراضية في catalog" in p and "delete" in p for p in probs),
          probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("alter default privileges in schema catalog"
                  " revoke delete on tables from akar_catalog")

check("ويسكت بعد سحبهما", not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))

print("\n— ونطاقُ الفاحص يتبع الكتالوج لا قائمةً مكتوبة —")
# مخططٌ عاشرٌ يُضاف غداً: قائمةٌ مكتوبة تعمى عنه، فيصير أوسعَ بابٍ في القاعدة —
# منظورٌ فيه يقرأ `identity.app_user` بصلاحية مالكه، والبوابةُ تقول «صفر مشاكل».
with owner.cursor() as c:
    c.execute("create schema beyond_the_nine")
try:
    with owner.cursor() as c:
        c.execute("create table beyond_the_nine.probe (id int primary key)")
        c.execute("create view beyond_the_nine.leak as"
                  " select id, phone from identity.app_user")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("جدولٌ بلا RLS في مخططٍ خارج التسعة يُرصد",
          any("beyond_the_nine.probe" in p and "بلا RLS" in p for p in probs), probs[:3])
    check("ومنظورٌ فيه بلا security_invoker يُرصد",
          any("beyond_the_nine.leak" in p for p in probs), probs[:3])

    with owner.cursor() as c:
        c.execute("grant usage on schema beyond_the_nine to public")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وusage لـ PUBLIC عليه يُرصد",
          any("PUBLIC" in p and "beyond_the_nine" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("drop schema beyond_the_nine cascade")

print("\n— ودورُ `public` الموروث لا يُحمِّر دفعةَ ترحيلٍ أخضر —")
# التذكرة 02 تنقل جداول الهوية ويظلّ التطبيق يقرؤها، وتشترط «أخضرُ في كل دفعة».
# فـ `akar_app` معفىً من فحوص العبور وحدها ما دام قائماً — ودورُ خدمةٍ لا يُعفى.
with owner.cursor() as c:
    c.execute("create table identity.migrated_probe (id int primary key)")
    c.execute("alter table identity.migrated_probe enable row level security")
    c.execute("alter table identity.migrated_probe force row level security")
    c.execute("create policy migrated_probe_read on identity.migrated_probe"
              " for select using (true)")
    c.execute("grant select, insert, update on identity.migrated_probe to akar_app")
try:
    check("منحُ الدور الموروث على جدولٍ مُرحَّل لا يُرصد",
          not [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
               if "migrated_probe" in p],
          q("select * from rls_enforcement_problems()"))

    with owner.cursor() as c:
        c.execute("grant select on identity.migrated_probe to akar_catalog")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("ومنحُ دورِ خدمةٍ على نفس الجدول يُرصد",
          any("akar_catalog" in p and "migrated_probe" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("drop table identity.migrated_probe")

check("ويسكت بعد إزالتهما", not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))

print("\n— والصلاحيةُ على عمودٍ صلاحيةٌ كاملة —")
# `grant select (phone)` يكفي لقراءة الهاتف ولا يظهر في `relacl` أصلاً.
with owner.cursor() as c:
    c.execute("grant select (phone) on identity.app_user to akar_catalog")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("منحُ عمودٍ لدورٍ من مخططٍ آخر يُرصد",
          any("العمود" in p and "app_user.phone" in p and "akar_catalog" in p
              for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke select (phone) on identity.app_user from akar_catalog")

print("\n— ودالةٌ تُنشأ في مخطط خدمةٍ لا تُترك لـ PUBLIC —")
# الصلاحياتُ الافتراضية تغطّي الجداول والتسلسلات لا الدوالّ، وحلقةُ 0007 تمرّ مرةً
# على `public` وحده. فبغير سحبٍ افتراضيٍّ لكل مخطط تكون أولُ دالةِ حدٍّ في تذكرة 13
# مكشوفةً لكل دورٍ في العنقود.
with owner.cursor() as c:
    c.execute("create function listings.gate_probe() returns int"
              " language sql security definer as $f$ select 1 $f$")
try:
    check("PUBLIC لا يملك execute على دالةٍ جديدة في مخطط خدمة",
          not q("select has_function_privilege('public', 'listings.gate_probe()',"
                " 'EXECUTE')")[0][0])
    check("ودورُ المخطط يملك execute عليها",
          q("select has_function_privilege('akar_listings',"
            " 'listings.gate_probe()', 'EXECUTE')")[0][0])
    check("ولا الفاحصُ يرصد عليها خللاً",
          not [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
               if "gate_probe" in p],
          q("select * from rls_enforcement_problems()"))
finally:
    with owner.cursor() as c:
        c.execute("drop function listings.gate_probe()")

print("\n— والمنظورُ المُجسَّد: لا علاجَ له إلا سحبُ المنح —")
# Postgres يرفض `security_invoker` على المُجسَّد، فهو أبداً بصلاحية مالكه. وفحصُ
# العبور لا يراه حين يُمنح **لدور مخططه هو** — وذلك بالضبط موضعُ الخرق.
with owner.cursor() as c:
    c.execute("create materialized view catalog.mv_leak as"
              " select id, phone from identity.app_user")
    c.execute("grant select on catalog.mv_leak to akar_catalog")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("مُجسَّدٌ يقرأ خارج مخططه وممنوحٌ لدور مخططه يُرصد",
          any("mv_leak" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("drop materialized view catalog.mv_leak")

with owner.cursor() as c:
    c.execute("create table catalog.mv_src (id int primary key)")
    c.execute("alter table catalog.mv_src enable row level security")
    c.execute("alter table catalog.mv_src force row level security")
    c.execute("create policy mv_src_read on catalog.mv_src for select using (true)")
    c.execute("create materialized view catalog.mv_local as select id from catalog.mv_src")
    c.execute("grant select on catalog.mv_local to akar_catalog")
try:
    check("ومُجسَّدٌ على بيانات مخططه وحده يُرصد كذلك — لا منحَ على مُجسَّد",
          any("mv_local" in p
              for p in (r[0] for r in q("select * from rls_enforcement_problems()"))),
          q("select * from rls_enforcement_problems()"))
finally:
    with owner.cursor() as c:
        c.execute("drop materialized view catalog.mv_local")
        c.execute("drop table catalog.mv_src")

# والذريعةُ التي كسرت الفحص الأضيق: وسيطٌ في نفس المخطط يُخفي ما وراءه
with owner.cursor() as c:
    c.execute("create view catalog.v_hop with (security_invoker = true) as"
              " select id, phone from identity.app_user")
    c.execute("create materialized view catalog.mv_hop as select * from catalog.v_hop")
    c.execute("grant select on catalog.mv_hop to akar_catalog")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("ومُجسَّدٌ يُخفي مصدرَه خلف وسيطٍ يُرصد",
          any("mv_hop" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("drop materialized view catalog.mv_hop")
        c.execute("drop view catalog.v_hop")

print("\n— ونطاقُ الأدوار ليس بادئةَ اسم —")
# دورٌ لا يحمل بادئةَ المشروع كان غيرَ مرئيٍّ بالكلية، وعضويةٌ فيه طريقٌ إلى
# دوالّ المستندات كلِّها: `grant akar_app to bi_reader`.
with owner.cursor() as c:
    c.execute("create role qa_rogue login")
    c.execute("grant usage on schema catalog to qa_rogue")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("دورٌ بغير بادئة المشروع يملك usage على مخططٍ محروسٍ يُرصد",
          any("qa_rogue" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke usage on schema catalog from qa_rogue")
        c.execute("drop role qa_rogue")

with owner.cursor() as c:
    c.execute("create role qa_reader login")
    c.execute("grant akar_app to qa_reader")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وعضويةُ دورٍ خارجيٍّ في دورٍ محروسٍ تُرصد",
          any("qa_reader" in p and "عضو" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke akar_app from qa_reader")
        c.execute("drop role qa_reader")

# والعضويةُ تُرصد من الطرف الآخر كذلك: دورُ نظامٍ لا يدخل في نطاق الأدوار أصلاً
# (`pg_*` مستثناة)، ومنحُه دوراً محروساً يعطيه ما للدور المحروس.
with owner.cursor() as c:
    c.execute("grant akar_app to pg_monitor")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("ومنحُ دورٍ محروسٍ لدورِ نظامٍ يُرصد",
          any("pg_monitor" in p and "عضو" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke akar_app from pg_monitor")

with owner.cursor() as c:
    c.execute("create role akar_ghost nologin")
    c.execute("grant usage on schema listings to akar_ghost")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("ودورٌ بلا دخولٍ لا يسقط من التغطية",
          any("akar_ghost" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke usage on schema listings from akar_ghost")
        c.execute("drop role akar_ghost")

print("\n— والدوالُّ المشتركة تُطابَق بمخططها —")
# دالةٌ مسمّاة `app_is_admin` في مخطط خدمةٍ ليست المشتركة، ولو أرجعت true دائماً.
with owner.cursor() as c:
    c.execute("create function catalog.app_is_admin() returns boolean"
              " language sql security definer as $f$ select true $f$")
    c.execute("grant execute on function catalog.app_is_admin() to akar_payments")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("دالةٌ باسمٍ مشتركٍ في مخططٍ آخر لا تُعفى",
          any("catalog.app_is_admin" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("drop function catalog.app_is_admin()")

print("\n— والمنحُ الناقص يُرصد كما يُرصد الزائد —")
# `0007` قبل سلاسل الخدمات لا يفشل، بل يترك الأدوارَ بلا execute على دوالّ
# الهوية — فترجع صفوفُها فارغةً بعد النشر. والفحصُ هو ما يحرس الترتيب.
with owner.cursor() as c:
    c.execute("revoke execute on function app_current_user() from akar_catalog")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("دورٌ بلا execute على دوالّ الهوية يُرصد",
          any("akar_catalog" in p and "بلا execute" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("grant execute on function app_current_user() to akar_catalog")

check("ويسكت بعد إعادة الجميع", not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))

print("\n— ولا حصانةَ بالملكية، ولا منحَ على جدولٍ أجنبي —")
# استثناءُ «مَن يملك مخططاً محروساً» من نطاق الأدوار كان حصانةً كاملة:
# `alter schema … owner to` يمحو كلَّ ملاحظات الدور، وفيها تجاوزُه RLS.
prev_owner = q("select pg_get_userbyid(nspowner) from pg_namespace"
               " where nspname = 'moderation'")[0][0]
with owner.cursor() as c:
    c.execute("alter schema moderation owner to akar_moderation")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("دورٌ يملك مخططاً محروساً يُرصد",
          any("akar_moderation" in p and "يملك المخطط" in p for p in probs), probs[:3])
    with owner.cursor() as c:
        c.execute("alter role akar_moderation superuser")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وملكيتُه لا تُسقط عنه فحصَ تجاوز RLS",
          any("akar_moderation" in p and "يتجاوز RLS" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("alter role akar_moderation nosuperuser")
        c.execute(f'alter schema moderation owner to "{prev_owner}"')

# الجدولُ الأجنبي: لا يقبل RLS أصلاً، فلا يُمنح لأحد — والمنحُ يُقرأ من العمود كذلك
# الامتدادُ يُسقط فقط إن أنشأه هذا الاختبار، والإعدادُ داخل `try` كبقية الفحوص:
# فشلٌ في الإعداد نفسه كان يترك الخادمَ والتعيينَ والجدولَ خلفه. والطقمُ يعتمد
# `postgres_fdw` — وهو في صورة `postgis/postgis:16-3.4` التي يستعملها المشروع.
fdw_pre = q("select exists (select 1 from pg_extension"
            " where extname = 'postgres_fdw')")[0][0]
try:
    with owner.cursor() as c:
        c.execute("create extension if not exists postgres_fdw")
        c.execute("create server qa_fdw foreign data wrapper postgres_fdw"
                  " options (host %s, port %s, dbname %s)",
                  (os.environ.get("DB_HOST", "localhost"),
                   os.environ.get("DB_PORT", "5433"),
                   os.environ.get("DB_NAME", "akar")))
        c.execute("create user mapping for postgres server qa_fdw"
                  " options (user 'postgres', password %s)",
                  (os.environ.get("POSTGRES_PASSWORD", ""),))
        c.execute("create foreign table catalog.ft_probe (id uuid, phone text)"
                  " server qa_fdw options (schema_name 'public',"
                  " table_name 'app_user')")

    # ولا يلزمه منحٌ صريح: الصلاحيةُ الافتراضية للمخطط تشمل الجداول الأجنبية،
    # فأيُّ جدولٍ أجنبيٍّ يُنشأ هنا **ممنوحٌ لدور المخطط لحظةَ إنشائه**.
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("جدولٌ أجنبيٌّ في مخططٍ محروسٍ يُرصد بلا منحٍ صريح",
          any("ft_probe" in p for p in probs), probs[:3])
    with owner.cursor() as c:
        c.execute("revoke all on catalog.ft_probe from akar_catalog")
        c.execute("grant select (phone) on catalog.ft_probe to akar_catalog")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("ومنحُ عمودٍ وحده يُرصد كذلك", any("ft_probe" in p for p in probs), probs[:3])
    with owner.cursor() as c:
        c.execute("revoke all on catalog.ft_probe from akar_catalog")
    check("ويسكت حين يُسحب المنح كلُّه",
          not [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
               if "ft_probe" in p],
          q("select * from rls_enforcement_problems()"))
finally:
    with owner.cursor() as c:
        c.execute("drop foreign table if exists catalog.ft_probe")
        c.execute("drop user mapping if exists for postgres server qa_fdw")
        c.execute("drop server if exists qa_fdw")
        if not fdw_pre:
            c.execute("drop extension if exists postgres_fdw")

# ومنحُ عمودٍ على مُجسَّد: قاعدةٌ تقرأ الجدولَ وحده يتخطّاها
# والمنحُ على مستوى العمود وحده: يُسحب أولاً ما منحته الصلاحيةُ الافتراضية،
# وإلا كان المنحُ على مستوى الجدول قائماً فلا يُختبر مسارُ العمود أصلاً.
with owner.cursor() as c:
    c.execute("create materialized view catalog.mv_col as"
              " select id, phone from identity.app_user")
    c.execute("revoke all on catalog.mv_col from akar_catalog")
    c.execute("grant select (phone) on catalog.mv_col to akar_catalog")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("ومنحُ عمودٍ على مُجسَّد يُرصد", any("mv_col" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("drop materialized view catalog.mv_col")

check("ويسكت بعد إزالتها", not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))

print("\n— ونطاقُ الأدوار لا يشمل مَن لا شأنَ له بالمشروع —")
# عنقودٌ فيه دورٌ فائقُ الصلاحية خارج المشروع — وهو الحالُ على كل خدمةٍ مُدارة —
# كان يُحمِّر الفرعَ (أ) أبداً بلا ذنب. والنطاقُ الآن: مَن مسّ عالمَ المشروع.
with owner.cursor() as c:
    c.execute("create role qa_outsider login superuser")
try:
    check("دورٌ فائقُ الصلاحية لا يمسّ المشروع لا يدخل النطاق",
          not [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
               if "qa_outsider" in p],
          q("select * from rls_enforcement_problems()"))
    with owner.cursor() as c:
        c.execute("grant usage on schema listings to qa_outsider")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("فإن مسّه دخل: منحٌ مُعلَنٌ على مخططٍ محروس يُدخله",
          any("qa_outsider" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke usage on schema listings from qa_outsider")
        c.execute("drop role qa_outsider")

# ودورُ الهجرات مُعرَّفٌ بما سُجّل وقت التطبيق، لا بـ oid 10 — فهو على خدمةٍ
# مُدارة دورُ المزوّد لا دورُك.
check("دورُ الهجرات مُسجَّلٌ على القاعدة",
      bool(q("select current_setting('akar.migration_role', true)")[0][0]),
      q("select current_setting('akar.migration_role', true)"))
check("وهو خارج نطاق الأدوار",
      not [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
           if q("select current_setting('akar.migration_role', true)")[0][0] in p])

print("\n— ومنحُ العمود يُرصد حيث يُرصد منحُ الجدول —")
# قاعدتان تقرآن المنح: «جدولٌ موثَّق functions only» و«update على سجل الأحداث».
# كانتا تقرآن `relacl` وحده، فمنحُ عمودٍ يتخطّاهما — وهو نفسُ خلل المُجسَّد.
with owner.cursor() as c:
    c.execute("grant select (wrapped_key) on verification.verification_document to akar_app")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("منحُ عمودٍ على جدولٍ موثَّق functions only يُرصد",
          any("verification_document" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke select (wrapped_key) on verification.verification_document from akar_app")

with owner.cursor() as c:
    c.execute("grant update (payload) on public.event to akar_app")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("ومنحُ عمودٍ بـ update على سجل الأحداث يُرصد",
          any("event" in p and "update" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke update (payload) on public.event from akar_app")

print("\n— مخططُ الامتداد: `usage` عليه شرطُ استعماله، والاستثناءُ ضيّقٌ بقصد —")
# صورةُ `postgis/postgis:16-3.4` تُنشئ `postgis_topology` في سكربت تهيئتها، فيُنشأ
# مخطط `topology` وتُمنح PUBLIC عليه `usage` — ولا هو عضوٌ في الامتداد ولا يحوي
# كائناتِه وحدها، فلا يُمسكه استثناءُ `guarded`. ويُستثنى من فحص `usage` وحده.
#
# والاستثناءُ **لا يشمل مخطط خدمة** ولو صار موطنَ امتداد: سطرٌ واحد
# (`alter extension pgcrypto set schema identity`) كان يُسكت الفرعَ عن مخططٍ
# محروسٍ كاملاً، فيقول الفاحصُ «صفر مشاكل» وPUBLIC يملك `usage` عليه. فيُختبر
# الطرفان: ما يُستثنى وما لا يُستثنى.
#
# والامتدادُ يُعاد كما كان، والإعدادُ داخل `try`: فشلٌ فيه كان يترك المخططَ خلفه،
# ووجودُ `citext` قبلاً يجعل الإنشاءَ لا عملَ له فلا يدخل المخططُ `ext_schema`.
citext_pre = q("select exists (select 1 from pg_extension"
               " where extname = 'citext')")[0][0]
try:
    with owner.cursor() as c:
        if citext_pre:
            c.execute("drop extension citext cascade")
        c.execute("create schema ext_probe")
        c.execute("create extension citext schema ext_probe")
        c.execute("grant usage on schema ext_probe to akar_listings")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("usage على مخطط امتدادٍ لا يُرصد: هو شرطُ استعماله",
          not any("ext_probe" in p for p in probs), probs[:3])

    # والجدولُ بـRLS مُفعَّل: بغيره يُرصد لغياب RLS (الفرع ج) فيمرّ التأكيدُ
    # ومسارُ المنح ميت. والتأكيدُ على سطر المنح بعينه لا على ذكر الاسم.
    with owner.cursor() as c:
        c.execute("create table ext_probe.t_probe (id int)")
        c.execute("alter table ext_probe.t_probe enable row level security")
        c.execute("alter table ext_probe.t_probe force row level security")
        c.execute("create policy p_probe on ext_probe.t_probe using (true)")
        c.execute("grant select on ext_probe.t_probe to akar_listings")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("ومنحُ جدولٍ داخله يُرصد: الاستثناءُ على usage وحده",
          any("t_probe" in p and "SELECT" in p.upper() for p in probs), probs[:3])

    # والطرفُ الثاني: مخططُ خدمةٍ لا يصير مستثنىً بأن يُنقل إليه امتداد.
    with owner.cursor() as c:
        c.execute("drop table ext_probe.t_probe")
        c.execute("grant usage on schema identity to akar_payments")
        c.execute("alter extension citext set schema identity")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("ونقلُ امتدادٍ إلى مخطط خدمةٍ لا يُسكت الفحصَ عنه",
          any("identity" in p and "usage" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("revoke usage on schema identity from akar_payments")
        c.execute("drop extension if exists citext cascade")
        c.execute("drop schema if exists ext_probe cascade")
        if citext_pre:
            c.execute("create extension citext")

check("ويسكت بعد سحبهما", not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))


print("\n— والنسخةُ الدخيلةُ في `public` تُفشِل الفاحص (#232) —")
# **حارسٌ بلا اختبارٍ سلبيٍّ لا يُعرف أنه يحرس** — وهذا هو بندُ التذكرة الأهمّ.
# والعطبُ الذي وقع فعلاً: `create or replace function` **بلا تأهيلٍ بالمخطط** أنشأ
# نسخةً ثانيةً من `authorize_document_read` في `public` بدل أن يستبدل الأصلَ في
# `verification`. فلا خطأٌ ارتفع، ولا حمرةٌ ظهرت، **ومرّ الفحصُ لأنه كان يسأل
# النسخةَ الدخيلة** — فظُنّت الثغرةُ مُغلَقةً وهي مفتوحة. فيُعاد صنعُ العطب عمداً
# هنا، ويُتحقَّق أن البوّابةَ تحمرّ عليه.

# ١ · والحالُ القائم نظيفٌ أولاً، وهذا نصفُ الاختبار: دوالُّ المنصّة تسكن `public`
# **بقصد** (`app_current_user()` · `app_is_admin()` · `app_is_reviewer()` ·
# `event_is_append_only()` · `rls_enforcement_problems()`). فلو كان الفرعُ يرصد
# السكنى لا الازدواجَ لاحمرّ عليها كلِّها، ولصار حارساً يُسكَت عنه فلا يحرس شيئاً.
check("ولا نسخةَ دخيلةٌ على الحال القائم — ودوالُّ المنصّة في public لا تُرصد",
      not [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
           if "دخيل" in p],
      [p for p in (r[0] for r in q("select * from rls_enforcement_problems()"))
       if "دخيل" in p])

# ٢ · ثم النسخةُ الدخيلةُ بعينها: نفسُ الاسم ونفسُ التوقيع في `public`، والأصلُ
# قائمٌ في `verification` — وهي الحالُ التي وقعت حرفاً بحرف.
with owner.cursor() as c:
    c.execute("create or replace function public.authorize_document_read(p_document_id uuid)"
              " returns uuid language sql as $probe$ select p_document_id $probe$")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("نسخةٌ ثانيةٌ من authorize_document_read في public تُفشِل الفاحص",
          any("authorize_document_read" in p and "دخيل" in p for p in probs), probs[:3])
    check("ويُسمّي الفاحصُ المخططَ الذي فيه الأصل",
          any("authorize_document_read" in p and "verification" in p for p in probs),
          probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("drop function if exists public.authorize_document_read(uuid)")

check("ويسكت بعد إسقاطها", not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))

# ٣ · ويسري على **كلِّ** دالّةٍ لا على دالّةِ المستند وحدها: أيُّ الدوالِّ أمنيةٌ
# يُعرف بعد الحادثة لا قبلها، فاسمٌ لا شأنَ له بالأمن اليوم يُرصد كما تُرصد هي.
with owner.cursor() as c:
    c.execute("create or replace function catalog.shadow_probe() returns int"
              " language sql as $probe$ select 1 $probe$")
    c.execute("create or replace function public.shadow_probe() returns int"
              " language sql as $probe$ select 2 $probe$")
try:
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وأيُّ اسمٍ في public له نظيرٌ في مخططٍ مسمّى يُرصد، لا الدوالُّ الأمنية وحدها",
          any("shadow_probe" in p and "catalog" in p for p in probs), probs[:3])

    # **وبحِملٍ مختلفٍ كذلك**: المطابقةُ بالاسم لا بالتوقيع. نسخةٌ في `public`
    # باسمِ دالّةِ حدٍّ وبحِملٍ مختلفٍ قليلاً هي ما يختاره مُحلِّلُ الأنواع حين يلزم
    # تحويلٌ ضمنيّ — فالرصدُ يُوسَّع وإن كان الإعفاءُ (`shared_fn`) يُضيَّق.
    with owner.cursor() as c:
        c.execute("drop function public.shadow_probe()")
        c.execute("create or replace function public.shadow_probe(p int) returns int"
                  " language sql as $probe$ select p $probe$")
    probs = [r[0] for r in q("select * from rls_enforcement_problems()")]
    check("وبحِملٍ مختلفٍ كذلك: المطابقةُ بالاسم لا بالتوقيع",
          any("shadow_probe" in p and "catalog" in p for p in probs), probs[:3])
finally:
    with owner.cursor() as c:
        c.execute("drop function if exists public.shadow_probe()")
        c.execute("drop function if exists public.shadow_probe(int)")
        c.execute("drop function if exists catalog.shadow_probe()")

check("ويسكت بعد إسقاطهما", not q("select * from rls_enforcement_problems()"),
      q("select * from rls_enforcement_problems()"))

print(f"\n{'=' * 48}\nنجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
