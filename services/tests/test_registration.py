"""التسجيل: حسابٌ لكل رقم، ورمزٌ لمرة واحدة، وحدُّ معدّل — #65.

**وما يُختبر هنا هو الصمتُ لا النجاح.** المسارُ السعيد سطرٌ واحد؛ وما يكسر
المنتجَ أربعةُ أشياء تمرّ صامتةً إن لم تُمسك:

1. **مزوّدٌ يفشل فيبقى تحدٍّ حيٌّ بلا رسالةٍ تصل** — ويُستهلك حدُّ معدّل المستخدم
   على رسالةٍ لم تُرسَل.
2. **ورمزٌ يُقبل مرتين** — مساران متزامنان يقرآن `consumed_at is null`.
3. **وحدٌّ على الرقم وحدَه** — يُلتفُّ عليه بأرقامٍ كثيرةٍ من جهازٍ واحد، وهي
   الصورةُ التي تُنفق الرصيد.
4. **واتصالٌ بلا ضبطِ هوية** — يحمل هويةَ الطلب السابق عليه.

يحتاج Postgres نافذاً بعد `db/apply.sh`.
"""
import json
import os
import sys
import uuid

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
os.environ.setdefault("SESSION_TOKEN_KEY", "test-signing-key")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "identity"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
django.setup()

import psycopg2  # noqa: E402
from psycopg2 import errorcodes  # noqa: E402
from django.conf import settings as dj_settings  # noqa: E402
from django.test import Client  # noqa: E402

dj_settings.ALLOWED_HOSTS = list(dj_settings.ALLOWED_HOSTS) + ["testserver"]

from _shared.otp_provider import OtpUnavailable, Sent  # noqa: E402
from identity.api import registration  # noqa: E402

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def mig():
    c = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        dbname=os.environ.get("DB_NAME", "akar"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get("MIGRATION_DB_PASSWORD",
                                os.environ.get("POSTGRES_PASSWORD", "")),
    )
    c.autocommit = True
    return c


conn = mig()
client = Client()


class FakeProvider:
    """السيمُ الواحد، مُستبدَلاً. ويحتفظ بآخر رمزٍ أُرسل."""

    def __init__(self):
        self.sent = []
        self.raises = None

    def send(self, phone, code):
        if self.raises:
            raise self.raises
        self.sent.append((phone, code))
        return Sent(provider_ref=f"ref-{len(self.sent)}")


provider = FakeProvider()
registration.RegistrationStartView.provider = provider

SUF = uuid.uuid4().hex[:6]
BASE = int(SUF, 16) % 9000 + 1000


def phone(n):
    return f"+2010{BASE}{n:04d}"


def post(path, body):
    return client.post(path, data=json.dumps(body), content_type="application/json")


def start(ph, device="dev-" + SUF):
    return post("/internal/registration/start", {"phone": ph, "device_hash": device})


QUAD = {"given_name": "محمد", "father_name": "أحمد",
        "grandfather_name": "علي", "family_name": "متولي"}

print("\n=== 1. المسارُ السعيد ===")

p1 = phone(1)
r = start(p1)
check("البدءُ يُرجع تحدّياً", r.status_code == 201, f"{r.status_code} {r.content[:120]}")
check("وأُرسل رمزٌ فعلاً", provider.sent and provider.sent[-1][0] == p1)
ch, code = r.json()["challenge_id"], provider.sent[-1][1]
check("والرمزُ ستُّ خاناتٍ رقمية", len(code) == 6 and code.isdigit(), code)

r = post("/internal/registration/verify", {"challenge_id": ch, "code": code,
                                           **QUAD, "account_type": "owner"})
check("والتحقُّقُ يُنشئ الحساب", r.status_code == 201, f"{r.status_code} {r.content[:160]}")
body = r.json() if r.status_code == 201 else {}
acc = body.get("account_id")
check("ويُصدر رمزَ وصول", bool(body.get("access_token")))

with conn.cursor() as c:
    c.execute("select given_name, father_name, grandfather_name, family_name,"
              "       account_type, display_name from identity.app_user where id=%s", (acc,))
    row = c.fetchone()
check("والأجزاءُ الأربعةُ مخزَّنةٌ مفصولة",
      row and list(row[:4]) == ["محمد", "أحمد", "علي", "متولي"], str(row))
