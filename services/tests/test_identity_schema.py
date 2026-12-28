"""ترحيل `identity`: جداولُ الهوية في مخططها، والنظامُ يعمل بعدها كما كان.

المرجع: `.scratch/07-schema-per-service/issues/02-migrate-identity-schema.md` ·
MELK-0022 · و`db/migrations/0006` الفرع (ك): الدورُ الموروث يُعفى من فحوص
العبور ما دامت تذاكرُ الترحيل تنقل جداولَه.

على Postgres حقيقي: RLS والدوالُّ ذاتُ `security definer` لا وجودَ لها في قاعدةٍ
موهومة (ADR-0005).
"""
import os
import psycopg2

DENIED = "42501"
FK_VIOLATION = "23503"
TABLES = ("app_user", "device_binding", "phone_challenge", "push_token")

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def _connect(user, password, options=None):
    kw = {"options": options} if options else {}
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=user,
        password=password,
        dbname=os.environ.get("DB_NAME", "akar"),
        **kw,
    )


owner = _connect("postgres", os.environ.get("POSTGRES_PASSWORD", ""))
owner.autocommit = True


def q(sql, params=None):
    with owner.cursor() as c:
        c.execute(sql, params)
        return c.fetchall()


def ex(sql, params=None):
    with owner.cursor() as c:
        c.execute(sql, params)


def val(sql, params=None):
    """قيمةٌ واحدة، أو None إن سقط الاستعلام.

    الجدولُ غيرُ المنقول يجعل البذرةَ نفسَها تسقط، فيموت الطقمُ قبل أن يقول
    أيَّ تحقّقٍ سقط — وخطأُ تنفيذٍ ليس أحمرَ بعد. فالسقوطُ يُترجَم إلى FAIL.
    """
    try:
        with owner.cursor() as c:
            c.execute(sql, params)
            return c.fetchone()[-1]
    except psycopg2.Error:
        owner.rollback()
        return None


print("\n=== 1. الجداول الأربعة في مخطط identity ===")

for table in TABLES:
    here = q(
        """select n.nspname from pg_class c
           join pg_namespace n on n.oid = c.relnamespace
           where c.relname = %s and n.nspname in ('public', 'identity')""",
        (table,),
    )
    check(f"{table} في identity وحده", here == [("identity",)], str(here))


print("\n=== 2. دورُ identity يعمل على جداوله، ولا يحذف ===")

svc = _connect(
    "akar_identity",
    os.environ.get("SERVICE_DB_PASSWORD", ""),
    options="-c search_path=pg_catalog",
)
svc.autocommit = True


def svc_try(sql, params=None):
    try:
        with svc.cursor() as c:
            c.execute(sql, params)
        return True, None
    except psycopg2.Error as exc:
        return False, exc.pgcode


for table in TABLES:
    done, code = svc_try(f"select count(*) from identity.{table}")
    check(f"يقرأ identity.{table}", done, code or "")

done, code = svc_try("delete from identity.app_user where false")
check("ولا يحذف من app_user", not done and code == DENIED, code or "نجح الحذف")

# والمخططُ مؤهَّلٌ في كل مرجع: الاتصالُ أعلاه بـ`search_path=pg_catalog`، فلو كان
# أيُّ مرجعٍ في السياسات أو الدوالّ متّكلاً على المسار لسقط هنا لا في الإنتاج.
done, code = svc_try("select id from identity.app_user limit 1")
check("ولا يتّكل على search_path ليجد جدولَه", done, code or "")


# ═══ الدورُ الموروث: عبورٌ مُبارَكٌ إلى identity، ومسحوبٌ من catalog ═══
# هذا التوزيعُ بعينه هو ما تقوم عليه 0002: `identity.app_user` يقرؤه الدورُ
# الموروث من مسارٍ قائمٍ تحت سياسة `user_self`، و`catalog.property` لا يقرؤه
# (إسقاطٌ محليٌّ يُغني عنه) فسُحبت صلاحيتُه. وبغير `usage` على المخطط تسقط
# القراءةُ الأولى بـ42501 — والسقوطُ يظهر هنا تحقّقاً أحمرَ لا انهياراً في بذرةِ
# طقمٍ آخر.
app = _connect(
    os.environ.get("APP_DB_USER", "akar_app"),
    os.environ.get("APP_DB_PASSWORD", ""),
    options="-c search_path=pg_catalog",
)
app.autocommit = True


def app_try(sql):
    try:
        with app.cursor() as c:
            c.execute(sql)
        return True, None
    except psycopg2.Error as exc:
        return False, exc.pgcode


done, code = app_try("select count(*) from identity.app_user")
check("والدورُ الموروث يقرأ identity.app_user", done, code or "")
done, code = app_try("select count(*) from identity.device_binding")
check("ويقرأ identity.device_binding", done, code or "")
done, code = app_try("select count(*) from catalog.property")
check("ولا يقرأ catalog.property — سُحبت صلاحيتُه هناك",
      not done and code == DENIED, code or "نجحت القراءة")

