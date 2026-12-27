"""كيانُ المبنى، وربطُ العقار به — #34.

**وبغير المبنى لا توجد الشاشةُ التي يقع فيها فعلُ إزالة التكرار** — وهو الأصلُ
البيانيُّ الأول (MELK-0015 §2). فهذه الحالاتُ تحرس الثلاثة التي تجعل الشاشةَ
ممكنة: أن يُوجَد المبنى من دبوسٍ قريب، وأن تُعرض عقاراتُه، وألّا يُقبل عقارٌ
مكرَّرٌ تامّ.

**والقرارُ المفتوح محسومٌ في `0007` ومُختبَرٌ هنا**: المدموجُ يبقى ولا يُحذف،
ولا دمجَ آليّ، والتفرُّدُ جزئيٌّ بقصد.

يحتاج Postgres نافذاً بعد `db/apply.sh`.
"""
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


def mig():
    c = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        dbname=os.environ.get("DB_NAME", "akar"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get(
            "MIGRATION_DB_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "")
        ),
    )
    c.autocommit = True
    return c


conn = mig()
SUF = uuid.uuid4().hex[:8]
OWNER, OTHER = uuid.uuid4(), uuid.uuid4()
B_NILE, B_FAR, B_MERGED = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()

# دبوسُ «برج النيل» في الزقازيق، وآخرُ على بُعد ~2 كم، وثالثٌ ملاصقٌ (~25 م).
PIN = (31.5020, 30.5870)
PIN_NEAR = (31.5022, 30.5872)
PIN_FAR = (31.5230, 30.5870)

with conn.cursor() as c:
    c.execute(
        "insert into identity.app_user (id, phone, given_name, father_name,"
        " grandfather_name, family_name) values"
        " (%s,%s,'مالك','أحمد','علي','متولي'),(%s,%s,'آخر','سعيد','فهمي','رزق')",
        (str(OWNER), f"+2018{SUF[:7]}", str(OTHER), f"+2019{SUF[:7]}"),
    )
    for bid, addr, pin in ((B_NILE, "برج النيل", PIN),
                           (B_FAR, "عمارة ٧ شارع الجلاء", PIN_FAR),
                           (B_MERGED, "برج النيل - مكرَّر", PIN_NEAR)):
        c.execute(
            "insert into catalog.building (id, markaz, address_text, pin, created_by)"
            " values (%s,'الزقازيق',%s, st_point(%s,%s)::geography, %s)",
            (str(bid), addr, pin[0], pin[1], str(OWNER)),
        )


def add_property(building=None, floor=None, unit=None, owner=OWNER):
    pid = uuid.uuid4()
    with conn.cursor() as c:
        try:
            # و`area_id` عقدةٌ حقيقيةٌ من الشجرة لا نصٌّ حر (MELK-0031): صار
            # إلزامياً بـMELK-0044. و`EG007003` هي الزقازيق.
            c.execute(
                "insert into catalog.property (id, owner_id, type, markaz, area_id,"
                " area_size, area_unit, location, approx_radius_m, attributes,"
                " public_listing_count, building_id, floor_number, unit_number)"
                " values (%s,%s,'apartment','الزقازيق','EG007003',120,'sqm',"
                " st_point(%s,%s)::geography, 500, '{}'::jsonb, 0, %s,%s,%s)",
                (str(pid), str(owner), PIN[0], PIN[1],
                 str(building) if building else None, floor, unit),
            )
            return True, str(pid)
        except psycopg2.Error as e:
            conn.rollback()
            return False, str(e).strip().splitlines()[0]


print("\n=== 1. التفرُّد جزئيٌّ — يمنع التكرار التامَّ ولا يمنع الصواب ===")

ok1, p1 = add_property(B_NILE, 4, "12")
check("عقارٌ بالمبنى والطابق والوحدة يُقبل", ok1, p1)

ok2, msg = add_property(B_NILE, 4, "12")
check("وتكرارُه التامُّ مرفوض", not ok2, f"قُبل: {msg}")

ok3, _ = add_property(B_NILE, 4, "13")
check("ووحدةٌ أخرى في نفس الطابق تُقبل", ok3)

ok4, _ = add_property(B_NILE, 5, "12")
check("ونفسُ الوحدة في طابقٍ آخر تُقبل", ok4)

# **وجزئيٌّ بقصد**: عقارٌ ينقصه أحدُ الثلاثة ليس مكرَّراً بالضرورة.
for label, args in (("بلا رقمِ وحدة", (B_NILE, 4, None)),
                    ("بلا طابق", (B_NILE, None, "12")),
                    ("بلا مبنى — فيلّا أو أرض", (None, 4, "12"))):
    a, _ = add_property(*args)
    b, _ = add_property(*args)
    check(f"و«{label}» يُقبل مرتين — القيدُ صامتٌ عنه", a and b)

