"""الاسمُ الرباعيُّ أربعةُ أعمدة، ونوعُ الحساب — #32.

**ولماذا مفصولاً لا نصّاً واحداً.** الاعتمادُ يقوم على **مطابقةِ اسم المستند
باسم البطاقة** (MELK-0043 §3)، **بالمُطابِق الحتمي لا بالنموذج** — والحتميُّ
يعمل **على الأجزاء**: الأبُ هو 2-3-4، والأخُ يشارك 2-3-4، والابنُ يحتوي 1-2-3.
ونصٌّ حرٌّ واحدٌ يجعل كلَّ ذلك تقطيعاً بالمسافات — **وتقطيعُ نصٍّ مخزَّنٍ لاحقاً خسارةٌ لا تُستعاد**:
«محمد عبد الرحمن علي حسن» أربعةٌ أم خمسة؟ و«عبد» وحدَها ليست جزءاً.

**والقيدُ في القاعدة لا في المسار.** مسارُ التسجيل يهبط في #65، وهذا الملفُّ
يحرس ما يرثه: صفٌّ ناقصُ الأجزاء مرفوضٌ ولو دخل من مسارٍ لم يُكتب بعد.

يحتاج Postgres نافذاً بعد `db/apply.sh`.
"""
import os
import uuid

import psycopg2
from json import dumps as _json_dumps, loads as _json_loads

ok = fail = 0


def q(cur, sql, args):
    """يرجع العدَّ، أو None إن لم تكن الأعمدةُ موجودةً بعد — فتُقرأ الحمرةُ
    كفشلِ تأكيدٍ لا كانهيارِ ملف."""
    try:
        cur.execute(sql, args)
        return cur.fetchone()[0]
    except psycopg2.Error as e:
        mig.rollback()
        return f"<{str(e).strip().splitlines()[0]}>"


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def conn(user=None, password=None):
    c = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        dbname=os.environ.get("DB_NAME", "akar"),
        user=user or os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=password or os.environ.get(
            "MIGRATION_DB_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "")
        ),
    )
    c.autocommit = True
    return c


mig = conn()
SUF = uuid.uuid4().hex[:8]


def insert(parts, account_type="owner", phone=None):
    """يرجع (نجح، الرسالة)."""
    cols = ["phone", "given_name", "father_name", "grandfather_name", "family_name",
            "account_type"]
    vals = [phone or f"+2016{SUF}{uuid.uuid4().hex[:3]}", *parts, account_type]
    with mig.cursor() as c:
        try:
            c.execute(
                f"insert into identity.app_user ({', '.join(cols)})"
                f" values ({', '.join(['%s'] * len(vals))}) returning id",
                vals,
            )
            return True, str(c.fetchone()[0])
        except psycopg2.Error as e:
            return False, str(e).strip().splitlines()[0]


QUAD = ("محمد", "أحمد", "علي", "متولي")

print("\n=== 1. أربعةُ أعمدة، لا نصٌّ واحد ===")

with mig.cursor() as c:
    c.execute(
        "select column_name, is_nullable from information_schema.columns"
        " where table_schema='identity' and table_name='app_user'"
        " and column_name in ('given_name','father_name','grandfather_name',"
        "'family_name','account_type','display_name')"
    )
    cols = dict(c.fetchall())

for part in ("given_name", "father_name", "grandfather_name", "family_name"):
    check(f"عمودُ `{part}` موجودٌ ولا يقبل الفراغ",
          cols.get(part) == "NO", f"الحال: {cols.get(part)}")
check("وعمودُ `account_type` موجودٌ ولا يقبل الفراغ",
      cols.get("account_type") == "NO", f"الحال: {cols.get('account_type')}")

# **و`display_name` يكفّ عن كونه مصدراً ثانياً للحقيقة.** بقاؤه عموداً يُكتب
# بيدٍ يعني اسمين لشخصٍ واحد يفترقان عند أول تعديل — فإمّا يسقط، وإمّا يصير
# مُشتقّاً لا يُكتب.
with mig.cursor() as c:
    c.execute(
        "select is_generated, generation_expression from information_schema.columns"
        " where table_schema='identity' and table_name='app_user'"
        " and column_name='display_name'"
    )
    row = c.fetchone()
