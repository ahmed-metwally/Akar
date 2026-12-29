"""السطحُ الإداريّ: مهمةٌ ومستهلكٌ، بضوابطهما — #74 · #92.

**السيمُ هو نقطتا النهاية نفسُهما** كما تسمّيه التذكرة، فالاختبارُ على حدّ HTTP
لا على الدوالّ: مهمةٌ تُنده من المُجدوِل ومستهلكٌ يُنده من الناقل، وكلاهما يصل
من الشبكة لا من بايثون.

**وأثقلُ ما يُختبر هنا الصمت**: مسارٌ إداريٌّ بهويةٍ فارغة **لا يفشل** — يرجع
`UPDATE 0` و200، فتبدو المهمةُ ناجحةً وهي لم تمسّ صفاً. فحالاتُ 401 و403 و422
أدناه كلُّها عن **الفرق بين الفشل بصوتٍ والنجاح الكاذب**.

يحتاج Postgres نافذاً بعد `db/apply.sh`.
"""
import json
import os
import sys
import uuid

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "catalog_listings"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
django.setup()

import psycopg2  # noqa: E402
from django.conf import settings  # noqa: E402
from django.test import Client  # noqa: E402

# عميلُ الاختبار ينادي المضيفَ `testserver`، وهو ليس في `ALLOWED_HOSTS` الإنتاجية
# بقصد. والإضافةُ هنا لا في الإعدادات، فلا يتسرّب مضيفُ اختبارٍ إلى الإنتاج.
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


SUF = uuid.uuid4().hex[:8]
ADMIN, PLAIN, OWNER = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
P_DRIFT, P_OK, P_EVENT = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
L_DRIFT, L_OK = uuid.uuid4(), uuid.uuid4()


def mig():
    c = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get(
            "MIGRATION_DB_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "")
        ),
        dbname=os.environ.get("DB_NAME", "akar"),
    )
    c.autocommit = True
    return c


conn = mig()
with conn.cursor() as c:
    c.execute(
        "insert into identity.app_user (id, phone, given_name, father_name,"
        " grandfather_name, family_name, is_admin) values"
        " (%s,%s,'إدارة','أحمد','علي','متولي',true),"
        " (%s,%s,'عادي','أحمد','علي','متولي',false),"
        " (%s,%s,'مالك','أحمد','علي','متولي',false)",
        (str(ADMIN), f"+2013{SUF[:7]}", str(PLAIN), f"+2014{SUF[:7]}",
         str(OWNER), f"+2015{SUF[:7]}"),
    )
    # **إسقاطٌ منحرفٌ بقصد**: العدُّ المخزَّن يخالف الحقيقة في `listings`.
    #   P_DRIFT: مخزَّنٌ 7 والحقيقةُ 1   · P_OK: مخزَّنٌ 1 والحقيقةُ 1
    #   P_EVENT: مخزَّنٌ 0، يرفعه المستهلك
    # و`area_id` عقدةٌ حقيقيةٌ من الشجرة لا نصٌّ حر (MELK-0031): صار إلزامياً
    # بـMELK-0044 — الإسنادُ الجغرافي شرطُ نشر. و`EG007003` هي الزقازيق.
    for pid, count in ((P_DRIFT, 7), (P_OK, 1), (P_EVENT, 0)):
        c.execute(
            "insert into catalog.property (id, owner_id, type, markaz, area_id,"
            " area_size, area_unit, location, approx_radius_m, attributes,"
            " public_listing_count)"
            " values (%s,%s,'apartment','الزقازيق','EG007003',120,'sqm',"
            " st_point(31.5,30.58)::geography, 500, '{}'::jsonb, %s)",
            (str(pid), str(OWNER), count),
        )
    for lid, pid in ((L_DRIFT, P_DRIFT), (L_OK, P_OK)):
        c.execute(
            # **والمنشورُ يحمل إسنادَه**: قيدا `listing_published_has_area` و
            # `listing_published_has_projection` يوجبان `area_id` و`area_path`
            # و`markaz` و`property_type` على كل منشور (MELK-0044).
            "insert into listings.listing (id, property_id, owner_id, purpose, price,"
            " status, published_at, seller_type, ownership_proven, area_id, area_path,"
            " markaz, property_type) values"
            " (%s,%s,%s,'sale',1000000,'published', now() - interval '2 day',"
            " 'owner', true, 'EG007003', %s, 'الزقازيق', 'apartment')",
            (str(lid), str(pid), str(OWNER), ["EG007003", "EG007"]),
        )


