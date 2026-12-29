"""القيمُ القابلة للضبط: كلُّ خدمةٍ تملك ما تستهلكه — #90 · MELK-0023.

**ولا جدولَ إعداداتٍ مشترك**: جدولٌ تقرأه كلُّ الخدمات قاعدةٌ مشتركةٌ بتسميةٍ
أخرى. والقراءةُ عبر حدٍّ أسوأُ من المشاركة نفسها — تبعيةٌ متزامنةٌ في مسارٍ قد
يكون حرجاً، لقيمةٍ لا تتغيّر إلا نادراً.

**وثلاثةٌ تبقى في كل الأحوال**: لا ثابتَ احتياطياً في الكود (غيابُ المفتاح يفشل
بصوت) · تعديلٌ بلا نشر إصدار · وأثرٌ بفاعلٍ ووقت على كل تعديل.
"""
import inspect
import os
import pathlib
import sys
import psycopg2

DENIED = "42501"
RAISED = "P0001"
SCHEMAS = (
    "identity", "verification", "catalog", "listings", "payments",
    "messaging", "discovery", "moderation", "analytics",
)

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


def val(sql, params=None):
    try:
        with owner.cursor() as c:
            c.execute(sql, params)
            row = c.fetchone()
            return row[-1] if row else None
    except psycopg2.Error:
        owner.rollback()
        return None


print("\n=== 1. الشكلُ واحدٌ في المخططات التسعة ===")

for s in SCHEMAS:
    tables = {r[0] for r in q(
        """select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
           where n.nspname = %s and c.relname in ('setting', 'setting_change')""", (s,))}
    check(f"{s}: جدولا القيم والأثر", tables == {"setting", "setting_change"}, str(tables))
    fn = val(
        """select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
           where n.nspname = %s and p.proname = 'setting'""", (s,))
    check(f"{s}: دالّةُ القراءة", fn == 1, str(fn))


print("\n=== 2. غيابُ المفتاح يفشل بصوت ===")

# **وهذا هو البندُ الحاكم.** الثابتُ الاحتياطي يعني قيمتين للحقّ الواحد، وتُقرأ
# إحداهما حين تُنسى الأخرى. فالغيابُ خطأٌ يُرفع، لا `null` يُمرَّر فيُقرأ صفراً
# أو فراغاً في منطقٍ أبعد بكثير من موضع العطب.
missing = None
try:
    with owner.cursor() as c:
        c.execute("select verification.setting('مفتاحٌ لا وجودَ له')")
except psycopg2.Error as exc:
    missing = exc.pgcode
    owner.rollback()
check("مفتاحٌ غائبٌ يرفع خطأً لا يُرجع null", missing == RAISED, str(missing))

ident = None
try:
    with owner.cursor() as c:
        c.execute("select identity.setting('مفتاحٌ لا وجودَ له')")
except psycopg2.Error as exc:
    ident = exc.pgcode
    owner.rollback()
check("وفي كل مخططٍ لا في واحد", ident == RAISED, str(ident))


print("\n=== 3. والأثرُ شرطُ الكتابة لا عادةٌ حسنة ===")

ACTOR = "90000000-0000-4000-8000-000000000001"
with owner.cursor() as c:
    c.execute(
        """insert into identity.app_user (id, phone, given_name, father_name,
                                          grandfather_name, family_name, is_admin)
           values (%s, '+201000000901', 'ضابطُ قيمٍ', 'أحمد', 'علي', 'متولي', true)
           on conflict (id) do nothing""", (ACTOR,))
    c.execute("select set_config('app.user_id', %s, false)", (ACTOR,))
    c.execute(
        """insert into verification.setting (key, value, updated_by)
           values ('مفتاحُ اختبارٍ', 'أ', %s)
           on conflict (key) do update set value = 'أ'""", (ACTOR,))

before = val("select count(*) from verification.setting_change where key = 'مفتاحُ اختبارٍ'")
with owner.cursor() as c:
    c.execute("select set_config('app.user_id', %s, false)", (ACTOR,))
    c.execute("update verification.setting set value = 'ب' where key = 'مفتاحُ اختبارٍ'")
after = val("select count(*) from verification.setting_change where key = 'مفتاحُ اختبارٍ'")
check("تعديلُ قيمةٍ يكتب أثراً من نفسه", after == before + 1, f"{before} → {after}")

trace = q(
    """select old_value, new_value, changed_by is not null, changed_at is not null
       from verification.setting_change where key = 'مفتاحُ اختبارٍ'
       order by id desc limit 1""")
check("والأثرُ فيه القيمتان والفاعلُ والوقت",
      trace and trace[0][1] == 'ب' and trace[0][2] and trace[0][3], str(trace))

# ومسارٌ لا يمرّ بالطبقة الوسيطة يفشل بصوت: الأثرُ بلا فاعلٍ أثرٌ لا يُحاسَب به.
with owner.cursor() as c:
    c.execute("select set_config('app.user_id', '', false)")
no_actor = None
try:
    with owner.cursor() as c:
        c.execute("update verification.setting set value = 'ج' where key = 'مفتاحُ اختبارٍ'")
except psycopg2.Error as exc:
    no_actor = exc.pgcode
    owner.rollback()
check("وتعديلٌ بلا هوية يُرفض بصوت", no_actor == RAISED, str(no_actor))

append_only = None
try:
    with owner.cursor() as c:
        c.execute("select set_config('app.user_id', %s, false)", (ACTOR,))
        c.execute("delete from verification.setting_change where key = 'مفتاحُ اختبارٍ'")
except psycopg2.Error as exc:
    append_only = exc.pgcode
    owner.rollback()
check("والأثرُ مُضافٌ فقط: لا حذفَ منه", append_only is not None, str(append_only))


print("\n=== 4. ولا تقرأ خدمةٌ قيمةَ خدمةٍ أخرى ===")

svc = _connect("akar_catalog", os.environ.get("SERVICE_DB_PASSWORD", ""),
               options="-c search_path=pg_catalog")
svc.autocommit = True


def svc_try(sql):
    try:
        with svc.cursor() as c:
            c.execute(sql)
        return None
    except psycopg2.Error as exc:
        return exc.pgcode


check("دورُ catalog يقرأ قيمَه", svc_try("select count(*) from catalog.setting") is None)
check("ولا يقرأ قيمَ verification",
      svc_try("select count(*) from verification.setting") == DENIED,
      str(svc_try("select count(*) from verification.setting")))
check("ولا ينادي دالّةَ قراءتها",
      svc_try("select verification.setting('أيّ')") == DENIED)

# **والمفاتيحُ تُضاف بهجرةٍ لا في التشغيل**: مفتاحٌ جديدٌ يعني مُستهلِكاً جديداً،
# وذاك كودٌ يُنشر. أما **القيمةُ** فتتغيّر بلا نشرٍ — وهذا هو الفرق.
for priv, expect in (("UPDATE", True), ("INSERT", False), ("DELETE", False)):
    granted = q("select has_table_privilege('akar_catalog', 'catalog.setting', %s)",
                (priv,))[0][0]
    check(f"ودورُه {'يملك' if expect else 'لا يملك'} {priv} على قيمِه",
          granted is expect, str(granted))


print("\n=== 5. ولا ثابتَ احتياطياً في الكود ===")

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from _shared.settings_store import setting  # noqa: E402

sig = inspect.signature(setting)
check(
    "دالّةُ القراءة في الكود بلا وسيطٍ افتراضي",
    all(p.default is inspect.Parameter.empty for p in sig.parameters.values()),
    str(sig),
)

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