check("و`display_name` إمّا سقط وإمّا صار مُشتقّاً — لا مصدرَ ثانٍ يُكتب بيد",
      row is None or row[0] == "ALWAYS", f"الحال: {row}")

print("\n=== 2. ولا صفَّ بأجزاءٍ ناقصة ===")

ok_, msg = insert(QUAD)
check("الرباعيُّ الكامل يُقبل", ok_, msg)

for i, part in enumerate(("الاسم", "الأب", "الجد", "العائلة")):
    bad = list(QUAD)
    bad[i] = None
    ok_, msg = insert(bad)
    check(f"وناقصُ «{part}» مرفوض", not ok_, f"قُبل: {msg}")

for i, part in enumerate(("الاسم", "الأب", "الجد", "العائلة")):
    bad = list(QUAD)
    bad[i] = "   "
    ok_, msg = insert(bad)
    check(f"و«{part}» فراغاتٌ مرفوض", not ok_, f"قُبل: {msg}")

print("\n=== 3. ونوعُ الحساب قيمةٌ مُعدّة، تُرفض في القاعدة ===")

for good in ("owner", "developer"):
    ok_, msg = insert(QUAD, account_type=good)
    check(f"`{good}` يُقبل", ok_, msg)

for bad in ("agency", "broker", "OWNER", "مالك", ""):
    ok_, msg = insert(QUAD, account_type=bad)
    check(f"و`{bad!r}` مرفوضٌ على مستوى القاعدة", not ok_, f"قُبل: {msg}")

print("\n=== 4. والمطابقةُ الحتميةُ على الأجزاء ممكنةٌ كما هي مخزَّنة (MELK-0043 §3) ===")

# أبٌ وابنٌ وأخ، بالعلاقات التي تعرّفها MELK-0005 على الأجزاء.
BASE = uuid.uuid4().hex[:6]
father = ("أحمد", "علي", "متولي", "حسن")          # 1-2-3-4
son = ("محمد", "أحمد", "علي", "متولي")            # يحتوي أجزاءَ أبيه 1-2-3
brother = ("خالد", "أحمد", "علي", "متولي")        # يشارك الابنَ 2-3-4
stranger = ("محمود", "سعيد", "فهمي", "رزق")
ids = {}
for label, parts in (("father", father), ("son", son), ("brother", brother),
                     ("stranger", stranger)):
    ok_, res = insert(parts, phone=f"+2017{BASE}{len(ids)}")
    ids[label] = res if ok_ else None
check("البذرةُ دخلت", all(ids.values()), str(ids))

try:
    with mig.cursor() as c:
        # الأخُ: يشارك الأجزاء 2-3-4 ويختلف في 1.
        c.execute(
            "select count(*) from identity.app_user a join identity.app_user b"
            " on a.father_name = b.father_name and a.grandfather_name = b.grandfather_name"
            " and a.family_name = b.family_name and a.given_name <> b.given_name"
            " where a.id = %s and b.id = %s",
            (ids["son"], ids["brother"]),
        )
        check("الأخُ يُطابَق بالأجزاء 2-3-4", c.fetchone()[0] == 1)

        # الأب: أجزاؤه 1-2-3 هي أجزاء الابن 2-3-4.
        c.execute(
            "select count(*) from identity.app_user son join identity.app_user dad"
            " on son.father_name = dad.given_name"
            " and son.grandfather_name = dad.father_name"
            " and son.family_name = dad.grandfather_name"
            " where son.id = %s and dad.id = %s",
            (ids["son"], ids["father"]),
        )
        check("والأبُ يُطابَق بانزياحِ جزءٍ واحد", c.fetchone()[0] == 1)

        c.execute(
            "select count(*) from identity.app_user a join identity.app_user b"
            " on a.father_name = b.father_name and a.grandfather_name = b.grandfather_name"
            " and a.family_name = b.family_name and a.id <> b.id"
            " where a.id = %s and b.id = %s",
            (ids["son"], ids["stranger"]),
        )
        check("ولا يُطابَق الغريب", c.fetchone()[0] == 0)
