"""مسارُ قراءة الإعلانات: ما يُعرض، وما لا يُعرض، وبأيِّ ترتيب.

المرجع: تذكرة `.scratch/15-web-client/issues/01` · MELK-0001 (العقارُ كيانٌ
مستقل) · MELK-0007 (تاريخُ السعر من الملاحَظ) · MELK-0008 (التواصلُ داخل
المنصة) · MELK-0011 §ت-11 (الفلترةُ على الغرض والمركز) · MELK-0012 (فهرسان) ·
MELK-0016 (الاكتمالُ يُعرض ولا يُرتِّب) · MELK-0022 (الإسقاطُ المحلي).

يحتاج Postgres نافذاً بعد `db/apply.sh`. ولا يمسّ الـ Gateway: سطحُه مُثبَّتٌ
في `test_gateway.py`، وهذا يختبر الطبقةَ التي تُغذّيه.
"""
import json
import os
import uuid

import django
from django.conf import settings

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "catalog_listings"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
django.setup()

import psycopg2  # noqa: E402

from _shared.db_identity import db_identity  # noqa: E402
from catalog_listings.api import read  # noqa: E402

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
OWNER = uuid.uuid4()
DEV = uuid.uuid4()
# عقارٌ ناقصُ الخصائص **نُشر أحدثَ** من الكامل: لو دخل الاكتمالُ الترتيبَ لسبقه.
P_FULL, P_BARE, P_DEV, P_RENT, P_DRAFT = (uuid.uuid4() for _ in range(5))
L_FULL, L_BARE, L_DEV, L_RENT, L_DRAFT, L_OLD = (uuid.uuid4() for _ in range(6))
EXACT = (31.502, 30.587)


