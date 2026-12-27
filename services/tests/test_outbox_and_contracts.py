"""عقودُ الأحداث، وOutbox، وسجلُّ الإبطال — #38 · MELK-0048.

**الناقلُ هو Postgres نفسُه**، فما يُختبر هنا ليس «هل وصل الحدث» بل الثلاثة التي
تجعل الوصولَ لا يهمّ:

1. **الحدثُ يُكتب في نفس معاملة الفعل** — فإمّا وقعا وإمّا لم يقع واحدٌ منهما،
   ولا يحتاج الناشرُ إقراراً من خارج قاعدته (§8).
2. **وحدثٌ وصل مرتين لا يُنتج صفَّين** — بمفتاح `event_id` لا بوقت الوصول
   (§244)، لأن وقتَ الوصول يختلف بين تسليمين لنفس الحدث فلا يُبطل شيئاً.
3. **ولا تصريفَ قبل تأكيد الأرشفة** (§8) — والأرشيفُ لم يُبنَ (#42)، فالشرطُ
   يمنع الشطبَ اليوم **وذلك صحيحٌ لا عطب**: ما لم يُؤرشَف لا يُفقد.

يحتاج Postgres نافذاً بعد `db/apply.sh`.
"""
import json
import os
import pathlib
import sys
import uuid

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "catalog_listings"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
django.setup()

import psycopg2  # noqa: E402

from _shared import outbox  # noqa: E402
from _shared.db_identity import db_identity  # noqa: E402

ok = fail = 0
# **مُرسىً إلى جذر المستودع لا إلى مجلد التشغيل**: الطقمُ يُشغَّل من ،
# فمسارٌ نسبيٌّ يجد العيّناتِ عند التشغيل اليدويِّ ويفقدها في الطقم.
CONTRACTS_DIR = pathlib.Path(__file__).resolve().parents[2] / "contracts" / "events"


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
SUF = uuid.uuid4().hex[:8]
OWNER = uuid.uuid4()
with conn.cursor() as c:
    c.execute("insert into identity.app_user (id, phone, given_name, father_name,"
              " grandfather_name, family_name)"
              " values (%s,%s,'مالك','أحمد','علي','متولي')",
              (str(OWNER), f"+2020{SUF[:7]}"))

print("\n=== 1. العقودُ السبعةُ مودعةٌ بعيّناتها ===")

for name in outbox.CONTRACTS:
    p = CONTRACTS_DIR / f"{name}.json"
    check(f"عيّنةُ {name} مودعة", p.exists(), str(p))
    if not p.exists():
        continue
    cases = json.loads(p.read_text(encoding="utf-8"))
    bad = [c["case"] for c in cases
           if "event_id" not in c["event"] or "schema_version" not in c["event"]]
    check(f"  وكلُّ عيّناتها تحمل `event_id` و`schema_version`", not bad, str(bad))

# **المساراتُ التي تُنسى** (§ت-6) — موجودةٌ بالعيّنة لا بالوعد.
all_cases = []
for name in outbox.CONTRACTS:
    p = CONTRACTS_DIR / f"{name}.json"
    if p.exists():
        all_cases += [(name, c) for c in json.loads(p.read_text(encoding="utf-8"))]

labels = " | ".join(c["case"] for _, c in all_cases)
for path in ("وصل مرتين", "قبل EvidenceApproved", "بلا دبوس",
             "اختياريةٍ غائبة", "إصدارُ مخططٍ أقدم", "مطوّرٍ"):
    check(f"مسارٌ مودَع: «{path}»", path in labels)

# **والحقلُ الغائبُ غائبٌ لا صفر**: صفرٌ يدخل الحساب وغيابٌ لا يدخله.
no_pin = [c for n, c in all_cases if "بلا دبوس" in c["case"]][0]["event"]
check("و«بلا دبوس» يُسقط الحقلَ ولا يضع null محسوباً", "building_id" not in no_pin)

older = [c for n, c in all_cases if "أقدم" in c["case"]][0]["event"]
check("و«إصدارٌ أقدم» ينقص حقولاً ويبقى مقروءاً",
      "market_period_id" not in older and older["listing_id"])

print("\n=== 2. والتصنيفُ يُرسل مع الحدث أو لا يُنشر الحدث ===")

with db_identity(user_id=str(OWNER)):
    base = {"listing_id": str(uuid.uuid4()), "property_id": str(uuid.uuid4()),
            "purpose": "sale", "price": "1850000.00", "listing_seq": 1,
            "at": "2026-12-24T18:00:00Z", "lister_id": str(OWNER)}

    for missing, label in (("seller_type_at_event", "نوعُ البائع"),
                           ("markaz_at_event", "المركز")):
        payload = {**base, "seller_type_at_event": "owner", "markaz_at_event": "الزقازيق"}
        payload.pop(missing)
        try:
            outbox.publish("listings", "ListingPublished", payload, using="listings")
            raised = False
        except outbox.MissingClassification as e:
            raised = "يسأل خدمةً أخرى" in str(e)
        check(f"`ListingPublished` بلا {label} ⇒ يُرفض، والرسالةُ تقول لماذا", raised)

    try:
        outbox.publish("listings", "ListingDeleted", {**base}, using="listings")
        unknown = False
    except outbox.UnknownContract:
        unknown = True
    check("وعقدٌ غيرُ معروفٍ يُرفض — والعقودُ تُصدَّر ولا تُغيَّر في مكانها", unknown)

    good = {**base, "seller_type_at_event": "owner", "markaz_at_event": "الزقازيق"}
    w = outbox.publish("listings", "ListingPublished", good, using="listings")
