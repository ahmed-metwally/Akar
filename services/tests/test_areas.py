"""شجرةُ مصر الإدارية: كاملةٌ، ومُتّسقةٌ، وعدُّها مُجمَّعٌ صعوداً.

المرجع: MELK-0031 (صفحةٌ لكل محافظةٍ ومركز · والقرى في الشجرة بلا صفحاتٍ بعد)
· MELK-0022 (الإسقاط المحلي لا الانضمام عبر الحدّ).

**والعدُّ المُجمَّعُ صعوداً هو مَربطُ الفرس**: إعلانٌ مُسجَّلٌ على قريةٍ يجب أن
يظهر في عدّ مركزها ومحافظته. ولولاه لكانت ٣٦٥ صفحةَ مركزٍ فارغةً والقرى
مملوءةً — والقرى لا صفحاتِ لها اليوم، فيبدو السوقُ خالياً وهو ليس كذلك.

يحتاج Postgres نافذاً بعد `db/apply.sh`.
"""
import os
import sys
import uuid
from pathlib import Path

import psycopg2

# **الأعدادُ الثلاثةُ في موضعٍ واحد.** مصدرُها `catalog/0012_admin_area_cod.sql`
# المُولَّدُ عن OCHA COD-AB (إصدار ٢٠٢٦/١٢/١٨). وتُفحَص بالضبط لا بالتقريب:
# بذرةٌ نصفُ مُطبَّقةٍ تمرّ صامتةً لو كان الفحصُ «أكثر من صفر»، ثم تظهر صفحاتُ
# مراكزَ ناقصة. وتغييرُ المصدر يُغيّر هذه الثلاثةَ وحدَها.
N_GOV, N_MARKAZ, N_VILLAGE = 27, 402, 5866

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


conn = owner_conn()
conn.autocommit = True

print("=== 1. الشجرةُ كاملة ===")
with conn.cursor() as c:
    c.execute("select level, count(*) from catalog.admin_area group by level order by level")
    counts = dict(c.fetchall())
check(f"{N_GOV} محافظة", counts.get(1) == N_GOV, f"got={counts.get(1)}")
check(f"{N_MARKAZ} مركزاً وقسماً", counts.get(2) == N_MARKAZ, f"got={counts.get(2)}")
check(f"{N_VILLAGE} قريةً وشياخة", counts.get(3) == N_VILLAGE, f"got={counts.get(3)}")

print("\n=== 2. كلُّ عقدةٍ تتبع أباً من مستوىً أعلى بواحد ===")
with conn.cursor() as c:
    c.execute(
        "select count(*) from catalog.admin_area a"
        " left join catalog.admin_area p on p.id = a.parent_id"
        " where (a.parent_id is null and a.level <> 1)"
        "    or (a.parent_id is not null and p.level <> a.level - 1)"
    )
    broken = c.fetchone()[0]
check("لا عقدةَ مستواها لا يتبع أباها", broken == 0, f"broken={broken}")

# **وكلُّ مركزٍ له محافظة.** مركزٌ يتيمٌ يُنتج مساراً بلا جذر — ولا تظهر صفحتُه
# أصلاً، ولا يقول شيءٌ لماذا.
with conn.cursor() as c:
    c.execute(
        "select count(*) from catalog.admin_area a"
        " join catalog.admin_area p on p.id = a.parent_id"
        " where a.level = 2 and p.level = 1"
    )
    with_gov = c.fetchone()[0]
check(f"{N_MARKAZ} مركزاً كلُّها لها أبٌ من المستوى 1", with_gov == N_MARKAZ, f"got={with_gov}")

print("\n=== 3. الـ slug فريدٌ داخل أبيه لا في الشجرة ===")
with conn.cursor() as c:
    c.execute(
        "select count(*) from (select coalesce(parent_id,'') p, slug, count(*) n"
        " from catalog.admin_area group by 1,2 having count(*) > 1) d"
    )
    dupes = c.fetchone()[0]
check("لا تكرارَ داخل الأب الواحد", dupes == 0, f"dupes={dupes}")

# **والتكرارُ عبر الشجرة مقبولٌ بل متوقَّع**: «الرياض» قريةٌ في أكثر من مركز،
# والمسارُ الكاملُ هو ما يفصلهما. وفرادةٌ عامةٌ كانت ستُجبرنا على لواحقَ قبيحة
# في آلاف الروابط. وهذا الفحصُ يُثبت أن القرارَ قائمٌ لا أنه سهو.
with conn.cursor() as c:
    c.execute("select count(*) from (select slug from catalog.admin_area"
              " group by slug having count(*) > 1) d")
    shared = c.fetchone()[0]