def seed():
    conn = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get("MIGRATION_DB_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "")),
        dbname=os.environ.get("DB_NAME", "akar"),
    )
    conn.autocommit = True
    with conn.cursor() as c:
        c.execute(
            "insert into identity.app_user (id, phone, given_name, father_name,"
            " grandfather_name, family_name)"
            " values (%s,%s,%s,'أحمد','علي','متولي'),(%s,%s,%s,'أحمد','علي','متولي')",
            (str(OWNER), f"+2010{SUF[:7]}", "مالك", str(DEV), f"+2011{SUF[:7]}", "مطوّر"),
        )
        # **عُقَدٌ حقيقيةٌ من الشجرة لا نصٌّ حر** (MELK-0031): `area_id` صار
        # إلزامياً على العقار، وقيدُه أمسك هذه البذرةَ حين كانت تزرع «الزقازيق»
        # نصّاً. والعقدتان من مراكز الشرقية: EG007003 الزقازيق · EG007014 أبوكبير.
        rows = [
            (P_FULL, OWNER, "الزقازيق", "EG007003", 160, '{"rooms":3,"bathrooms":2,"finishing":"سوبر لوكس","floor":4}', 1),
            (P_BARE, OWNER, "الزقازيق", "EG007003", 120, "{}", 1),
            (P_DEV, DEV, "الزقازيق", "EG007003", 140, "{}", 1),
            (P_RENT, OWNER, "أبوكبير", "EG007014", 100, '{"rooms":2}', 1),
            (P_DRAFT, OWNER, "الزقازيق", "EG007003", 90, "{}", 0),
        ]
        AREA_OF, MARKAZ_OF, SIZE_OF = {}, {}, {}
        for pid, owner, markaz, area_id, area, attrs, count in rows:
            AREA_OF[pid] = area_id
            MARKAZ_OF[pid] = markaz
            SIZE_OF[pid] = area
            c.execute(
                "insert into catalog.property (id, owner_id, type, markaz, area_id,"
                " area_size, area_unit, location, approx_radius_m, attributes,"
                " public_listing_count)"
                " values (%s,%s,'apartment',%s,%s,%s,'sqm', st_point(%s,%s)::geography,"
                " 500, %s::jsonb, %s)",
                (str(pid), str(owner), markaz, area_id, area, EXACT[0], EXACT[1],
                 attrs, count),
            )
        # **أولاً** الإعلانُ السابق على نفس العقار: الفهرسُ الفريد يسمح بمنشورٍ
        # واحدٍ لكل (عقار · غرض)، فيُنشر ويُنهى قبل أن يُنشر الذي يخلفه. وهذا
        # تعاقبٌ حقيقي لا ترتيبُ أسطرٍ في اختبار.
        c.execute(
            "insert into listings.listing (id, property_id, owner_id, purpose, price,"
            " status, published_at, seller_type, ownership_proven, area_id, area_path,"
            " markaz, property_type, area_size, area_unit)"
            " values (%s,%s,%s,'sale',1600000,'published',"
            " now() - interval '200 day','owner',true,%s,%s,%s,'apartment',%s,'sqm')",
            (str(L_OLD), str(P_FULL), str(OWNER), AREA_OF[P_FULL],
             [AREA_OF[P_FULL], "EG007"], MARKAZ_OF[P_FULL], SIZE_OF[P_FULL]),
        )
        c.execute(
            # **مؤرشفٌ بسبب، لا «منتهي المدة».** `expired` لم تعد حالةً
            # (0009): المنتهي يُخفى، والمنتهي **الذي له `ended_at`** مؤرشفٌ —
            # والأرشفةُ لا تكون بغير سبب. و«اتسحب» لا يدّعي بيعاً لم يقع.
            "update listings.listing set status='archived',"
            " archive_reason='withdrawn',"
            " ended_at = now() - interval '150 day' where id=%s",
            (str(L_OLD),),
        )

        listings = [
            # (المعرّف، العقار، المالك، الغرض، السعر، الحالة، منذ كم يوماً، البائع)
            (L_FULL, P_FULL, OWNER, "sale", 1450000, "published", 3, "owner"),
            (L_BARE, P_BARE, OWNER, "sale", 900000, "published", 1, "owner"),
            (L_DEV, P_DEV, DEV, "sale", 2000000, "published", 2, "developer"),
            (L_RENT, P_RENT, OWNER, "rent", 45000, "published", 4, "owner"),
            (L_DRAFT, P_DRAFT, OWNER, "sale", 700000, "draft", None, "owner"),
        ]
        for lid, pid, owner, purpose, price, status, days, seller in listings:
            c.execute(
                "insert into listings.listing (id, property_id, owner_id, purpose, price,"
                " status, published_at, seller_type, ownership_proven, area_id,"
                " area_path, markaz, property_type, area_size, area_unit)"
                " values (%s,%s,%s,%s,%s,%s,"
                + ("now() - make_interval(days => %s)" if days is not None else "null")
                + ",%s, true, %s, %s, %s, 'apartment', %s, 'sqm')",
                (str(lid), str(pid), str(owner), purpose, price, status,
                 *((days,) if days is not None else ()), seller,
                 AREA_OF[pid], [AREA_OF[pid], "EG007"], MARKAZ_OF[pid], SIZE_OF[pid]),
            )
        # صورتان على الإعلان الكامل. **والطقمُ يملك عيّنتَه ولا ينتظر بذرة**:
        # CI يُطبّق الهجرات ثم يُشغّل الطقمَ بلا `seed_demo`، ففحصُ غلافٍ
        # معتمدٌ على البذرة يمرّ هنا ويسقط هناك.
        for order in (0, 1):
            c.execute(
                "insert into listings.listing_photo (id, listing_id, storage_path,"
                " content_hash, captured_at, sort_order)"
                " values (gen_random_uuid(), %s, %s, %s, now(), %s)",
                (str(L_FULL), f"{L_FULL}/{order}.png", f"hash-{order}", order),
            )
    conn.close()


seed()

print("\n=== 1. غيرُ المنشور لا يظهر، في القائمة ولا في البحث ولا بمعرّفه ===")
with db_identity():
    feed = read.feed(page_size=50)
    ids = {item["listing_id"] for item in feed["items"]}