check("ونوعُ الحساب", row and row[4] == "owner")
check("والمعروضُ مُشتقٌّ لا مكتوب", row and row[5] == "محمد أحمد علي متولي", str(row[5] if row else None))

print("\n=== 2. ولا يُقبل الرمزُ مرتين ===")

r2 = post("/internal/registration/verify", {"challenge_id": ch, "code": code,
                                            **QUAD, "account_type": "owner"})
check("إعادةُ نفسِ الرمز ⇒ 400", r2.status_code == 400, f"{r2.status_code}")
with conn.cursor() as c:
    c.execute("select count(*) from identity.app_user where phone=%s", (p1,))
    check("ولا حسابَ ثانٍ لنفس الرقم", c.fetchone()[0] == 1)

print("\n=== 3. وحسابٌ واحدٌ لكل رقم — القيدُ في القاعدة ===")

# **والإدراجُ يُسمح به أولاً، وإلا فالحالةُ لا تفحص شيئاً.** بلا `app.service`
# يَرُدّ RLS كلَّ إدراجٍ في `app_user`، فحالةٌ تقول «المكرَّرُ مرفوض» تمرّ ولو
# لم يكن على الرقم قيدُ تفرُّدٍ إطلاقاً — **وقد مرّت**: طفرةٌ أسقطت كلمةَ
# `unique` من `app_user_phone_uidx` بقيت خضراء حتى كُتب هذا.
#
# فيُفتح المسار، ثم يُدرَج رقمٌ جديدٌ ليُثبت أن الإدراجَ يعمل، ثم يُعاد الأول
# ويُشترط **نوعُ الخطأ**: انتهاكُ تفرُّدٍ بعينه، لا أيُّ خطأٍ كان.
with conn.cursor() as c:
    c.execute("select set_config('app.service','auth',false)")
    c.execute("insert into identity.app_user (phone, given_name, father_name,"
              " grandfather_name, family_name) values (%s,'أ','ب','ج','د')",
              (phone(4),))
    conn.commit()
check("والإدراجُ المباشرُ يعمل برقمٍ جديد — فالحالةُ تالياً تفحص التفرُّدَ لا المنع", True)

dup_err = None
with conn.cursor() as c:
    try:
        c.execute("insert into identity.app_user (phone, given_name, father_name,"
                  " grandfather_name, family_name) values (%s,'أ','ب','ج','د')", (p1,))
        conn.commit()
    except psycopg2.Error as e:
        conn.rollback()
        dup_err = e
check("إدراجٌ مباشرٌ بنفس الرقم مرفوضٌ على مستوى القاعدة", dup_err is not None)
check("  وبانتهاكِ تفرُّدٍ لا بخطأٍ آخر",
      dup_err is not None
      and getattr(dup_err, "pgcode", "") == errorcodes.UNIQUE_VIOLATION,
      f"pgcode={getattr(dup_err, 'pgcode', None)}")
with conn.cursor() as c:
    c.execute("select set_config('app.service','identity',false)")
    conn.commit()

print("\n=== 4. ورمزٌ خاطئٌ أو منتهٍ لا يُميَّز أحدُهما عن الآخر ===")

p2 = phone(2)
r = start(p2, device="dev2-" + SUF)
ch2 = r.json()["challenge_id"]
bad = post("/internal/registration/verify", {"challenge_id": ch2, "code": "000000",
                                             **QUAD, "account_type": "owner"})
check("رمزٌ خاطئ ⇒ 400", bad.status_code == 400)
check("ولا يقول أيُّهما — خاطئٌ أم منتهٍ أم مُستهلَك",
      "غيرُ صالح أو منتهٍ" in bad.json().get("detail", ""), str(bad.json()))
with conn.cursor() as c:
    c.execute("select attempts from identity.phone_challenge where id=%s", (ch2,))
    check("والمحاولةُ تُعدّ", c.fetchone()[0] >= 1)

with conn.cursor() as c:
    c.execute("update identity.phone_challenge set expires_at = now() - interval '1 min'"
              " where id=%s", (ch2,))
exp = post("/internal/registration/verify", {"challenge_id": ch2, "code": "000000",
                                             **QUAD, "account_type": "owner"})
