# -*- coding: utf-8 -*-
"""حدودُ مصر: الاشتقاقُ من الدبوس، وGeoJSON للخريطة.

المرجع: MELK-0040 (الشجرةُ الرسمية ومفتاحُها) · MELK-0022 (الإسقاط المحلي).

**ويعمل في وضعين، ويقول أيَّهما.** المضلّعاتُ ليست في الهجرات (٧٫٢ مليون
نقطة) بل يملؤها `db/reference/load_boundaries.py` من مصدرٍ خارجي. فعلى قاعدةٍ
بلا هندسةٍ تُفحَص البنيةُ وحدَها — وجودُ الدالة، وسلامةُ المجموعة الفارغة —
وعلى قاعدةٍ محمَّلةٍ تُفحَص المواضعُ الحقيقية. **والوضعُ يُطبَع في الرأس** كي
لا يُحسَب فحصُ بنيةٍ فحصَ بيانات.
"""

import os
import sys
from pathlib import Path

import django

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "catalog_listings.config.settings")
django.setup()

from django.db import connections  # noqa: E402

from catalog_listings.api import areas  # noqa: E402

sys.path.insert(0, str(ROOT.parent / "db" / "reference"))

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def scalar(sql, *params):
    with connections["default"].cursor() as cur:
        cur.execute(sql, params or None)
        row = cur.fetchone()
        return row[0] if row else None


LOADED = scalar("select count(*) from catalog.admin_area where geom is not null") or 0
print(f"\n=== الوضع: {'هندسةٌ محمَّلة — تُفحَص المواضع' if LOADED else 'بلا هندسة — تُفحَص البنيةُ وحدَها'}"
      f" ({LOADED} عقدةً لها حدّ) ===\n")

print("=== 1. الدالةُ موجودةٌ ومقيَّدةٌ بالمخطط ===")
check("catalog.area_at_point موجودة",
      scalar("select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace"
             " where n.nspname='catalog' and p.proname='area_at_point'") == 1)

# **الدوالُّ الجغرافيةُ في `public`، ومسارُ بحثِ أدوار الخدمة لا يضمّه.** دالةٌ
# بلا تقييدٍ تمرّ في الهجرة — تُنشَأ بدور الهجرة — ثم تفشل في أول نداءٍ من
# الخدمة، بعد أن تكون الهجرةُ قالت «تمّ». وهذا ما وقع فعلاً وأُصلح.
body = scalar("select prosrc from pg_proc p join pg_namespace n on n.oid = p.pronamespace"
              " where n.nspname='catalog' and p.proname='area_at_point'") or ""
check("نداءاتُ PostGIS مقيَّدةٌ بـ public", "public.st_intersects" in body and
      "public.st_point" in body, "دالةٌ غيرُ مقيَّدةٍ تفشل بدور الخدمة لا بدور الهجرة")

print("\n=== 2. خارجَ البلاد تُرجع فارغاً ===")
check("وسط البحر المتوسط بلا عقدة", scalar("select catalog.area_at_point(33.5, 28.0)") is None)
check("جنوب السودان بلا عقدة", scalar("select catalog.area_at_point(10.0, 30.0)") is None)

print("\n=== 3. المجموعةُ الفارغةُ مجموعةٌ لا عدم ===")
# `jsonb_agg` على صفرِ صفوفٍ يُعطي `null` **داخل** الكائن، فلا يلتقطه
# `coalesce` خارجي ويصل إلى العميل `features: null` فينكسر عنده لا عندنا.
empty = areas.shapes(parent_id="EG999-لا-وجود-له")
check("عقدةٌ لا وجودَ لها ترجع FeatureCollection", empty.get("type") == "FeatureCollection")
check("و features قائمةٌ لا null", empty.get("features") == [], f"got={empty.get('features')!r}")

print("\n=== 4. اشتقاقُ المفتاح واحدٌ في المولِّد والمُحمِّل ===")
# لو افترقا لحُمِّلت الهندسةُ على عقدٍ خطأ بلا أيِّ خطأٍ ظاهر: دبوسٌ في
# الزقازيق يُرجع مركزاً آخر، ولا شيءَ ينكسر.
try:
    import build_admin_area as gen
    import load_boundaries as ldr
    same = all(gen.area_id(pc) == ldr.area_id(pc)
               for pc in ("EGY.007", "EGY.007.014", "EGY.007.014.001", "EGY.001.047"))
    check("build_admin_area.area_id == load_boundaries.area_id", same)