check("المسودّةُ غائبةٌ عن القائمة", str(L_DRAFT) not in ids)
with db_identity():
    check("ولا تُقرأ بمعرّفها", read.detail(str(L_DRAFT)) is None)
with db_identity():
    found = read.feed(markaz="الزقازيق", page_size=50)
check("ولا تظهر في البحث",
      str(L_DRAFT) not in {i["listing_id"] for i in found["items"]})

print("\n=== 2. الترتيبُ لا يقرأ اكتمالاً ولا دفعاً ===")
with db_identity():
    order = [i["listing_id"] for i in read.feed(purpose="sale", page_size=50)["items"]]
bare_first = order.index(str(L_BARE)) < order.index(str(L_FULL))
check("الناقصُ الأحدثُ يسبق الكاملَ الأقدم", bare_first,
      f"order={order}")
check("ولا حقلَ اكتمالٍ أو دفعٍ في النموذج أصلاً",
      not {f.name for f in read.Listing._meta.get_fields()}
      & {"completeness", "is_paid", "payment_id", "boost", "rank"})

print("\n=== 3. المرشِّحاتُ أربعة، ولا خامسَ لها ===")
# §ت-11 أجّل النوعَ والسعر، **ونقض مالكُ المنتج التأجيل** (15 ديسمبر 2026)
# والنقضُ مسجَّلٌ في تذكرة 04. فالاختبارُ يحرس الأربعةَ ويحرس ألّا تزيد.
#
# ثم أُضيف `q` و`sort` (16 ديسمبر 2026)، **وكان الحارسُ يمنع `sort` نصّاً
# فأمسكهما** — وهذا عملُه. والقرارُ أن يُسمح بهما لأن ما كان يحرسه الحارسُ شيءٌ
# آخر: أن لا يُرتَّب بالاكتمال ولا بالدفع (MELK-0016 §4 · MELK-0017). و`sort`
# هنا اختيارُ الباحثِ نفسِه من بين «الأحدث» و«الأقلّ سعراً» و«الأعلى سعراً»،
# ولا واحدٌ منها اكتمالٌ ولا دفع — فحراستُها تنتقل إلى **قيم** `ORDERINGS` في
# الفقرة 11، لا إلى منع الاسم. و`q` صندوقُ بحثٍ لا مرشِّحُ صفة: يقبل رقمَ
# إعلانٍ أو اسمَ مركز، وكلاهما داخلَ الأربعة أصلاً.
import inspect  # noqa: E402
params = set(inspect.signature(read.feed).parameters)
check("الأربعةُ مرشِّحات",
      {"purpose", "markaz", "property_type", "min_price", "max_price"} <= params)
# ثم أُضيفت `min_rooms` و`min_bathrooms` و`finishing` و`min_area`/`max_area`
# (16 ديسمبر 2026، بطلب مالك المنتج بعد دراسة شريط البحث الحكومي) — **وأمسكها
# الحارسُ**، وهذا عملُه. والقرارُ أن تُسمَح لأنها **الخصائصُ الأربعُ الإلزامية
# نفسُها** (MELK-0016) والمساحة؛ وما كان الحارسُ يحرسه شيءٌ آخر: ألّا يدخل
# الاكتمالُ أو الدفعُ ترشيحاً ولا ترتيباً (MELK-0016 §4 · MELK-0017).
#
# فالحراسةُ تنتقل من منع الأسماء إلى منع **ما لا يجوز أن يُرشَّح به أبداً**.
check("ولا اكتمالَ ولا دفعَ في المرشِّحات",
      not params & {"completeness", "boost", "is_paid", "rank", "payment_id"},
      f"params={sorted(params)}")

with db_identity():
    by_kind = read.feed(property_type="apartment", page_size=50)
    none_kind = read.feed(property_type="farm_land", page_size=50)
    cheap = read.feed(purpose="sale", max_price=1000000, page_size=50)
    dear = read.feed(purpose="sale", min_price=1000000, page_size=50)
check("النوعُ يُرشِّح", len(by_kind["items"]) > 0 and len(none_kind["items"]) == 0,
      f"apartment={len(by_kind['items'])} farm_land={len(none_kind['items'])}")