check("وتكرارُه عبر الشجرة قائمٌ بقصد", shared > 0, f"shared={shared}")

print("\n=== 4. المرجعُ لمالكه وحدَه، ولا يُكتب ===")


def _connect(role):
    conn = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=role,
        password=os.environ.get("SERVICE_DB_PASSWORD", ""),
        dbname=os.environ.get("DB_NAME", "akar"),
    )
    conn.autocommit = True
    return conn


# **مالكُ المخطط يقرأ.** والمعجمُ في `catalog` لأن العقارَ يشير إليه بمفتاح،
# وطبقةُ الإثراء التي تحتاج الاسمَ تعمل على هذا الاتصال أصلاً.
cat = _connect("akar_catalog")
with cat.cursor() as c:
    c.execute("select count(*) from catalog.admin_area")
    check("دورُ catalog يقرأ المرجع", c.fetchone()[0] == N_GOV + N_MARKAZ + N_VILLAGE)
    try:
        c.execute("insert into catalog.admin_area (id, level, name_ar, name_en, slug)"
                  " values ('XX99', 1, 'وهم', 'Fake', 'fake')")
        wrote = True
    except Exception:  # noqa: BLE001
        wrote = False
# ولا يكتب: شجرةُ مصر لا يغيّرها تطبيق، ومنحُ الكتابة يعني أن سكربتاً يستطيع
# أن يُنشئ «مركزاً» لا وجودَ له فتُفهرَس صفحتُه. والتصحيحُ صفٌّ في هجرة.
check("ولا يكتب فيه", not wrote)
cat.close()

# **وغيرُ مالكه ممنوع — وهذا الفحصُ هو الحدّ نفسُه.** كان المعجمُ في `public`
# فيقرؤه كلُّ دور؛ ونقلُه إلى مخطط مالكه يجعل ذلك المنحَ هو بعينه العبورَ الذي
# يمنعه MELK-0022. و`listings` لا يحتاجه: يحمل `area_id` و`area_path` إسقاطاً
# محلياً. فلو عاد المنحُ يوماً «ليَسهل استعلامٌ»، يُحمِّر هنا.
lst = _connect("akar_listings")
with lst.cursor() as c:
    try:
        c.execute("select count(*) from catalog.admin_area")
        crossed = True
    except Exception:  # noqa: BLE001
        crossed = False
check("ودورُ listings لا يصل إليه عبر الحدّ", not crossed)
lst.close()

print("\n=== 5. العدُّ مُجمَّعٌ صعوداً ===")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
sys.path.insert(0, str(ROOT / "catalog_listings"))
import django  # noqa: E402

django.setup()

from _shared.db_identity import db_identity  # noqa: E402
from catalog_listings.api import areas  # noqa: E402

SUF = uuid.uuid4().hex[:8]
ADMIN, OWNER = uuid.uuid4(), uuid.uuid4()
MARKAZ = "EG007014"          # مركز أبوكبير
with conn.cursor() as c:
    c.execute("select id from catalog.admin_area where parent_id = %s order by id limit 1",
              (MARKAZ,))
    VILLAGE = c.fetchone()[0]
    c.execute(
        "insert into identity.app_user (id, phone, given_name, father_name,"
        " grandfather_name, family_name, is_admin) values"
        " (%s,%s,'إدارة','أحمد','علي','متولي',true),"
        " (%s,%s,'مالك','أحمد','علي','متولي',false)",
        (str(ADMIN), f"+2019{SUF[:7]}", str(OWNER), f"+2021{SUF[:7]}"),
    )


def seed(area_id, path, price):
    with conn.cursor() as c:
        c.execute(
            "insert into catalog.property (owner_id, type, markaz, area_id, area_size,"
            " area_unit, location, approx_radius_m, attributes, public_listing_count,"
            " entered_by, entered_at, created_at)"
            " values (%s,'apartment','أبوكبير',%s,120,'sqm',"
            "  public.st_point(31.67,30.72)::public.geography,500,'{}'::jsonb,1,"
            "  %s, now(), now()) returning id",
            (str(OWNER), area_id, str(ADMIN)),
        )
        prop = c.fetchone()[0]
        c.execute(
            "insert into listings.listing (property_id, owner_id, purpose, price,"
            " status, seller_type, ownership_proven, markaz, property_type, area_id,"
            " area_path, area_size, area_unit, published_at, entered_by, entered_at,"
            " created_at) values (%s,%s,'sale',%s,'published','owner',true,'أبوكبير',"
            " 'apartment',%s,%s,120,'sqm',now(),%s, now(), now()) returning id",
            (str(prop), str(OWNER), price, area_id, path, str(ADMIN)),
        )
        return c.fetchone()[0]


