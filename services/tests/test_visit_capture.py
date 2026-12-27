"""سطحُ الالتقاط: يكتب ولا يقرأ، والسجلُّ مُضافٌ فقط — MELK-0051.

المرجع: MELK-0051 (قياسُ الزيارة للتسويق) · MELK-0025 (لا سطحَ إداريٍّ على
البوّابة العامة) · MELK-0022 (لا انضمامَ عبر الحدّ) · MELK-0023 (قيمةٌ مضبوطة).

**وأهمُّ ما هنا أن دورَ الخدمة لا يرى ما كتب.** سياساتُ `analytics` تعطي
`select` لـ`app_is_admin()` وحدَه، فنقطةُ الالتقاط — وهي النقطةُ الوحيدةُ
المكشوفةُ للزوار كلِّهم — **لا يُستخرَج منها سجلُّ تصفُّحِ أحد**. وهذه خاصيةٌ
تُفحَص لا تُوعَد: سياسةُ قراءةٍ واحدةٌ تُضاف سهواً تُلغيها بلا أن يفشل شيء.

يحتاج Postgres نافذاً بعد `db/apply.sh`.
"""
import os
import sys
import uuid
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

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
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get("MIGRATION_DB_PASSWORD",
                                os.environ.get("POSTGRES_PASSWORD", "")),
        dbname=os.environ.get("DB_NAME", "akar"),
    )


def service_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user="akar_analytics",
        password=os.environ.get("ANALYTICS_DB_PASSWORD",
                                os.environ.get("SERVICE_DB_PASSWORD", "")),
        dbname=os.environ.get("DB_NAME", "akar"),
    )


conn = owner_conn()
conn.autocommit = True
TABLES = ("visitor", "visit", "visit_event")

print("\n=== 1. RLS نافذٌ ومفروضٌ على الثلاثة ===")
with conn.cursor() as c:
    c.execute(
        "select relname, relrowsecurity, relforcerowsecurity from pg_class c"
        " join pg_namespace n on n.oid = c.relnamespace"
        " where n.nspname = 'analytics' and relname = any(%s)", [list(TABLES)])
    state = {r[0]: (r[1], r[2]) for r in c.fetchall()}
for t in TABLES:
    # **`force` لا `enable` وحدَه**: `enable` لا يسري على مالك الجدول، فيبقى
    # بابٌ مفتوحٌ لمن يتّصل بدور الهجرات.
    check(f"`{t}`: RLS نافذٌ ومفروض", state.get(t) == (True, True), str(state.get(t)))

print("\n=== 2. ولا سياسةَ قراءةٍ لغير الإدارة ===")
with conn.cursor() as c:
    c.execute(
        "select tablename, policyname, coalesce(qual,'') from pg_policies"
        " where schemaname = 'analytics' and cmd = 'SELECT'")
    reads = c.fetchall()
check("لكل جدولٍ سياسةُ قراءةٍ واحدة", len(reads) == 3, str(reads))
# **و`reads` شرطٌ في الفحص التالي لا زينة**: `all()` على قائمةٍ فارغةٍ تُرجع
# `True`. فحين لم تكن الجداولُ مطبَّقةً بعدُ مرّ هذا الفحصُ أخضرَ على لا شيء —
# وهو عينُ عطب `#220` الذي أصلحناه، وقع في اختبارٍ كتبتُه لأحرس به.
check("وكلُّها تحرس بـapp_is_admin()",
      bool(reads) and all("app_is_admin" in q for _, _, q in reads), str(reads))

print("\n=== 3. ودورُ الخدمة يكتب ولا يقرأ ===")
visitor_id, visit_id = str(uuid.uuid4()), str(uuid.uuid4())
svc = service_conn()
wrote = read_back = None
try:
    with svc, svc.cursor() as c:
        # هويةٌ غيرُ إدارية: هذا هو حالُ نقطة الالتقاط في الإنتاج.
        c.execute("select set_config('app.user_id', %s, true)", [str(uuid.uuid4())])
        c.execute("insert into analytics.visitor (id) values (%s)", [visitor_id])
        c.execute("insert into analytics.visit (id, visitor_id, admin_area_code,"
                  " geo_source) values (%s, %s, 'EG007', 'ip')",
                  [visit_id, visitor_id])
        c.execute("insert into analytics.visit_event (visit_id, kind, area_id)"
                  " values (%s, 'page_view', 'EG007014')", [visit_id])
        wrote = True
except psycopg2.Error as exc:
    wrote = f"رُفضت الكتابة: {exc.pgcode}"
check("يكتب الزائرَ والجلسةَ والحدث", wrote is True, str(wrote))

with svc, svc.cursor() as c:
    c.execute("select set_config('app.user_id', %s, true)", [str(uuid.uuid4())])
    c.execute("select count(*) from analytics.visit_event where visit_id = %s",
              [visit_id])
    read_back = c.fetchone()[0]
# **صفرٌ لا خطأ**: RLS تُخفي الصفوفَ ولا ترفع استثناءً — وهو المقصود هنا.
check("ولا يقرأ ما كتب (MELK-0025)", read_back == 0, f"قرأ {read_back}")