print("\n=== 2. والمبنى يُوجَد من دبوسٍ قريب ===")

with conn.cursor() as c:
    c.execute(
        "select id, address_text,"
        "       round(st_distance(pin, st_point(%s,%s)::geography)::numeric, 1) as m"
        "  from catalog.building"
        " where st_dwithin(pin, st_point(%s,%s)::geography, 100)"
        " order by pin <-> st_point(%s,%s)::geography",
        (PIN[0], PIN[1], PIN[0], PIN[1], PIN[0], PIN[1]),
    )
    near = c.fetchall()
ids = [str(r[0]) for r in near]
check("دبوسٌ على ~25م يُرجع المبنيين المتلاصقين",
      set(ids) == {str(B_NILE), str(B_MERGED)}, str([(r[1], float(r[2])) for r in near]))
check("ولا يُرجع البعيدَ على ~2كم", str(B_FAR) not in ids)

print("\n=== 3. والمنصةُ تمنع التكرارَ قبل أن يُولَد ===")

# **هنا يقع منعُ التكرار**، لا في مهمةٍ بعدية. والمُعلِن لا يُسأل ولا ينتظر.
def find_or_create(name, lon, lat, markaz="الزقازيق", actor=OWNER):
    with conn.cursor() as c:
        c.execute("select set_config('app.user_id',%s,false)", (str(actor),))
        c.execute("select catalog.find_or_create_building(%s,%s,%s,%s)",
                  (markaz, name, lon, lat))
        return str(c.fetchone()[0])


before = find_or_create("برج النيل", *PIN)
check("اسمٌ ودبوسٌ مطابقان ⇒ يُستعمل القائمُ ولا يُنشأ جديد",
      before == str(B_NILE), f"{before} ≠ {B_NILE}")

# والتطبيعُ فوق العربي: البادئةُ نوعٌ لا اسم.
for variant in ("النيل", "عمارة النيل", "بُرجُ  النِّيل", "برج النيل "):
    got = find_or_create(variant, *PIN_NEAR)
    check(f"و«{variant}» يُطابِق نفسَ المبنى", got == str(B_NILE), got)

# **والاسمُ والقربُ معاً، لا أحدُهما.**
far_same_name = find_or_create("برج النيل", *PIN_FAR)
check("واسمٌ مطابقٌ على ~2كم ⇒ مبنىً جديد — القربُ شرطٌ لا زينة",
      far_same_name != str(B_NILE), far_same_name)

other_name_near = find_or_create("برج الشروق", *PIN_NEAR)
check("ودبوسٌ ملاصقٌ باسمٍ آخر ⇒ مبنىً جديد — فبرجان متلاصقان لا يُجمعان",
      other_name_near not in (str(B_NILE), far_same_name), other_name_near)

with conn.cursor() as c:
    c.execute("select value from catalog.setting where key='building_match_radius_m'")
    check("ونصفُ القطر قيمةٌ مضبوطةٌ لا ثابتٌ في الكود", c.fetchone()[0] == "60")

print("\n=== 4. وما يفلت تدمجه المنصةُ آلياً — بلا تحريكِ عقارِ أحد ===")

# مكرَّرٌ يفلت: اسمٌ لا يجمعه التطبيع، ثم يُصحَّح فيصير مطابقاً.
ESCAPED = uuid.uuid4()
with conn.cursor() as c:
    c.execute(
        "insert into catalog.building (id, markaz, address_text, pin, created_by)"
        " values (%s,'الزقازيق','النيل',st_point(%s,%s)::geography,%s)",
        (str(ESCAPED), PIN_NEAR[0], PIN_NEAR[1], str(OWNER)),
    )
ok_, p_on_dup = add_property(ESCAPED, 2, "3")
check("عقارٌ أُدخل على المكرَّر", ok_, p_on_dup)

with conn.cursor() as c:
    c.execute("select merged, survivor from catalog.merge_duplicate_buildings()")
    merged = {str(dup): str(keep) for dup, keep in c.fetchall()}
check("المهمةُ دمجت المكرَّر", str(ESCAPED) in merged, str(merged)[:120])
check("والباقي هو الأقدمُ إنشاءً", merged.get(str(ESCAPED)) == str(B_NILE),
      str(merged.get(str(ESCAPED))))