check("ومنتهٍ ⇒ 400 بنفس الرسالة", exp.status_code == 400
      and exp.json().get("detail") == bad.json().get("detail"))

# **وبالرمز الصحيح، وإلا لم تُفحص الانتهاءُ أصلاً.** الحالتان أعلاه تمرّان
# برمزٍ خاطئ، فشرطُ `expires_at` لا يُسأل: الرمزُ مرفوضٌ قبله. فطفرةٌ توسّع
# النافذةَ مئةَ سنةٍ تبقى خضراء — وقد بقيت، حتى كُتبت هذه الحالة.
p2b = phone(3)
r = start(p2b, device="dev2b-" + SUF)
ch2b = r.json()["challenge_id"]
good_code = provider.sent[-1][1]
with conn.cursor() as c:
    c.execute("update identity.phone_challenge set expires_at = now() - interval '1 min'"
              " where id=%s", (ch2b,))
expg = post("/internal/registration/verify", {"challenge_id": ch2b, "code": good_code,
                                              **QUAD, "account_type": "owner"})
check("ورمزٌ صحيحٌ بعد انتهاءِ مدّته ⇒ 400 لا حساب", expg.status_code == 400,
      str(expg.status_code) + " " + str(expg.json()))
with conn.cursor() as c:
    c.execute("select count(*) from identity.app_user where phone=%s", (p2b,))
    check("  ولا حسابَ كُتب", c.fetchone()[0] == 0)

print("\n=== 5. والحسابُ لا يُنشأ بغير الأجزاء الأربعة ونوع الحساب ===")

for drop, label in (("given_name", "الاسم"), ("father_name", "اسم الأب"),
                    ("grandfather_name", "اسم الجد"), ("family_name", "اسم العائلة")):
    p = phone(10 + len(label))
    rr = start(p, device=f"dev-{drop}-{SUF}")
    cc = provider.sent[-1][1]
    payload = {"challenge_id": rr.json()["challenge_id"], "code": cc,
               **{k: v for k, v in QUAD.items() if k != drop}, "account_type": "owner"}
    res = post("/internal/registration/verify", payload)
    check(f"بلا «{label}» ⇒ 400 يسمّي الناقص",
          res.status_code == 400 and label in res.json().get("detail", ""),
          f"{res.status_code} {res.json()}")

p = phone(30)
rr = start(p, device=f"dev-type-{SUF}")
res = post("/internal/registration/verify",
           {"challenge_id": rr.json()["challenge_id"], "code": provider.sent[-1][1],
            **QUAD, "account_type": "agency"})
check("ونوعٌ خارجَ «مالك/مطوّر» ⇒ 400", res.status_code == 400, str(res.json()))
check("ولا باحثٌ نوعاً ثالثاً (MELK-0012)",
      "developer" in res.json().get("allowed", []) and len(res.json().get("allowed", [])) == 2,
      str(res.json().get("allowed")))

print("\n=== 6. وحدُّ المعدّل لكل رقمٍ ولكل جهاز — لا أحدِهما ===")

p3 = phone(40)
dev3 = f"dev3-{SUF}"
with conn.cursor() as c:
    c.execute("select value from identity.setting where key='otp_sends_per_phone_per_hour'")
    cap = int(c.fetchone()[0])
codes = [start(p3, device=dev3).status_code for _ in range(cap + 2)]
check("الرقمُ الواحد يُحدّ بعد العتبة", 429 in codes, str(codes))
# **وعند العتبة بالضبط، لا بعدها بواحد.** `>=` و`>` كلاهما يُنتج ٤٢٩ في
# النهاية، فشرطُ «٤٢٩ موجودٌ في القائمة» لا يفرّق بينهما — وطفرةُ الإزاحة
# بواحدٍ نجت حتى كُتب هذا: الحدُّ ٣ يعني ثلاثَ رسائلَ تمرّ والرابعةُ تُردّ.
check(f"  والعتبةُ {cap}: أولُ {cap} تمرّ", codes[:cap] == [201] * cap, str(codes))
check(f"  والرسالةُ رقم {cap + 1} تُردّ", codes[cap] == 429, str(codes))
limited = post("/internal/registration/start", {"phone": p3, "device_hash": dev3})
check("والرسالةُ تقول الحدَّ والنطاق",
      limited.json().get("scope") in ("phone", "device")
      and "الحد" in limited.json().get("detail", "").replace("ّ", ""),
      str(limited.json()))