check("والكاملُ يُقبل", bool(w.event_id))

print("\n=== 3. وحدثٌ وصل مرتين لا يُنتج صفَّين ===")

with db_identity(user_id=str(OWNER)):
    again = outbox.publish("listings", "ListingPublished", {**good, "event_id": w.event_id}, using="listings")
with conn.cursor() as c:
    c.execute("select count(*) from listings.outbox where event_id=%s", (w.event_id,))
    check("نفسُ `event_id` مرتين ⇒ صفٌّ واحد", c.fetchone()[0] == 1)
check("ولا يفشل الناشر", again.event_id == w.event_id)

# **وإعادةُ تسليمٍ بحِملٍ مختلفٍ تحت نفس المعرّف**: الحدثُ واقعةٌ وقعت، فالأولُ
# هو الصحيح. **والمُعاد لا يكتب فوقه ولا يُسقط الناشر** — فناشرٌ يفشل على
# إعادةِ تسليمٍ يوقف طابورَه كلَّه على حدثٍ قديم.
with db_identity(user_id=str(OWNER)):
    tampered = outbox.publish(
        "listings", "ListingPublished",
        {**good, "event_id": w.event_id, "price": "9999999.00",
         "markaz_at_event": "بلبيس"},
        using="listings",
    )
with conn.cursor() as c:
    c.execute("select payload->>'price', payload->>'markaz_at_event'"
              "  from listings.outbox where event_id=%s", (w.event_id,))
    price, markaz = c.fetchone()
check("وحِملٌ مختلفٌ تحت نفس المعرّف لا يكتب فوق الأول",
      price == "1850000.00" and markaz == "الزقازيق", f"{price} · {markaz}")
check("ولا يُسقط الناشر", tampered.event_id == w.event_id)

with db_identity(user_id=str(OWNER)):
    first = outbox.record_consumed("catalog", w.event_id, "ListingPublished")
    second = outbox.record_consumed("catalog", w.event_id, "ListingPublished")
check("وسجلُّ الإبطال يقبل أولَ استهلاكٍ ويردّ الثاني", first is True and second is False)

with conn.cursor() as c:
    c.execute("select has_table_privilege('akar_catalog','catalog.consumed_event','delete'),"
              "       has_table_privilege('akar_catalog','catalog.consumed_event','update')")
    d, u = c.fetchone()
    check("ولا حذفَ ولا تعديلَ على سجل الإبطال — إبطالٌ يُمحى يعيد العطب",
          d is False and u is False)

print("\n=== 4. والحِملُ لا يُعدَّل بعد كتابته ===")

with conn.cursor() as c:
    try:
        c.execute("update listings.outbox set payload = '{}'::jsonb where event_id=%s",
                  (w.event_id,))
        mutated = True
    except psycopg2.Error:
        conn.rollback()
        mutated = False
    check("تعديلُ الحِمل مرفوض — الحدثُ واقعةٌ وقعت", not mutated)

    c.execute("update listings.outbox set delivered_at = now(), attempts = 1"
              " where event_id=%s", (w.event_id,))
    check("وتغييرُ الحالةِ مقبول", True)

print("\n=== 5. ولا تصريفَ قبل تأكيد الأرشفة ===")

with conn.cursor() as c:
    c.execute("select listings.outbox_purge()")
    purged = c.fetchone()[0]
check("مُسلَّمٌ بلا أرشفةٍ ⇒ لا يُشطب — والأرشيفُ لم يُبنَ (#42)", purged == 0, str(purged))

with conn.cursor() as c:
    c.execute("update listings.outbox set archived_at = now() where event_id=%s", (w.event_id,))
    c.execute("select listings.outbox_purge()")
    check("وبعد تأكيد الأرشفة يُشطب", c.fetchone()[0] == 1)

with conn.cursor() as c:
    c.execute("select has_table_privilege('akar_listings','listings.outbox','delete')")
    check("ولا منحَ حذفٍ مفتوحٍ لدور الخدمة — الشرطُ في الدالّة لا في وعدٍ بالكود",
          c.fetchone()[0] is False)

print("\n=== 6. والفشلُ الجزئيُّ يُكتب ولا يُبتلع ===")

with db_identity(user_id=str(OWNER)):
    a = outbox.publish("listings", "HeartbeatIgnored",
                       {"listing_id": str(uuid.uuid4()), "at": "2026-12-24T18:20:00Z"},
                       using="listings")
    b = outbox.publish("listings", "HeartbeatIgnored",
                       {"listing_id": str(uuid.uuid4()), "at": "2026-12-24T18:21:00Z"},
                       using="listings")
    outbox.mark_failed("listings", a.event_id, "المستهلكُ ردّ 500", using="listings")
    outbox.mark_delivered("listings", b.event_id, using="listings")

with conn.cursor() as c:
    c.execute("select attempts, last_error, delivered_at is null"
              "  from listings.outbox where event_id=%s", (a.event_id,))
    attempts, err, still_pending = c.fetchone()
    check("الفاشلُ يبقى معلَّقاً بمحاولةٍ وخطأٍ مكتوب",
          attempts == 1 and err and still_pending, f"{attempts} · {err}")
    c.execute("select delivered_at is not null from listings.outbox where event_id=%s",
              (b.event_id,))
    check("وفشلُ دفعةٍ لا يمنع البقية", c.fetchone()[0] is True)

with db_identity(user_id=str(OWNER)):
    nxt = [r["event_id"] for r in outbox.pending("listings", using="listings")]
check("والمتبقي يُلتقط في الدورة التالية", str(a.event_id) in [str(x) for x in nxt],
      str(nxt)[:100])

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