check("ونطاقُ السعر يُرشِّح",
      str(L_BARE) in {i["listing_id"] for i in cheap["items"]}
      and str(L_BARE) not in {i["listing_id"] for i in dear["items"]},
      f"cheap={[i['price'] for i in cheap['items']]}")
with db_identity():
    bogus = read.feed(property_type="قصر", page_size=50)
    unfiltered = read.feed(page_size=50)
# نوعٌ خارجَ معجم القاعدة يُهمَل: لا يُسقط البحثَ ولا يُضيّقه إلى فراغٍ يُقرأ
# «لا عقارَ من هذا النوع» — والمعجمُ يُحرَس عند حدّ الـ Gateway بـ400.
check("ونوعٌ خارجَ المعجم يُهمَل لا يُفرّغ النتائج",
      len(bogus["items"]) == len(unfiltered["items"]),
      f"bogus={len(bogus['items'])} all={len(unfiltered['items'])}")

print("\n=== 3ب. العدّادُ عددُ المطابق كلِّه لا طولُ الصفحة ===")
with db_identity():
    narrow = read.feed(purpose="sale", page_size=1)
    wide = read.feed(purpose="sale", page_size=50)
# وكان المعروضُ طولَ الصفحة، فصفحةٌ من خمسين تقول «20 إعلاناً» — **ويُقرأ أن
# هذا كلُّ السوق**، فينصرف الباحث. والفرقُ لا يظهر إلا بصفحةٍ أضيقَ من النتائج.
check("طولُ الصفحة واحد", len(narrow["items"]) == 1)
check("والعدّادُ أكبرُ منه", narrow["total"] > 1, f"total={narrow['total']}")
check("ويساوي عددَ المطابق كلِّه",
      narrow["total"] == len(wide["items"]), f"{narrow['total']} vs {len(wide['items'])}")
check("ولا يتغيّر بتغيّر الصفحة",
      read.feed(purpose="sale", page_size=1, page=2)["total"] == narrow["total"])

print("\n=== 4. البيعُ لا يظهر في الإيجار ولا العكس ===")
with db_identity():
    sale = {i["listing_id"] for i in read.feed(purpose="sale", page_size=50)["items"]}
    rent = {i["listing_id"] for i in read.feed(purpose="rent", page_size=50)["items"]}
check("إعلانُ الإيجار غائبٌ عن نتائج البيع", str(L_RENT) not in sale)
check("وإعلانُ البيع غائبٌ عن نتائج الإيجار", str(L_FULL) not in rent)
check("وكلٌّ يظهر في بابه", str(L_RENT) in rent and str(L_FULL) in sale)

print("\n=== 5. القائمةُ الافتراضية ملّاكٌ وحدهم ===")
check("وحدةُ المطوّر المنشورة لا تظهر في الافتراضي", str(L_DEV) not in ids)
with db_identity():
    devs = {i["listing_id"] for i in read.feed(seller_type="developer", page_size=50)["items"]}
# وحدةُ هذا التشغيل حاضرة، وكلُّ ما في الفهرس من صنف المطوّر. **ولا يُشترط أن
# يكون وحدَه**: الفحصُ كان يقول `== {L_DEV}` فيُحمِّر على قاعدةٍ فيها صفوفُ
# تشغيلٍ سابق — وهو خطأٌ في الفحص لا في النظام. والمعنى المقصود: لا مالكَ
# يتسرّب إلى فهرس المطوّرين.
check("ووحدةُ هذا التشغيل حاضرةٌ في فهرسها الثاني", str(L_DEV) in devs, f"devs={devs}")
with db_identity():
    owners = {i["listing_id"] for i in read.feed(page_size=50)["items"]}
check("ولا إعلانَ مالكٍ واحدٍ يتسرّب إلى فهرس المطوّرين",
      not (devs & owners), f"overlap={devs & owners}")