def stored(pid):
    with conn.cursor() as c:
        c.execute("select public_listing_count from catalog.property where id=%s", (str(pid),))
        return c.fetchone()[0]


client = Client()


def post(path, body):
    return client.post(path, data=json.dumps(body), content_type="application/json")


print("\n=== 1. بهويةٍ فارغة: يفشل بصوت، لا UPDATE 0 بهدوء ===")

r = post("/internal/admin/jobs/reconcile_projections", {})
check("المهمةُ بلا هوية ⇒ 401 لا 200", r.status_code == 401, f"status={r.status_code}")
check("والإسقاطُ المنحرف لم يُمسّ", stored(P_DRIFT) == 7, f"صار {stored(P_DRIFT)}")

r = post("/internal/admin/events/listing.published", {"property_id": str(P_EVENT),
                                                      "seller_type": "owner"})
check("والمستهلكُ بلا هوية ⇒ 401", r.status_code == 401, f"status={r.status_code}")
check("ولم يُسقِط شيئاً", stored(P_EVENT) == 0, f"صار {stored(P_EVENT)}")

print("\n=== 2. وبهويةٍ ليست إدارة: 403 ===")

r = post("/internal/admin/jobs/reconcile_projections", {"actor_id": str(PLAIN)})
check("غيرُ الإداريّ ⇒ 403", r.status_code == 403, f"status={r.status_code}")
check("والإسقاطُ لم يُمسّ بعد", stored(P_DRIFT) == 7, f"صار {stored(P_DRIFT)}")

print("\n=== 3. واسمٌ غيرُ مسجَّل: 404 لا 500 ===")

check(
    "مهمةٌ لا وجودَ لها ⇒ 404",
    post("/internal/admin/jobs/nope", {"actor_id": str(ADMIN)}).status_code == 404,
)
check(
    "وعقدٌ لا وجودَ له ⇒ 404",
    post("/internal/admin/events/nope.contract", {"actor_id": str(ADMIN)}).status_code == 404,
)

print("\n=== 4. والمهمةُ بالإدارة لا تُبلِّغ نجاحاً كاذباً ===")

# **هذه الحالةُ هي جوهرُ التذكرة.** المهمةُ تجري بهوية الإدارة، وسياسةُ
# `property_write` تحصر الكتابةَ في صاحب الصف أو إداريٍّ **أدخله بنفسه** — فكتابةُ
# المصالحة على صفوف غيرها ترجع `UPDATE 0` **بلا خطأ**. فلو عدّ الشغلُ ما نواه بدل
# ما وقع لأبلغ «أصلحتُ صفّاً» وهو لم يمسّ شيئاً، ولظلّ عقارٌ مختفياً من القائمة
# حتى يشتكي مالكُه. فالمطلوبُ 409 لا 200.
r = post("/internal/admin/jobs/reconcile_projections", {"actor_id": str(ADMIN)})
check("المصالحةُ التي منعتها السياسةُ ⇒ 409 لا 200", r.status_code == 409,
      f"status={r.status_code} body={r.content[:200]}")
check("وتقول إنها لم تُطبَّق", r.json().get("applied") is False, str(r.json())[:120])
check("وتسمّي المخرَج: دالةُ SECURITY DEFINER",
      "SECURITY DEFINER" in r.json().get("detail", ""))
check("والإسقاطُ المنحرف باقٍ على انحرافه — ولا يُدَّعى إصلاحُه",
      stored(P_DRIFT) == 7, f"صار {stored(P_DRIFT)}")

print("\n=== 5. و`as_of` تجعل الزمنَ قابلاً للاختبار بلا انتظار ===")