except psycopg2.Error as e:
    # الأعمدةُ غيرُ موجودةٍ بعد: تُقرأ الحمرةُ كفشلِ تأكيدٍ لا كانهيارِ ملف،
    # فيبقى بقيةُ الطقم يعمل ويظهر الفرقُ بين قبلُ وبعد كاملاً.
    mig.rollback()
    for lbl in ("الأخُ يُطابَق بالأجزاء 2-3-4",
                "والأبُ يُطابَق بانزياحِ جزءٍ واحد",
                "ولا يُطابَق الغريب"):
        check(lbl, False, str(e).strip().splitlines()[0])

print("\n=== 5. ولا ترتيبَ ولا درجةَ ثقةٍ على اكتمال الاسم (MELK-0016 §4) ===")

with mig.cursor() as c:
    c.execute(
        "select count(*) from information_schema.columns"
        " where table_schema='identity' and table_name='app_user'"
        " and (column_name ~* 'score|completeness|rank|tier|trust'"
        "      or column_name ~* 'name_complete')"
    )
    check("لا عمودَ درجةٍ ولا اكتمالٍ على الاسم", c.fetchone()[0] == 0)

print("\n=== 6. وحدُّ القراءة يرجعها مفصولةً، ونوعَ الحساب ===")

# **والسيمُ هنا العرضُ لا الـHTTP الكامل، وهذا حدٌّ مُعلَن.** سياسةُ `user_self`
# تقول `id = app_current_user() or app_is_admin()`، فالقراءةُ بلا هويةٍ تُرجع
# صفرَ صفوفٍ بحقّ. وتسليمُ الهوية من البوّابة إلى الخدمة لم يُبنَ بعد — هو في
# #65 — ولا يُخترع هنا عقدٌ داخليٌّ له. فيُستدعى العرضُ داخل `db_identity`،
# وهو بعينه ما تفعله الطبقةُ الوسيطة حين تصل الهوية.
import sys as _sys  # noqa: E402

_sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "identity"))
_sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")

import django  # noqa: E402

django.setup()
from django.test import RequestFactory  # noqa: E402
from django.urls import resolve  # noqa: E402

from _shared.db_identity import db_identity  # noqa: E402
from identity.api.views import AccountDetailView  # noqa: E402

ok_, uid = insert(("سلمى", "محمود", "فؤاد", "الشربيني"), account_type="developer")
check("حسابٌ للقراءة أُنشئ", ok_, uid)

# المسارُ مسجَّلٌ تحت `internal/` كما ينادي عميلُ البوّابة فعلاً
# (`clients/identity.py`: `GET /internal/accounts/<id>/status`).
m = resolve(f"/internal/accounts/{uid}")
check("المسارُ مسجَّلٌ تحت `internal/`", m.url_name == "internal-account", str(m))

with db_identity(user_id=uid, service="identity"):
    resp = AccountDetailView.as_view()(RequestFactory().get("/"), user_id=uid)
    resp.render()
    body = _json_loads(resp.content)

check("200", resp.status_code == 200, f"status={resp.status_code}")
check("الأجزاءُ الأربعةُ مفصولةٌ في الرد",
      body.get("name") == {"given": "سلمى", "father": "محمود",
                           "grandfather": "فؤاد", "family": "الشربيني"},
      str(body.get("name")))
check("ونوعُ الحساب", body.get("account_type") == "developer", str(body.get("account_type")))
check("والمعروضُ مُشتقٌّ من الأجزاء",
      body.get("display_name") == "سلمى محمود فؤاد الشربيني", str(body.get("display_name")))

# **ولا درجةَ اكتمالٍ في الرد** (MELK-0016 §4): القاعدةُ تمنع العمود، وهذه
# تمنع أن تُحسب في الطبقة وتُرسَل.
check("ولا درجةَ اكتمالٍ ولا ثقةٍ في الرد",
      not any(w in _json_dumps(body) for w in
              ("score", "completeness", "tier", "trust", "اكتمال", "ثقة")),
      _json_dumps(body)[:140])

# **وبهويةِ غيرِه لا يُقرأ** — السياسةُ هي الحارس، لا شرطٌ في العرض.
ok2, other = insert(("غريب", "سعيد", "فهمي", "رزق"))
with db_identity(user_id=other, service="identity"):
    resp2 = AccountDetailView.as_view()(RequestFactory().get("/"), user_id=uid)
check("وحسابُ غيرِه ⇒ 404 بالسياسة لا بشرطٍ في العرض", resp2.status_code == 404,
      f"status={resp2.status_code}")

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