print("\n=== 6. لا رقمَ تليفونٍ في أيِّ جسمِ جواب ===")
with db_identity():
    bodies = [
        json.dumps(read.feed(page_size=50), default=str),
        json.dumps(read.feed(markaz="الزقازيق", page_size=50), default=str),
        json.dumps(read.detail(str(L_FULL)), default=str),
    ]
check("لا رقمَ المالك ولا المطوّر في الثلاثة",
      not any(f"+2010{SUF[:7]}" in b or f"+2011{SUF[:7]}" in b for b in bodies))
check("ولا مفتاحَ هاتفٍ بأي تسمية",
      not any(k in b for b in bodies for k in ('"phone"', '"mobile"', '"whatsapp"')))

# **وكان هنا عكسُ هذا تماماً**: فحصٌ يُثبت أن الإحداثيةَ الدقيقة لا تخرج في
# أيِّ ردّ (تذكرة 01). ونقضَ ذلك قرارُ مالك المنتج (٢٤ ديسمبر ٢٠٢٦): دبوسٌ على
# الموضع لا دائرةٌ حوله. فالفحصُ انقلب، ويبقى حارساً في الاتجاه الجديد.
print("\n=== 7. والإحداثيةُ الدقيقةُ تخرج، وهي الموضعُ نفسُه ===")
check("مفتاحُ location في الأجسام",
      all('"location"' in b for b in bodies))

print("\n=== 8. الدبوسُ على نقطة المبنى بالضبط ===")
with db_identity():
    one = read.detail(str(L_FULL))
point = one["location"]
check("الموضعُ محمولٌ في الرد", point is not None)
check("وهو نقطةُ المبنى نفسُها لا مُزاحةٌ عنها",
      point and (round(point["lon"], 6), round(point["lat"], 6)) == EXACT,
      f"point={point} EXACT={EXACT}")
check("ولا مركزَ دائرةٍ ولا نصفَ قطرٍ في الرد",
      "approx_center" not in one and "approx_radius_m" not in one)

print("\n=== 9. تاريخُ السعر على العقار عبر إعلاناتٍ متعاقبة ===")
history = [point["price"] for point in one["price_history"]]
check("الإعلانُ المنتهي والقائمُ كلاهما في التاريخ",
      len(history) >= 2, f"history={history}")
check("وفيه سعرُ الإعلان السابق",
      any(h.startswith("1600000") for h in history), f"history={history}")
check("وسعرُ الإعلان القائم",
      any(h.startswith("1450000") for h in history), f"history={history}")

print("\n=== 10. رقمُ الإعلان المعلن، والصندوقُ الحرّ ===")
with db_identity():
    everything = read.feed(page_size=50)
refs = [row["reference"] for row in everything["items"]]
check("كلُّ رقمٍ ستُّ خاناتٍ عشرية",
      all(isinstance(r, str) and r.isdigit() and len(r) == 6 for r in refs), f"refs={refs}")
check("ولا رقمَ مكرَّراً", len(set(refs)) == len(refs), f"refs={refs}")

with db_identity():
    by_number = read.feed(q=refs[0])
check("البحثُ بالرقم يُرجع إعلانَه وحدَه",
      by_number["total"] == 1 and by_number["items"][0]["reference"] == refs[0],
      f"total={by_number['total']}")

# رقمٌ لا وجودَ له نتائجُه صفر، **لا كلُّ السوق**: لو سقط المرشِّحُ صامتاً لرأى
# الباحثُ خلاصةً كاملةً وظنّ أن إعلانه بينها.
with db_identity():
    absent = read.feed(q="999999")
check("ورقمٌ غيرُ موجودٍ لا يُرجع شيئاً", absent["total"] == 0, f"total={absent['total']}")

# اسمُ مركزٍ ناقصٌ يوافق: الباحثُ يكتب «زقازيق» لا «الزقازيق».
whole = everything["items"][0]["markaz"]
part = whole[2:] if whole.startswith("ال") else whole[1:]
with db_identity():
    by_name = read.feed(q=part, page_size=50)