# **تُختبر على المقروء لا على المكتوب**: الكتابةُ ممنوعةٌ بالسياسة حتى الشريحةِ
# الثانية، فتُقاس `as_of` بأثرها على ما تراه المهمةُ من الحقيقة — وهو عددُ
# الصفوف التي تنوي إصلاحها. وبتاريخٍ سابقٍ للنشر تصير الحقيقةُ صفراً للجميع،
# فينوي الشغلُ إصلاحاً أكبرَ من الحاضر.
r_now = post("/internal/admin/jobs/reconcile_projections", {"actor_id": str(ADMIN)})
r_past = post("/internal/admin/jobs/reconcile_projections",
              {"actor_id": str(ADMIN), "as_of": "2020-01-01T00:00:00+00:00"})
check("كلتاهما 409 — السياسةُ واحدة", {r_now.status_code, r_past.status_code} == {409},
      f"{r_now.status_code} · {r_past.status_code}")


def intended(resp):
    """عددُ الصفوف التي نوى الشغلُ إصلاحَها، من نصّ 409."""
    import re as _re
    m = _re.search(r"نوت إصلاحَ (\d+)", resp.json().get("detail", ""))
    return int(m.group(1)) if m else -1


check("و`as_of` قبل النشر تُغيِّر ما يراه الشغلُ حقيقةً",
      intended(r_past) > intended(r_now),
      f"الحاضر={intended(r_now)} الماضي={intended(r_past)}")
check("وغيابُها يعني الحاضرَ لا الصفر", intended(r_now) >= 1, str(intended(r_now)))

print("\n=== 6. و`seller_type` مجهولٌ: يفشل بصوت، ولا يُصنَّف ضمناً `owner` (#92) ===")

before = stored(P_EVENT)
r = post("/internal/admin/events/listing.published",
         {"actor_id": str(ADMIN), "property_id": str(P_EVENT), "seller_type": "agency"})
check("قيمةٌ رابعةٌ ⇒ 422 لا 200", r.status_code == 422, f"status={r.status_code}")
check("والحدثُ غيرُ مستهلَك", r.json().get("consumed") is False, str(r.json())[:120])
check("ولم يُسقَط بهدوء — العدُّ كما كان", stored(P_EVENT) == before,
      f"{before} ⇒ {stored(P_EVENT)}")
check("ولا يُصنَّف ضمناً `owner`", "agency" in r.json().get("detail", ""))

for bad in (None, "", "owners", "OWNER", "Developer", 1):
    r = post("/internal/admin/events/listing.published",
             {"actor_id": str(ADMIN), "property_id": str(P_EVENT), "seller_type": bad})
    check(f"ولا تمرّ `{bad!r}`", r.status_code == 422, f"status={r.status_code}")

print("\n=== 7. والمعروفُ يعبر العقدَ ثم يصطدم بالسياسة، بصوت ===")

# **والمعروفُ يعبر بوّابةَ العقد** — ثم يصطدم بنفس السياسة، فيفشل بصوتٍ أيضاً.
# والفرقُ بين 422 و409 هو الفرقُ بين «حدثٌ لا أفهمه» و«فهمتُه ولم أستطع تطبيقه»:
# الأولُ يبقى في الأرشيف حتى يُحدَّث العقد، والثاني حتى تُفتح الكتابة.
for known in ("owner", "developer"):
    before = stored(P_EVENT)
    r = post("/internal/admin/events/listing.published",
             {"actor_id": str(ADMIN), "property_id": str(P_EVENT), "seller_type": known})
    check(f"`{known}` يعبر بوّابةَ العقد — لا 422", r.status_code != 422,
          f"status={r.status_code}")
    check(f"ثم يفشل بصوتٍ على السياسة ({known}) ⇒ 409", r.status_code == 409,
          f"status={r.status_code} body={r.content[:160]}")
    check(f"ولم يُسقِط شيئاً صامتاً ({known})", stored(P_EVENT) == before,
          f"{before} ⇒ {stored(P_EVENT)}")

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
