"""اختبارات الطبقة الوسيطة على قاعدة حقيقية بالسياسات الفعلية."""
import os, django
os.environ["DJANGO_SETTINGS_MODULE"] = "settings_test"
django.setup()

from django.db import connection
from django.test import Client
from _shared.db_identity import (
    db_identity, current_db_identity, require_identity, IdentityNotSet,
)

U1 = "11111111-1111-1111-1111-111111111111"
U2 = "22222222-2222-2222-2222-222222222222"
ok = fail = 0

def check(name, cond, extra=""):
    global ok, fail
    if cond: ok += 1; print(f"  PASS  {name}")
    else:    fail += 1; print(f"  FAIL  {name} {extra}")

def q(sql, params=None):
    with connection.cursor() as cur:
        cur.execute(sql, params or [])
        if cur.description is None:
            return []
        return cur.fetchall()

# بيانات الاختبار: تُدخل بدور المالك لأن RLS يمنع الدور التطبيقي من إنشاء غير صفه
import os, psycopg2
seed = psycopg2.connect(
    host=os.environ.get("DB_HOST", "localhost"),
    port=os.environ.get("DB_PORT", "5433"),
    user="postgres",
    password=os.environ.get("POSTGRES_PASSWORD", ""),
    dbname=os.environ.get("DB_NAME", "akar"),
)
seed.autocommit = True
with seed.cursor() as c:
    c.execute("""insert into identity.app_user
        (id, phone, given_name, father_name, grandfather_name, family_name) values
        (%s,'+201000000001','أحمد','علي','متولي','حسن'),
        (%s,'+201000000002','سارة','علي','متولي','حسن')
        on conflict (id) do nothing""", (U1, U2))
seed.close()

print("\n=== 1. db_identity يضبط ويُمحى بعد الخروج ===")
with db_identity(user_id=U1, service="auth"):
    check("مضبوط داخل الكتلة", current_db_identity() == (U1, "auth"), current_db_identity())
check("ممحو بعد الكتلة", current_db_identity() == (None, None), current_db_identity())

print("\n=== 2. RLS: يرى صفه فقط ===")
with db_identity(user_id=U1):
    rows = q("select display_name from identity.app_user")
    check("صف واحد فقط", len(rows) == 1, rows)

print("\n=== 3. بلا هوية: لا صفوف ===")
with db_identity():
    rows = q("select display_name from identity.app_user")
    check("صفر صفوف", len(rows) == 0, rows)

print("\n=== 4. هوية مختلفة ترى صفها هي ===")
with db_identity(user_id=U2):
    rows = q("select display_name from identity.app_user")
    check("صف واحد ومختلف", len(rows) == 1, rows)

print("\n=== 5. require_identity يفشل بصوت بلا هوية ===")
try:
    with db_identity():
        require_identity()
    check("رفع IdentityNotSet", False, "لم يُرفع")
except IdentityNotSet:
    check("رفع IdentityNotSet", True)

print("\n=== 6. require_identity ينجح مع هوية ===")
with db_identity(user_id=U1):
    try:
        check("أرجع الهوية", require_identity() == U1)
    except IdentityNotSet as e:
        check("أرجع الهوية", False, str(e))

print("\n=== 7. الطبقة الوسيطة على طلب HTTP حقيقي ===")
c = Client()
r = c.get("/whoami")
body = r.json()
check("الطلب المجهول: هوية فارغة", body["user_id"] is None, body)
check("اسم الخدمة مضبوط", body["service"] == "auth", body)

print("\n=== 8. سجل الأحداث مُضاف فقط (صلاحية) ===")
with db_identity(user_id=U1):
    try:
        q("insert into event (type) values ('test.event')")
        check("الإضافة مسموحة", True)
    except Exception as e:
        check("الإضافة مسموحة", False, str(e)[:80])
try:
    with db_identity(user_id=U1):
        q("update event set type='x'")
    check("التعديل مرفوض", False, "نجح والمفروض يُرفض")
except Exception as e:
    check("التعديل مرفوض", "permission denied" in str(e), str(e)[:80])

print(f"\n{'='*48}\nنجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
