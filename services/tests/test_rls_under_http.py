# -*- coding: utf-8 -*-
"""#68 · #73 — طقمُ RLS **تحت حدِّ HTTP**، بدورٍ غيرِ مالك.

السيمةُ التي تذكرها التذكرتان معاً ولا يُغطّيها شيء: العزلُ مفحوصٌ في المستودع
بـSQL يُشغَّل باليد، **ولا شيءَ يفحصه كما يصل الطلبُ فعلاً**.

**وأخطرُ ما فيه ليس السياسات**: `settings_base` يضبط `USER` من
`os.environ.get("SERVICE_DB_USER", f"akar_{service}")` — فبيئةٌ تضبط
`SERVICE_DB_USER=postgres` تجعل الخدمةَ تتصل **بمالك الجداول**، ومالكٌ له
`bypassrls` يتجاوز كلَّ سياسةٍ في المستودع. **ولا خطأَ يرتفع**: الطلباتُ تنجح،
والشاشاتُ تعمل، والعزلُ وحدَه يسقط بصمت. فالحارسُ الأولُ هنا هو الاتصالُ نفسُه.
"""
import os
import sys
import uuid

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "verification.config.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")

django.setup()

import psycopg2  # noqa: E402
from django.conf import settings  # noqa: E402
from django.db import connections  # noqa: E402
from django.test import Client  # noqa: E402

settings.ALLOWED_HOSTS = list(settings.ALLOWED_HOSTS) + ["testserver"]

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


owner = psycopg2.connect(
    host=os.environ.get("DB_HOST", "127.0.0.1"),
    port=os.environ.get("DB_PORT", "5432"),
    dbname=os.environ.get("DB_NAME", "akar"),
    user="postgres",
    password=os.environ["POSTGRES_PASSWORD"],
)
owner.autocommit = True


def as_owner(sql, *args):
    with owner.cursor() as c:
        c.execute(sql, args or None)
        return c.fetchall()


def as_service(sql, *args):
    with connections["default"].cursor() as c:
        c.execute(sql, args or None)
        return c.fetchall()


print("=== 1. اتصالُ الخدمة دورٌ غيرُ مالكٍ ولا يتجاوز السياسات ===")

who, is_super, bypass = as_service(
    "select current_user,"
    " (select rolsuper from pg_roles where rolname = current_user),"
    " (select rolbypassrls from pg_roles where rolname = current_user)")[0]

check("ليس مالكَ الجداول", who != "postgres", f"={who}")
check("ولا دورَ تفويقٍ", is_super is False, f"={is_super}")
# **وهذا هو السطرُ الذي يحمي الباقيَ كلَّه**: دورٌ بـ`bypassrls` يقرأ كلَّ صفٍّ
# في المستودع مهما كُتب من سياسات، ولا يرتفع خطأٌ واحد.
check("ولا bypassrls", bypass is False, f"={bypass}")

owns = as_owner(
    "select count(*) from pg_tables where schemaname = 'verification'"
    " and tableowner = %s", who)[0][0]
check("ولا يملك جدولاً في مخططه", owns == 0, f"={owns}")

# **وملكيةُ الدور لا تُقاس بالاسم وحدَه**: عضويةٌ في دور المالك تُعطي صلاحياته.
member = as_owner("select pg_has_role(%s, 'postgres', 'member')", who)[0][0]
check("وليس عضواً في دور المالك", member is False, f"={member}")

print("\n=== 2. والسياساتُ نافذةٌ على ذلك الاتصال فعلاً ===")

# **ولا يكفي أن الدورَ غيرُ مالك**: جدولٌ بلا `force row level security` يتجاوز
# سياساتِه لمالكه، وجدولٌ بلا `enable` لا سياسةَ عليه أصلاً. فيُقاس الأثرُ لا
# الإعداد: صفٌّ موجودٌ بعينِ المالك وغائبٌ بعينِ الخدمة.
suffix = uuid.uuid4().hex[:8]
with owner.cursor() as c:
    c.execute("select set_config('app.service','auth',false)")
    # **والاسمُ أربعةُ أعمدة منذ #190**: `display_name` صار مولَّداً، فإدراجُه
    # يسقط بـ`GeneratedAlways` — وهو ما أوقع هذا الملفَّ عند دمج `main`.
    c.execute("insert into identity.app_user (phone, given_name, father_name,"
              " grandfather_name, family_name)"
              " values (%s,'غريب','ب','ج','د') returning id",
              (f"+2012{suffix[:7]}",))
    stranger = c.fetchone()[0]
    c.execute(
        "insert into verification.ownership_evidence"
        " (lister_id, property_id, primary_doc_kind, status)"
        " values (%s,%s,'registered_deed','pending') returning id",
        (stranger, str(uuid.uuid4())))
    hidden_row = c.fetchone()[0]