with conn.cursor() as c:
    c.execute("select merged_by, merged_by_system from catalog.building where id=%s",
              (str(ESCAPED),))
    by, by_system = c.fetchone()
    check("ومَن دمج مكتوبٌ: المنصةُ لا إنسان — ولا صفَّ مستخدمٍ وهميٍّ يُخترع",
          by is None and by_system is True, f"{by} · {by_system}")

    # **وهذا هو ما يجعل الآليَّ مقبولاً**: لا صفَّ عقارٍ واحدٍ تحرّك.
    c.execute("select building_id from catalog.property where id=%s", (p_on_dup,))
    check("ولم يتحرّك صفُّ العقار — ما زال يشير إلى المبنى الذي أُنشئ عليه",
          str(c.fetchone()[0]) == str(ESCAPED))

    c.execute("select catalog.building_canonical(%s)", (str(ESCAPED),))
    check("والقراءةُ تتبع الدمجَ إلى الباقي", str(c.fetchone()[0]) == str(B_NILE))

    # **والنقضُ `update` واحدة**، لا استعادةُ حالة.
    c.execute("update catalog.building set merged_into=null, merged_at=null,"
              " merged_by=null, merged_by_system=false where id=%s", (str(ESCAPED),))
    c.execute("select catalog.building_canonical(%s)", (str(ESCAPED),))
    check("ونقضُ الدمج سطرٌ واحد، والعقارُ حيث كان",
          str(c.fetchone()[0]) == str(ESCAPED))
    c.execute("select catalog.merge_duplicate_buildings()")  # يُعاد الدمج

    # ولا تُدمج المهمةُ ما ليس مكرَّراً.
    c.execute("select merged_into from catalog.building where id=%s", (str(B_FAR),))
    check("ولا تمسّ المهمةُ مبنىً ليس له مكرَّر", c.fetchone()[0] is None)

print("\n=== 5. ولا حذفَ — فالنقضُ يبقى ممكناً ===")

with conn.cursor() as c:
    c.execute("select has_table_privilege('akar_catalog','catalog.building','delete')")
    check("لا صلاحيةَ حذفٍ لدور الخدمة", c.fetchone()[0] is False)

    try:
        c.execute("update catalog.building set merged_into = %s where id = %s",
                  (str(B_NILE), str(B_MERGED)))
        half = True
    except psycopg2.Error:
        conn.rollback()
        half = False
    check("ونصفُ دمجٍ مرفوض — إمّا بأطرافه الثلاثة أو لم يقع", not half)

    try:
        c.execute("update catalog.building set merged_into=id, merged_at=now(),"
                  " merged_by=%s where id=%s", (str(OWNER), str(B_FAR)))
        self_merge = True
    except psycopg2.Error:
        conn.rollback()
        self_merge = False
    check("ولا يُدمج المبنى في نفسه", not self_merge)

print("\n=== 6. وعقاراتُ المبنى تُعرض من حدّ القراءة ===")

with db_identity(user_id=str(OWNER)):
    body = read.properties_in_building(str(B_NILE))
got = {i["property_id"] for i in body["items"]}
check("يرجع عقارات هذا المبنى وحدَها",
      p1 in got and len(got) >= 4, f"{len(got)} عقاراً")
with db_identity(user_id=str(OWNER)):
    far = read.properties_in_building(str(B_FAR))
check("ولا يرجع عقارات مبنىً آخر", far["items"] == [], str(far["items"])[:80])

# **ولا يحمل الردُّ تصنيفَ ثقةٍ ولا مصدرَ معلومة** (MELK-0019).
import json as _json  # noqa: E402

flat = _json.dumps(body, ensure_ascii=False, default=str)
check("ولا تصنيفَ ثقةٍ في الرد",
      not any(w in flat for w in ("verif", "trust", "موثق", "تحقق")), flat[:120])

print("\n=== 7. والفهرسُ المكانيُّ — قياسٌ لا ادّعاء (#117) ===")

svc = psycopg2.connect(
    host=os.environ.get("DB_HOST", "localhost"), port=os.environ.get("DB_PORT", "5433"),
    dbname=os.environ.get("DB_NAME", "akar"), user="akar_catalog",
    password=os.environ.get("SERVICE_DB_PASSWORD", ""),
)
svc.autocommit = True
plans = {}
for label, cur in (("المالك (postgres)", conn), ("دور الخدمة تحت RLS", svc)):
    with cur.cursor() as c:
        if label.startswith("دور"):
            c.execute("select set_config('app.user_id',%s,false)", (str(OWNER),))
        c.execute(
            "explain (costs off) select id from catalog.building"
            " where st_dwithin(pin, st_point(%s,%s)::geography, 100)",
            (PIN[0], PIN[1]),
        )
        plans[label] = " ".join(r[0] for r in c.fetchall())

for label, plan in plans.items():
    uses = "Index" in plan or "Bitmap" in plan
    print(f"    {label}: {'فهرس' if uses else 'مسحٌ كامل'} — {plan[:70]}")

check("الفهرسُ يُستعمل لمالك الجدول على الأقل", "Index" in plans["المالك (postgres)"]
      or "Bitmap" in plans["المالك (postgres)"], plans["المالك (postgres)"][:90])
# **ولا تأكيدَ على دور الخدمة**: #117 قياسٌ قائمٌ بأن المسندَ المكانيَّ تحت RLS
# قد لا يصل إلى الفهرس. فيُطبع ما وُجد ولا يُدَّعى ما لم يُقَس.

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