except ImportError as exc:  # pragma: no cover
    # **غيابُ `fiona` بيئةٌ لا عطب — إلا في CI.** الوحدتان تستوردانه، وهو يلزمه
    # GDAL يُبنى من المصدر على وِندوز، فـ`pip install fiona` يسقط على كل جهاز
    # تطويرٍ وِندوزيٍّ بلا عتادِ بناء. والـCI يُثبّت GDAL وGEOS في خطوةٍ مسمّاة،
    # فالغيابُ هناك عطبٌ حقيقيّ ويبقى فشلاً.
    #
    # **وفشلٌ لا يمكن لأحدٍ إخضاره على جهازه يُعلِّم قارئَه تجاهلَ الأحمر** — وهو
    # أغلى من الفحص نفسِه. فيُعلَن هنا ولا يُحسب، ويُحسب حيث يمكن إصلاحه.
    in_ci = bool(os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"))
    if in_ci:
        check("وحدتا المرجع تُستورَدان", False, str(exc))
    else:
        print(f"  SKIP  وحدتا المرجع تُستورَدان — {exc}")
        print("        (بيئةٌ محلية: fiona يلزمه GDAL. وفي CI يُحسب فشلاً.)")

if not LOADED:
    print(f"\nنجح {ok} · فشل {fail}  — **بنيةٌ فقط**؛ شغِّل "
          "db/reference/load_boundaries.py لفحص المواضع")
    sys.exit(1 if fail else 0)

print("\n=== 5. مواضعُ معروفةٌ تقع في الصحيح ===")
PLACES = [
    ("ميدان التحرير", 30.0444, 31.2357, "قصر النيل"),
    ("أبوكبير", 30.7306, 31.6714, "مركز أبوكبير"),
    ("خليج نعمة", 27.9158, 34.3300, "شرم الشيخ أول"),
    ("الأقصر", 25.6872, 32.6396, None),
]
for label, lat, lon, expect_parent in PLACES:
    node = scalar("select catalog.area_at_point(%s, %s)", lat, lon)
    parent = scalar(
        "select p.name_ar from catalog.admin_area a"
        " join catalog.admin_area p on p.id = a.parent_id where a.id = %s", node
    ) if node else None
    if expect_parent is None:
        check(f"{label} يقع داخل عقدة", node is not None, f"got={node}")
    else:
        check(f"{label} ← {expect_parent}", parent == expect_parent,
              f"got={parent!r} على العقدة {node}")

print("\n=== 6. الأعمقُ يفوز، والصحراءُ تسقط على ما فوقها ===")
deep = scalar("select level from catalog.admin_area"
              " where id = catalog.area_at_point(30.0444, 31.2357)")
check("ميدان التحرير يُرجع المستوى الثالث", deep == 3, f"got={deep}")

print("\n=== 7. المُبسَّطُ صحيحٌ وأصغرُ بمراتب ===")
invalid = scalar("select count(*) from catalog.admin_area"
                 " where geom_simple is not null and not public.st_isvalid(geom_simple)")
check("لا مضلّعَ غيرَ صحيحٍ بعد التبسيط", invalid == 0, f"got={invalid}")
ratio = scalar("select round(100.0*sum(length(geom_simple::text))/"
               "             nullif(sum(length(geom::text)),0), 1)"
               "  from catalog.admin_area where geom is not null")
check("المُبسَّطُ دون ١٠٪ من الكامل", ratio is not None and ratio < 10, f"got={ratio}٪")

# **التبسيطُ بالغطاء لا بالمضلّع**: لو بُسِّط كلُّ مضلّعٍ وحدَه لاختلف الحدُّ
# المشتركُ بين جارين فظهرت فجواتٌ بيضاء. وفرقُ المساحةِ هو ما يكشفها.
full = scalar("select public.st_area(public.st_union(geom)) from catalog.admin_area where level=1")
simp = scalar("select public.st_area(public.st_union(geom_simple)) from catalog.admin_area where level=1")
drift = abs(full - simp) / full * 100 if full else 100
check("مساحةُ المحافظات مجتمعةً تكاد لا تتغيّر (لا فجوات)", drift < 0.05,
      f"انحراف {drift:.4f}٪")

print("\n=== 8. حمولةُ الخريطة محتمَلةٌ على شبكةٍ مصرية ===")
import json  # noqa: E402

govs = areas.shapes()
size_kb = len(json.dumps(govs, ensure_ascii=False).encode()) / 1024
check(f"المحافظاتُ السبعُ والعشرون في نداءٍ واحد", len(govs["features"]) == 27,
      f"got={len(govs['features'])}")
check(f"وحجمُها دون ٣٠٠ ك.ب ({size_kb:.0f})", size_kb < 300)

# **أبناءُ عقدةٍ في كلِّ نداءٍ لا الطبقةُ كلُّها**: مراكزُ مصر مجتمعةً ١٫٤
# ميجابايت، ومراكزُ محافظةٍ عشراتُ الكيلوبايتات.
sharqia = areas.shapes(parent_id="EG007")
kb = len(json.dumps(sharqia, ensure_ascii=False).encode()) / 1024
check(f"مراكزُ الشرقية دون ١٥٠ ك.ب ({kb:.0f})", kb < 150)

print("\n=== 9. غيرُ القابل للاختيار لا يُرسَم ===")
# «خارج الزمام» يبقى في الشجرة وقاعاً للدبوس، ولا يُرسَم خياراً على الخريطة.
drawn = {f["properties"]["name_ar"] for f in areas.shapes(parent_id="EG018")["features"]}
check("«خارج الزمام» خارجَ معالم الخريطة", "خارج الزمام" not in drawn,
      f"got={sorted(drawn)[:3]}")
# ومع ذلك يستقبل الدبوس: نقطةٌ في ظهير أسيوط الصحراوي تُرجع عقدةً لا فارغاً.
check("ودبوسُ الصحراء يجد عقدةً مع ذلك",
      scalar("select catalog.area_at_point(27.0, 30.6)") is not None)

print(f"\nنجح {ok} · فشل {fail}")
sys.exit(1 if fail else 0)