seen_by_owner = as_owner(
    "select count(*) from verification.ownership_evidence where id=%s",
    hidden_row)[0][0]
check("المالكُ يرى الصفَّ", seen_by_owner == 1)

with connections["default"].cursor() as c:
    c.execute("select set_config('app.user_id', '', false)")
    c.execute("select set_config('app.service','verification',false)")
seen_by_service = as_service(
    "select count(*) from verification.ownership_evidence where id=%s",
    hidden_row)[0][0]
check("والخدمةُ بلا هويّةٍ لا تراه — تفشل مغلقةً",
      seen_by_service == 0, f"={seen_by_service}")

print("\n=== 3. وعبر حدِّ HTTP: غيرُ المراجِع لا يرى الطابور ===")

client = Client()
res_anon = client.get("/review/queue")
check("طلبٌ بلا هويّةٍ لا يُرجع الطابور",
      res_anon.status_code in (401, 403), f"={res_anon.status_code}")

res_stranger = client.get("/review/queue", HTTP_X_USER_ID=str(stranger))
check("وهويّةٌ ليست مراجِعاً كذلك",
      res_stranger.status_code in (401, 403), f"={res_stranger.status_code}")
# **ولا يكفي رمزُ الحالة**: ٢٠٠ بجسمٍ فارغٍ و٤٠٣ كلاهما «لا يرى»، لكن ٢٠٠ بصفٍّ
# واحدٍ تسرّب هو الكارثة. فيُفحص الجسمُ لا الرمزُ وحدَه.
body = res_stranger.content.decode("utf-8", "replace")
check("  ولا معرّفَ دليلٍ في الجسم", str(hidden_row) not in body, body[:120])

# ═══════════════════════════════════════════════════════════════════
# ما كشفه تشغيلُ هذا الطقم بـ`SERVICE_DB_USER=postgres`
#
# ستُّ حالاتٍ احمرَّت، وآخرُها الحاسمة: **الخدمةُ رأت صفّاً لا يحقُّ لها**.
#
# **والقسمُ ٣ بقي أخضرَ** — لأن حارسَه `IsReviewerOrInternal` في طبقة التطبيق،
# وهو يَرُدُّ قبل أن يُسأل الجدول. فسقطت حمايةُ **البيانات** وبقيت حمايةُ
# **الطلب**، والطابورُ ظلَّ محجوباً بينما كلُّ صفٍّ في المستودع صار مقروءاً لمن
# يصل بأيِّ طريقٍ آخر: نصٍّ تشغيليّ · ORM · نقطةٍ جديدةٍ ينساها كاتبُها.
#
# **ولهذا يُفحص الاثنان لا أحدُهما**: طبقةُ التطبيق تَرُدُّ الطلبَ المعروف،
# وRLS يَرُدُّ القراءةَ مهما جاءت. وطقمٌ يفحص الأولَ وحدَه يُعطي خضرةً كاملةً
# على بيئةٍ انكشفت.

# ═══ والصفّان يُحذفان ═══
#
# هذا الملفُّ يُدرج بـ`autocommit` لأن القسمَ ٣ يصل عبر HTTP **باتصالِ Django لا
# باتصالي** — فصفٌّ غيرُ مُودَعٍ لا يراه، ومعاملةٌ تُلغى لا تخدمه.
#
# **وصفٌّ يبقى يُسقط ملفاتٍ بعده**: `test_listing_read` و`test_building_entity`
# احمرّا على حسابٍ تركتُه، لا على عطبٍ فيهما. وكان هذا مستوراً ما دام الملفُّ
# يموت عند الإدراج نفسِه — فلمّا صحّ الإدراجُ ظهر التلوّث.
with owner.cursor() as c:
    c.execute("delete from verification.ownership_evidence where id = %s",
              (hidden_row,))
    c.execute("delete from identity.app_user where id = %s", (stranger,))

print(f"\n{'='*48}\nنجح {ok} · فشل {fail}")
sys.exit(1 if fail else 0)
