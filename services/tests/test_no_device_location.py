"""لا إحداثيةَ جهازٍ محفوظة، ولا تتبُّعَ موقعٍ لحظيّ.

المرجع: تذكرة #234 · `docs/CONSISTENCY-REVIEW.md` §القسم الثاني البند ١٣.

**وهذا حارسُ ما بقي نافذاً من ذلك البند، لا حارسُ ما نسخه MELK-0050.** شطرُه
الثاني — «والموقعُ الدقيق للعقار مفصولٌ عمّا يُعرض» — **منسوخ**: الموضعُ الدقيق
هو ما يُعرض الآن بقرار مالك المنتج، منفَّذاً في `catalog/0017_exact_location.sql`.
**فاختبارٌ يمنع الإحداثيةَ الدقيقة من الإسقاطات كان سيُلغي ذلك القرار باختبار** —
وهو ما حذّرت منه التذكرةُ نصّاً. والباقي نافذٌ: **إحداثيةُ العقار مكانٌ، وإحداثيةُ
الجهاز شخص.** هذا الملفُّ يحرس الثاني.

**وطريقتُه جردٌ مغلقٌ لا بحثٌ عن أسماءٍ مشبوهة**: كلُّ عمودِ إحداثياتٍ في القاعدة
يُقابَل بقائمةٍ مكتوبةٍ هنا، **فعمودٌ جديدٌ خارجها يُحمِّر وإن كان اسمُه بريئاً**.
وبحثُ الأسماء وحدَه يمرّ على `visitor_point` ويسقط على `pin`.

**والحارسُ يحرس نفسَه أولاً**: يتأكد أن كلَّ عمودٍ في الجرد موجودٌ فعلاً — فاستعلامٌ
مكسورٌ يُرجع صفراً ويمرّ صامتاً، وهو بعينه عطبُ «الفحصُ يسأل النسخةَ الدخيلة».

يحتاج Postgres نافذاً بعد `db/apply.sh`.
"""
import os
import sys
from pathlib import Path

import psycopg2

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


owner = psycopg2.connect(
    host=os.environ.get("DB_HOST", "localhost"),
    port=os.environ.get("DB_PORT", "5433"),
    user="postgres",
    password=os.environ.get("POSTGRES_PASSWORD", ""),
    dbname=os.environ.get("DB_NAME", "akar"),
)
owner.autocommit = True


def q(sql, args=None):
    with owner.cursor() as c:
        c.execute(sql, args)
        return c.fetchall()


# ═══════════ الجرد ═══════════
#
# كلُّها **مكانٌ لا شخص**: موضعُ عقارٍ أو مبنىً أو حدُّ منطقةٍ إدارية.
PLACES = {
    ("catalog", "property", "location"): "الدبّوسُ الدقيق للعقار (MELK-0050)",
    ("catalog", "property", "approx_center"): "مركزُ الدائرة القديم — نسخه MELK-0050 ولم يُسقَط",
    ("catalog", "admin_area", "geom"): "حدُّ المنطقة الإدارية",
    ("catalog", "admin_area", "geom_simple"): "الحدُّ المبسَّط للعرض",
    ("catalog", "building", "pin"): "دبّوسُ المبنى (MELK-0047)",
}

# **والوحيدُ الذي مصدرُه جهاز**: موضعُ التقاط الصورة. لا يكتبه شيءٌ في المستودع
# (فُحِص: `captured_at_location` لا يرد إلا في تعريف الجدول)، **والحارسُ يُبقيه
# فارغاً ويُحمِّر أولَ كتابةٍ فيه**. وإسقاطُ العمود قرارٌ لم يُتَّخذ في #234.
DEVICE_ORIGIN = ("listings", "listing_photo", "captured_at_location")

COORD_COLUMNS = """
  select n.nspname, c.relname, a.attname
  from pg_attribute a
  join pg_class c on c.oid = a.attrelid
  join pg_namespace n on n.oid = c.relnamespace
  join pg_type t on t.oid = a.atttypid
  where a.attnum > 0 and not a.attisdropped
    and c.relkind in ('r', 'p', 'v', 'm')
    and t.typname in ('geography', 'geometry')
    and n.nspname not in ('pg_catalog', 'information_schema', 'topology', 'tiger')
    and n.nspname not like 'pg\\_%'
"""

found = {tuple(r) for r in q(COORD_COLUMNS)}

# ١ · الحارسُ يحرس نفسَه: كلُّ ما في الجرد موجودٌ فعلاً
for col, why in PLACES.items():
    check(f"عمودٌ في الجرد موجودٌ فعلاً: {'.'.join(col)} — {why}", col in found)