check(f"والبحثُ بجزءٍ من الاسم «{part}» يوافق {whole}",
      by_name["total"] >= 1 and all(i["markaz"] == whole for i in by_name["items"]),
      f"total={by_name['total']}")

# والهمزةُ والمسافةُ لا تفرّقان (تذكرة 296): المحفوظُ «أبوكبير» والباحثُ يكتب
# «ابو كبير». فيُكتب اسمُ المركز بهمزةٍ زائدةٍ أولَه ومسافةٍ في وسطه، ويُطلب أن يجده.
for spelled in ("أ" + whole[1:] if whole[0] == "ا" else whole.replace("أ", "ا"),
                whole[:2] + " " + whole[2:]):
    with db_identity():
        folded = read.feed(q=spelled, page_size=50)
    check(f"«{spelled}» يجد ما يجده «{whole}»",
          folded["total"] >= 1 and all(i["markaz"] == whole for i in folded["items"]),
          f"total={folded['total']}")

# المرشِّحُ الصريحُ يغلب الصندوقَ الحرّ، فلا يُوسِّع الحرُّ بحثاً ضُيِّق.
with db_identity():
    both = read.feed(q="قنا", markaz=whole, page_size=50)
check("والمركزُ المختار يغلب نصَّ الصندوق الحرّ",
      all(i["markaz"] == whole for i in both["items"]),
      f"markaz={[i['markaz'] for i in both['items']]}")

print("\n=== 11. الترتيبُ الذي يختاره الباحث ===")
with db_identity():
    asc = [float(i["price"]) for i in read.feed(sort="price_asc", purpose="sale", page_size=50)["items"]]
    desc = [float(i["price"]) for i in read.feed(sort="price_desc", purpose="sale", page_size=50)["items"]]
    unknown = read.feed(sort="area", page_size=50)["items"]
check("الأقلُّ سعراً تصاعديّ", asc == sorted(asc), f"asc={asc}")
check("والأعلى سعراً تنازليّ", desc == sorted(desc, reverse=True), f"desc={desc}")
check("وترتيبٌ مجهولٌ يسقط على الأحدث نشراً ولا يرمي",
      [i["listing_id"] for i in unknown] == [i["listing_id"] for i in everything["items"]])
# **ولا ترتيبَ بالمساحة**: صفةُ عقارٍ خلف الحدّ، وفرزُها يستلزم قراءةَ كلِّ
# المطابق من المخططين في كل طلب — فيسقط الترقيم. وهذا الفحصُ يمنع تسلُّلَها.
check("والمساحةُ ليست في الترتيبات",
      not {"area", "area_size"} & set(read.ORDERINGS), f"orderings={sorted(read.ORDERINGS)}")

print("\n=== 12. الترشيحُ بعقدة الشجرة، والترتيبُ بالمساحة ===")
with db_identity():
    rows = read.feed(page_size=50)["items"]
check("الخلاصةُ غيرُ فارغة قبل فحص العقدة", bool(rows))

with db_identity():
    sample = read.Listing.objects.filter(status="published").first()
    node = sample.area_id
    parent = sample.area_path[-1] if sample.area_path else None
    by_node = read.feed(area_id=node, page_size=50)
    by_root = read.feed(area_id=parent, page_size=50) if parent else None
check("الترشيحُ بالعقدة يُرجع ما عليها",
      by_node["total"] >= 1 and all(i["listing_id"] for i in by_node["items"]),
      f"total={by_node['total']}")
# **والعقدةُ تُرشِّح ما تحتها**: محافظةٌ تَعرض مراكزَها وقراها، وإلا لكانت
# صفحتُها فارغةً والسوقُ تحتها مملوءاً.
check("والجذرُ يُرجع ما عليه وما تحته",
      by_root is None or by_root["total"] >= by_node["total"],
      f"root={by_root and by_root['total']} node={by_node['total']}")

with db_identity():
    missing = read.feed(area_id="EG999", page_size=50)
check("وعقدةٌ لا إعلانَ عليها تُرجع صفراً لا كلَّ شيء",
      missing["total"] == 0, f"total={missing['total']}")

