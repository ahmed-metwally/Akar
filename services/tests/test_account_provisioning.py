"""الحسابُ يُنشأ عند أول دخولٍ بمعرّف Keycloak — `.scratch/23-identity-keycloak/` تذكرة 04.

على القاعدة الحقيقية: السياسةُ التي تفتح الإنشاءَ (`identity/0004` §3) وقيدُ الأجزاء
الأربعة (`identity/0003`) وسقوطُ تفرُّد الهاتف (`identity/0005`) — كلُّها في القاعدة،
فاختبارُها بلا قاعدةٍ يختبر ظنّاً.
"""
import json
import os
import uuid

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "testserver")

import django  # noqa: E402

django.setup()

from django.db import connections  # noqa: E402
from django.test import Client  # noqa: E402

from _shared.db_identity import db_identity  # noqa: E402

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


client = Client()
sub = str(uuid.uuid4())
body = {
    "account_id": sub, "email": "first.login@example.com", "phone": "01098765432",
    "given_name": "منى", "father_name": "عادل", "grandfather_name": "سعيد",
    "family_name": "النجار", "account_type": "developer",
}


def post(payload):
    return client.post("/internal/accounts", data=json.dumps(payload),
                       content_type="application/json")


def row(account_id):
    with db_identity(user_id=account_id, service="identity"):
        with connections["default"].cursor() as cur:
            cur.execute(
                "select id::text, email, phone, display_name, account_type::text"
                " from identity.app_user where id = %s", [account_id])
            return cur.fetchone()


print("\n=== 1. أولُ دخول: الصفُّ بمعرّف Keycloak نفسِه ===")
first = post(body)
check("الإنشاءُ 201", first.status_code == 201, f"{first.status_code} {first.content[:160]}")
check("ويقول إنه أُنشئ", first.json().get("created") is True, repr(first.content[:120]))
got = row(sub)
check("والمعرّفُ هو sub حرفاً (app_user.id = sub)", got and got[0] == sub, repr(got))
check("والبريدُ والهاتفُ ونوعُ الحساب كما في الرمز",
      got and got[1] == body["email"] and got[2] == body["phone"] and got[4] == "developer",
      repr(got))
check("والاسمُ المعروضُ مشتقٌّ من الأجزاء الأربعة",
      got and got[3] == "منى عادل سعيد النجار", repr(got))

print("\n=== 2. دخولان متتاليان لا يُنشئان صفّين ===")
again = post({**body, "account_type": "owner", "given_name": "غيرُه"})
check("الثاني 200 لا 201", again.status_code == 200, f"got {again.status_code}")
check("ويقول إنه لم يُنشأ", again.json().get("created") is False, repr(again.content[:120]))
got = row(sub)
check("**ولا يُحدَّث القائم**: النوعُ في القاعدة هو الحَكَم لا ما في الرمز (MELK-0012)",
      got and got[4] == "developer" and got[3].startswith("منى"), repr(got))
with db_identity(user_id=sub, service="identity"):
    with connections["default"].cursor() as cur:
        cur.execute("select count(*) from identity.app_user where id = %s", [sub])
        count = cur.fetchone()[0]
check("وصفٌّ واحدٌ لا اثنان", count == 1, f"count={count}")

print("\n=== 3. الهاتفُ غيرُ فريد (MELK-0042 · identity/0005) ===")
other = str(uuid.uuid4())
same_phone = post({**body, "account_id": other, "email": "second@example.com"})
check("حسابٌ ثانٍ بنفس الرقم يُنشأ", same_phone.status_code == 201,
      f"{same_phone.status_code} {same_phone.content[:200]}")

print("\n=== 4. ولا يُخترع ما نقص ===")
for label, payload in (
    ("بلا اسم الجد", {**body, "account_id": str(uuid.uuid4()), "grandfather_name": ""}),
    ("بنوعِ حسابٍ ثالث", {**body, "account_id": str(uuid.uuid4()), "account_type": "seeker"}),
    ("بلا رقم موبايل", {**body, "account_id": str(uuid.uuid4()), "phone": ""}),
    ("بمعرّفٍ ليس UUID", {**body, "account_id": "not-a-uuid"}),
):
    r = post(payload)
    check(f"{label} ⇒ 400", r.status_code == 400, f"got {r.status_code} {r.content[:120]}")

print("\n=== 5. والإنشاءُ لمسار `auth` وحدَه، لا لدور الخدمة مطلقاً ===")
refused = None
try:
    with db_identity(user_id=None, service="identity"):
        with connections["default"].cursor() as cur:
            cur.execute(
                "insert into identity.app_user (id, phone, given_name, father_name,"
                " grandfather_name, family_name) values (%s,'010','a','b','c','d')",
                [str(uuid.uuid4())])
except Exception as exc:  # noqa: BLE001 - the refusal is the point
    refused = exc
check("مسارُ قراءةٍ عاديٌّ في identity لا يُنشئ حساباً (RLS)",
      refused is not None and "row-level security" in str(refused).lower(), repr(refused)[:200])

print(f"\n{ok} PASS · {fail} FAIL")
raise SystemExit(1 if fail else 0)