with db_identity(str(ADMIN), "catalog_listings"):
    base = {n["id"]: n["listing_count"] for n in areas.with_listings()}

on_markaz = seed(MARKAZ, [MARKAZ, "EG007"], 1000000)
on_village = seed(VILLAGE, [VILLAGE, MARKAZ, "EG007"], 800000)

with db_identity(str(ADMIN), "catalog_listings"):
    after = {n["id"]: n["listing_count"] for n in areas.with_listings()}

gain = {k: after.get(k, 0) - base.get(k, 0) for k in set(base) | set(after)}
check("المركزُ كسب اثنين: واحدٌ عليه وواحدٌ على قريته",
      gain.get(MARKAZ) == 2, f"gain={gain.get(MARKAZ)}")
check("والمحافظةُ كسبت اثنين كذلك",
      gain.get("EG007") == 2, f"gain={gain.get('EG007')}")

# **ولا يُحسب مرتين في المستوى الواحد**: المسارُ يحمل من كل مستوىً عقدةً واحدة،
# فصفٌّ واحدٌ لا يُضاعِف عدَّ محافظته.
with db_identity(str(ADMIN), "catalog_listings"):
    governorates = [n for n in areas.with_listings(levels=[1])]
check("والمحافظةُ تظهر مرةً واحدة في المستوى الأول",
      len([g for g in governorates if g["id"] == "EG007"]) == 1,
      f"rows={len(governorates)}")

# **والعدُّ ملّاكٌ وحدَهم، كالخلاصة** (MELK-0012): وحداتُ المطوّرين فهرسٌ ثانٍ.
# وبغيره تقول صفحةُ المحافظة عدداً وتَعرض أقلَّ منه.
dev = seed(MARKAZ, [MARKAZ, "EG007"], 3000000)
with conn.cursor() as c:
    c.execute("update listings.listing set seller_type='developer' where id=%s", (str(dev),))
with db_identity(str(ADMIN), "catalog_listings"):
    owners_only = {n["id"]: n["listing_count"] for n in areas.with_listings()}
    devs_only = {n["id"]: n["listing_count"] for n in
                 areas.with_listings(seller_type="developer")}
check("وحدةُ المطوّر لا تدخل عدَّ الملّاك",
      owners_only.get(MARKAZ) == after.get(MARKAZ), f"{owners_only.get(MARKAZ)}")
check("وتظهر في فهرسها الثاني", devs_only.get(MARKAZ, 0) >= 1, f"{devs_only.get(MARKAZ)}")

print("\n=== 6. القرى في الشجرة، ولا صفحاتِ لها بعد ===")
with db_identity(str(ADMIN), "catalog_listings"):
    default_levels = {n["level"] for n in areas.with_listings()}
    asked_village = {n["id"] for n in areas.with_listings(levels=[3])}
check("الافتراضُ المحافظةُ والمركز وحدَهما", default_levels <= {1, 2},
      f"levels={default_levels}")
check("والقريةُ تُرجَع حين تُطلب صراحةً", VILLAGE in asked_village,
      f"got={len(asked_village)}")

with db_identity(str(ADMIN), "catalog_listings"):
    kids = areas.children("EG007014")
    kids_all = areas.children("EG007014", levels=[3])
check("وأبناءُ مركزٍ بالافتراض لا يحملون قرىً", kids == [], f"kids={len(kids)}")
check("ويحملونها حين تُطلب", len(kids_all) == 28, f"kids={len(kids_all)}")

print("\n=== 7. حلُّ المسار بالـ slug داخل الأب ===")
with db_identity(str(ADMIN), "catalog_listings"):
    node = areas.by_slug(["sharqia", "abu-kbeer"])
    missing = areas.by_slug(["sharkia", "la-wujuda-lah"])
check("sharqia/abu-kbeer يُحلّ إلى EG007014", node and node["id"] == "EG007014",
      f"node={node}")
check("ومسارٌ لا وجودَ له يُرجع None", missing is None)

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