# **ولو كان الحدُّ على الرقم وحدَه لمرّ هذا**: أرقامٌ كثيرةٌ من جهازٍ واحد.
dev4 = f"dev4-{SUF}"
many = [start(phone(50 + i), device=dev4).status_code for i in range(8)]
check("وأرقامٌ كثيرةٌ من جهازٍ واحدٍ تُحدّ كذلك — وإلا التُفَّ على الحدّ",
      429 in many, str(many))

with conn.cursor() as c:
    c.execute("select key, value from identity.setting where key like 'otp_%' order by key")
    s = dict(c.fetchall())
check("والعتباتُ قيمٌ مضبوطةٌ لا ثوابتُ في الكود",
      {"otp_sends_per_phone_per_hour", "otp_sends_per_device_per_hour",
       "otp_verify_attempts", "otp_ttl_seconds"} <= set(s), str(s))

print("\n=== 7. وتعطُّلُ المزوّد: لا تسجيلَ جديدٍ إطلاقاً ===")

before_rows = None
with conn.cursor() as c:
    c.execute("select count(*) from identity.phone_challenge")
    before_rows = c.fetchone()[0]

for reason in ("timeout", "provider_error", "malformed_response"):
    provider.raises = OtpUnavailable(reason, "اختبار")
    res = start(phone(90), device=f"devX-{reason}-{SUF}")
    check(f"«{reason}» ⇒ 503 لا 500", res.status_code == 503, f"{res.status_code}")
    check(f"  ورسالةٌ واضحةٌ لا خطأٌ عامّ ({reason})",
          "مزوّد" in res.json().get("detail", "") and res.json().get("reason") == reason,
          str(res.json()))
provider.raises = None

with conn.cursor() as c:
    c.execute("select count(*) from identity.phone_challenge")
    check("**ولا تحدٍّ حيٌّ بقي بلا رسالةٍ تصل** — يُرسَل أولاً ثم يُكتب",
          c.fetchone()[0] == before_rows, "بقي تحدٍّ بلا إرسال")

print("\n=== 8. والهويةُ تُضبط إلى فراغٍ صريح، ولا رقمَ قوميٍّ في المخطط ===")

with conn.cursor() as c:
    c.execute("select count(*) from information_schema.columns"
              " where table_schema='identity'"
              "   and column_name ~* 'national_id|nid|ssn|passport|document_image|id_photo|selfie'")
    check("لا عمودَ رقمٍ قوميٍّ ولا صورةِ مستندٍ في identity (MELK-0002)",
          c.fetchone()[0] == 0)

    c.execute("select count(*) from information_schema.columns"
              " where table_schema='identity' and table_name='phone_challenge'"
              "   and column_name = 'code'")
    check("ولا عمودَ رمزٍ نصّيّ — البصمةُ فقط", c.fetchone()[0] == 0)

# **والعمودُ المسمَّى بصمةً يحمل بصمةً فعلاً.** الاسمُ وحدَه لا يُعمّي شيئاً:
# `code_hash` يسع الرمزَ كما هو، ولا فحصٌ يمنع ذلك إلا هذا. فمن قرأ الجدولَ
# — نسخةً احتياطيةً أو سجلَّ استعلامٍ بطيء — لا يجد ستَّ خاناتٍ تُستعمل.
r = post("/internal/registration/start",
         {"phone": "+201000000931", "device_hash": "dev-hash"})
sent_code = provider.sent[-1][1]
with conn.cursor() as c:
    c.execute("select code_hash from identity.phone_challenge"
              " where phone = %s and consumed_at is null", ["+201000000931"])
    row = c.fetchone()
    check("وتحدٍّ حيٌّ كُتب", row is not None)
stored = row[0] if row else ""
check("والمخزَّنُ ليس الرمزَ نفسَه", stored != sent_code)
check("  ولا يحوي الرمزَ في داخله", sent_code not in str(stored))
check("  وطولُه طولُ بصمةٍ لا طولُ رمز", len(str(stored)) >= 32)

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