check(
    f"عمودُ إحداثيةِ الجهاز موجودٌ كما يصفه الجرد: {'.'.join(DEVICE_ORIGIN)}",
    DEVICE_ORIGIN in found,
)

# ٢ · ولا عمودَ إحداثياتٍ خارج الجرد
extra = sorted(found - set(PLACES) - {DEVICE_ORIGIN})
check(
    "لا عمودَ إحداثياتٍ خارج الجرد المكتوب",
    not extra,
    f"دخيل: {extra} — إن كان مكاناً فأضفه إلى PLACES بسببه، وإن كان مصدرُه جهازاً فهو خرقُ البند ١٣",
)

# ٣ · وإحداثيةُ الجهاز تبقى فارغة
if DEVICE_ORIGIN in found:
    n = q(
        'select count(*) from listings.listing_photo where captured_at_location is not null'
    )[0][0]
    check(
        "لا صفَّ واحدٌ يحمل إحداثيةَ التقاطٍ من جهاز",
        n == 0,
        f"{n} صفّاً — البندُ ١٣ يقول «لا حفظَ إحداثيةِ جهاز»",
    )

# ٤ · ولا إحداثيةَ رقميةٌ على جدولِ شخصٍ أو زائرٍ أو جهاز
#
# `admin_area.lat/lon` مركزُ منطقةٍ إدارية، وهو مكانٌ لا شخص. وما عداه يُحمَّر.
NUMERIC_OK = {("catalog", "admin_area", "lat"), ("catalog", "admin_area", "lon")}
numeric = {
    tuple(r)
    for r in q(
        """
  select n.nspname, c.relname, a.attname
  from pg_attribute a
  join pg_class c on c.oid = a.attrelid
  join pg_namespace n on n.oid = c.relnamespace
  where a.attnum > 0 and not a.attisdropped and c.relkind in ('r', 'p', 'v', 'm')
    and n.nspname not in ('pg_catalog', 'information_schema', 'topology', 'tiger')
    and n.nspname not like 'pg\\_%'
    and (a.attname in ('lat', 'lon', 'latitude', 'longitude')
         or a.attname like '%\\_lat' or a.attname like '%\\_lon')
"""
    )
}
check(
    "لا إحداثيةَ رقميةٍ خارج مراكز المناطق الإدارية",
    not (numeric - NUMERIC_OK),
    f"دخيل: {sorted(numeric - NUMERIC_OK)}",
)

# ٥ · ولا عمودَ يصف موضعاً جارياً — وهو شكلُ التتبُّع اللحظي في مخطط
#
# **و`last_seen_at` ليس منه، وقد أطلق هذا الفحصُ إنذاراً كاذباً عليه أولَ تشغيل**:
# `identity.device_binding.last_seen_at` و`analytics.visitor.last_seen_at` طابعان
# زمنيّان يقولان **متى** لا **أين**. والنمطُ ضُيِّق إلى ما يحمل موضعاً باسمه،
# فحارسٌ يُحمِّر على الصواب يُدرَّب الناسُ على تجاهله.
live = q(
    """
  select n.nspname || '.' || c.relname || '.' || a.attname
  from pg_attribute a
  join pg_class c on c.oid = a.attrelid
  join pg_namespace n on n.oid = c.relnamespace
  where a.attnum > 0 and not a.attisdropped and c.relkind in ('r', 'p', 'v', 'm')
    and n.nspname not in ('pg_catalog', 'information_schema', 'topology', 'tiger')
    and n.nspname not like 'pg\\_%'
    and (a.attname like 'last\\_%location%' or a.attname like 'current\\_location%'
         or a.attname like 'device\\_location%' or a.attname like '%\\_track%')
    -- **وتُستثنى علاقاتُ الامتدادات**: `geography_columns` و`geometry_columns`
    -- منظورا PostGIS نفسِه، ولا يملكهما المستودع. وهو نفسُ استثناء فاحص
    -- الحدود في `db/migrations/0006`.
    and not exists (
      select 1 from pg_depend dep
      where dep.objid = c.oid and dep.deptype = 'e')
"""
)
check("لا عمودَ موضعٍ جارٍ ولا تتبُّعٍ لحظيّ", not live, f"دخيل: {[r[0] for r in live]}")

# ٦ · وقياسُ الزيارات يحفظ رمزَ منطقةٍ لا نقطة
an = sorted(c for c in found if c[0] == "analytics")
check("مخططُ analytics بلا عمودِ إحداثياتٍ واحد", not an, f"دخيل: {an}")

print(f"\n{ok} PASS · {fail} FAIL")
sys.exit(1 if fail else 0)