print("\n=== 4. والإدارةُ تقرؤه ===")
with conn.cursor() as c:
    c.execute("select count(*) from analytics.visit_event where visit_id = %s",
              [visit_id])
    check("بدور الهجرات يُقرأ الصفّ", c.fetchone()[0] == 1)

print("\n=== 5. والسجلُّ مُضافٌ فقط ===")
for verb, sql in (("تعديل", "update analytics.visit_event set kind = 'search'"
                            " where visit_id = %s"),
                  ("حذف", "delete from analytics.visit_event where visit_id = %s")):
    denied = None
    try:
        with conn.cursor() as c:
            c.execute(sql, [visit_id])
    except psycopg2.Error as exc:
        denied = str(exc)
    check(f"لا {verb} لحدث",
          denied is not None and "مُضاف فقط" in denied, str(denied)[:110])

with conn.cursor() as c:
    c.execute("select has_table_privilege('akar_analytics',"
              " 'analytics.visit_event', 'update')")
    # **حارسان لا حارسٌ واحد**: المُشغِّلُ يمنع والصلاحيةُ تمنع.
    check("وصلاحيةُ update مسحوبةٌ عن دور الخدمة", c.fetchone()[0] is False)

print("\n=== 6. والربطُ بالحساب مرةً واحدةً، وبلا مفتاحٍ أجنبيّ ===")
with conn.cursor() as c:
    c.execute("select count(*) from pg_constraint con"
              " join pg_class t on t.oid = con.conrelid"
              " join pg_namespace n on n.oid = t.relnamespace"
              " where n.nspname = 'analytics' and t.relname = 'visitor'"
              " and con.contype = 'f'")
    # MELK-0022: `account_id` إسقاطٌ محليّ. ومفتاحٌ أجنبيٌّ إلى `identity` يعمل
    # في Django ويسقط في القاعدة — أو أسوأ: يُجبر على منح `references` عبر الحدّ.
    check("لا مفتاحَ أجنبيٍّ على `visitor`", c.fetchone()[0] == 0)

    account = str(uuid.uuid4())
    c.execute("update analytics.visitor set account_id = %s, linked_at = now()"
              " where id = %s and account_id is null", [account, visitor_id])
    check("يُربط أولَ مرة", c.rowcount == 1)
    c.execute("update analytics.visitor set account_id = %s, linked_at = now()"
              " where id = %s and account_id is null", [str(uuid.uuid4()), visitor_id])
    # جهازٌ يتشاركه اثنان لا يُحوِّل تاريخَ أحدهما إلى الآخر.
    check("ولا يُربط ثانيةً", c.rowcount == 0)

print("\n=== 7. والجغرافيا لا تُسجَّل بلا مصدرها ===")
denied = None
try:
    with conn.cursor() as c:
        c.execute("insert into analytics.visit (id, visitor_id, admin_area_code)"
                  " values (%s, %s, 'EG007')", [str(uuid.uuid4()), visitor_id])
except psycopg2.Error as exc:
    denied = exc.pgcode
# قراءةٌ تخلط دقةَ المحافظة بدقةِ الأمتار تبني حملةً على دقّةٍ لا وجودَ لها.
check("موضعٌ بلا `geo_source` مرفوض", denied == "23514", f"pgcode={denied}")

print("\n=== 8. والقيمةُ المضبوطةُ مبذورة (MELK-0023) ===")
with conn.cursor() as c:
    c.execute("select value from analytics.setting where key ="
              " 'visit_session_gap_minutes'")
    row = c.fetchone()
check("`visit_session_gap_minutes` موجودة", row is not None, "غير مبذورة")
check("وقيمتُها عددٌ موجب",
      row is not None and row[0].isdigit() and int(row[0]) > 0, str(row))

print("\n=== 9. والملحُ شرطٌ لا تحسين ===")
os.environ.pop("ANALYTICS_IP_SALT", None)
from analytics.api import capture  # noqa: E402  (بعد مسح الملح بقصد)

raised = None
try:
    capture.ip_fingerprint("41.0.0.1")
except Exception as exc:  # noqa: BLE001
    raised = type(exc).__name__
# بصمةٌ بلا ملحٍ تُعكَس بجدولٍ يُبنى في دقائق على مدى IPv4 كلِّه — فتصير عنواناً
# خاماً باسمٍ آخر، وهو ما يُلغي سببَ وجود العمود.
check("بلا ملحٍ لا بصمة", raised == "ImproperlyConfigured", str(raised))

os.environ["ANALYTICS_IP_SALT"] = "x" * 16
first = capture.ip_fingerprint("41.0.0.1")
check("وببصمةٍ ثابتةٍ يُميَّز العائد", first == capture.ip_fingerprint("41.0.0.1"))
check("ولا يُرجَع العنوان", isinstance(first, bytes) and len(first) == 32)
check("وعنوانٌ غائبٌ لا يُلفَّق", capture.ip_fingerprint(None) is None)
check("ونوعُ حدثٍ مجهولٍ يُرفض قبل القاعدة",
      "page_view" in capture.KINDS and "whatever" not in capture.KINDS)

svc.close()
conn.close()
print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