with db_identity():
    asc = [float(i["area_size"]) for i in
           read.feed(sort="area_asc", page_size=50)["items"] if i.get("area_size")]
    desc = [float(i["area_size"]) for i in
            read.feed(sort="area_desc", page_size=50)["items"] if i.get("area_size")]
check("والترتيبُ بالمساحة تصاعدياً", asc == sorted(asc), f"asc={asc}")
check("وتنازلياً", desc == sorted(desc, reverse=True), f"desc={desc}")
# كان متعذّراً قبل إسقاط `0006`: فرزُ المساحة كان يستلزم قراءةَ كلِّ المطابق
# من المخططين ثم فرزَه في الذاكرة — فيسقط الترقيم.
check("وصارت المساحةُ في الترتيبات بعد الإسقاط",
      {"area_asc", "area_desc"} <= set(read.ORDERINGS),
      f"orderings={sorted(read.ORDERINGS)}")

# ── غلافُ البطاقة ───────────────────────────────────────────────────────────
#
# **الغلافُ في الخلاصة هو أولى صور التفصيل، لا صورةٌ أخرى.** لو افترقا لظهرت
# في البطاقة صورةٌ لا يجدها القارئُ حين يفتح الإعلان — وهو عطبٌ لا يُشتكى منه
# ويُفقد الثقةَ بصمت. والحقلُ موجودٌ دائماً: `None` حين لا صورة، لا غياباً.
with db_identity():
    page = read.feed(page_size=12)
present = [i for i in page["items"] if "cover_photo" in i]
check("والغلافُ حاضرٌ في كلِّ بطاقة، ولو بلا صورة",
      len(present) == len(page["items"]),
      f"{len(present)} من {len(page['items'])}")

# **والغلافُ معرّفٌ لا مسارَ تخزين**، فلا يُقارَن بـ`photos[0]` — تلك مسارات.
# الثابتُ الصحيح: غلافُ البطاقة هو غلافُ صفحة الإعلان نفسِه. ولو افترقا لعرضت
# البطاقةُ صورةً لا يجدها من يفتح الإعلان.
mismatched, empty_mismatch = [], []
for item in page["items"]:
    with db_identity():
        full = read.detail(item["listing_id"])
    if full is None:
        continue
    if item["cover_photo"] != full["cover_photo"]:
        mismatched.append((item["reference"], item["cover_photo"], full["cover_photo"]))
    # ووجودُ الغلافِ هو وجودُ صورةٍ: غلافٌ على إعلانٍ بلا صور، أو صورٌ بلا
    # غلاف، كلاهما انحرافٌ بين الخطوتين.
    if bool(item["cover_photo"]) != bool(full["photos"]):
        empty_mismatch.append((item["reference"], item["cover_photo"], len(full["photos"])))
check("ولا يفترق غلافُ البطاقة عن غلاف الصفحة",
      not mismatched, f"مفترقة={mismatched[:3]}")
check("ووجودُ الغلافِ هو وجودُ صورة",
      not empty_mismatch, f"مفترقة={empty_mismatch[:3]}")

# **والفحصُ أعلاه عبثيٌّ على قاعدةٍ بلا صور**: بصفر صورةٍ يكون كلُّ غلافٍ
# `None` وكلُّ أولى صورةٍ `None`، فيمرّ المقارِنُ بلا أن يَعضّ. وهذا ما كان
# فعلاً قبل `db/fixtures/make_listing_photos.py`.
with_cover = [i for i in page["items"] if i["cover_photo"]]
check("وهو ليس عبثياً: في الصفحة إعلانٌ له غلافٌ فعلاً",
      bool(with_cover),
      "صفرُ أغلفة — شغّل db/fixtures/make_listing_photos.py")

check("وبلا صورةٍ يكون None لا سلسلةً فارغة",
      all(i["cover_photo"] is None or i["cover_photo"] for i in page["items"]),
      "سلسلةٌ فارغةٌ تُمرَّر إلى src فتطلب الصفحةَ نفسَها")

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