print("\n=== 3. دوالُّ الهوية تعمل بعد النقل ===")

ADMIN = "28000000-0000-4000-8000-000000000001"
PLAIN = "28000000-0000-4000-8000-000000000002"
try:
    ex(
        """insert into identity.app_user (id, phone, given_name, father_name,
                                          grandfather_name, family_name, is_admin, is_blocked)
           values (%s, '+201000000281', 'إدارةُ اختبارِ الترحيل', 'أحمد', 'علي', 'متولي', true, false),
                  (%s, '+201000000282', 'مستخدمُ اختبارِ الترحيل', 'أحمد', 'علي', 'متولي', false, false)
           on conflict (id) do nothing""",
        (ADMIN, PLAIN),
    )
except psycopg2.Error:
    owner.rollback()

check(
    "app_current_user تُرجع الهوية المضبوطة",
    val("select set_config('app.user_id', %s, true), public.app_current_user()", (PLAIN,))
    == PLAIN,
)
# `app_is_admin()` تقرأ `app_user` — وهي الآن في مخططٍ آخر. وجسمُها كان بمرجعٍ
# غير مؤهَّل: يبقى مربوطاً بالجدول بعد النقل لأن SQL يُحَلّ وقت الإنشاء، لكنّ
# أولَ `create or replace` بعدُ كان سيسقط. فالتأهيلُ يقول المقصود.
check(
    "app_is_admin تقرأ app_user في مخططه الجديد",
    val("select set_config('app.user_id', %s, true), public.app_is_admin()", (ADMIN,)) is True,
)
check(
    "ولا تُعطي الإدارةَ لغير الإدارة",
    val("select set_config('app.user_id', %s, true), public.app_is_admin()", (PLAIN,)) is False,
)
check(
    "وجسمُ app_is_admin يؤهّل مخططَ الجدول",
    "identity.app_user" in (val(
        "select prosrc from pg_proc where proname = 'app_is_admin'"
    ) or ""),
)


print("\n=== 4. المفاتيح الواردة تشير إلى identity.app_user وتُنفِذ ===")

refs = q(
    """select t.relname from pg_constraint c
       join pg_class t on t.oid = c.conrelid
       join pg_class r on r.oid = c.confrelid
       join pg_namespace rn on rn.oid = r.relnamespace
       where c.contype = 'f' and r.relname = 'app_user' and rn.nspname = 'identity'
       order by t.relname""",
)
check("مفاتيحُ app_user الواردة أكثرُ من واحد", len(refs) >= 5, str(refs))

bad = None
try:
    ex(
        """insert into identity.device_binding (user_id, device_hash)
           values (%s, 'لا-مستخدمَ-بهذا-المعرّف')""",
        ("28000000-0000-4000-8000-0000000000ff",),
    )
except psycopg2.Error as exc:
    bad = exc.pgcode
    owner.rollback()
check("وربطُ جهازٍ بمستخدمٍ غيرِ موجودٍ يُرفض", bad == FK_VIOLATION, str(bad))


print("\n=== 5. الحدُّ قائمٌ على الجداول المنقولة ===")

for table in TABLES:
    rows = q(
        """select c.relrowsecurity, c.relforcerowsecurity,
                  (select count(*) from pg_policy p where p.polrelid = c.oid)
           from pg_class c join pg_namespace n on n.oid = c.relnamespace
           where n.nspname = 'identity' and c.relname = %s""",
        (table,),
    )
    row = rows[0] if rows else (None, None, 0)
    check(f"{table}: RLS نافذٌ وموجَّهٌ وبسياسة", bool(row[0] and row[1] and row[2] > 0), str(row))

check(
    "والفاحصُ لا يرصد خللاً",
    q("select count(*) from rls_enforcement_problems()")[0][0] == 0,
    str(q("select * from rls_enforcement_problems()")),
)

print("\n=== 6. الهجرةُ تُعاد تطبيقها على قاعدةٍ منقولةٍ أصلاً ===")

# `db/apply.sh` يطبّق السلسلةَ كاملةً في كل مرة، و`alter table ... set schema`
# على جدولٍ منقولٍ يسقط بـ42P07. فالحارسُ ليس تجميلاً: بغيره يموت التطبيقُ
# الثاني من **أول** هجرةٍ في السلسلة، وقبل أن تصل إلى ما يخصّها.
import pathlib
import subprocess

again = subprocess.run(
    ["psql", "-h", os.environ.get("DB_HOST", "localhost"),
     "-p", os.environ.get("DB_PORT", "5433"), "-U", "postgres",
     "-d", os.environ.get("DB_NAME", "akar"), "-v", "ON_ERROR_STOP=1", "-q",
     "-f", str(pathlib.Path(__file__).resolve().parents[2]
               / "db/identity/migrations/0002_identity_tables.sql")],
    env={**os.environ, "PGPASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
         "PGCLIENTENCODING": "UTF8"},
    capture_output=True, text=True,
)
check("تطبيقُها مرةً ثانيةً لا يسقط", again.returncode == 0,
      (again.stderr or "").strip()[:200])

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
