# -*- coding: utf-8 -*-
"""حدودُ مصر: الاشتقاقُ من الدبوس، وGeoJSON لخريطة الدخول.

المرجع: MELK-0040 (الشجرةُ الرسمية ومفتاحُها) · MELK-0044 (الإسنادُ شرطُ نشر)
· MELK-0045 (جاهزيةُ بيانات الحدود) · MELK-0022 (الإسقاط المحلي).

═══ بوّابتان لا واحدة ═══

**العمودان لا يُحمَّلان من مصدرٍ واحد، فلا تَحكمهما بوّابةٌ واحدة.**

| العمود | مَن يكتبه | متى يكون موجوداً |
|---|---|---|
| `geom_simple` — **للرسم** | هجراتُ `catalog/0014`–`0016` | **بعد `db/apply.sh`، أي في كل قاعدة** |
| `geom` — **للاشتقاق** | `db/reference/load_boundaries.py` وحدَه | بعد تشغيل المحمِّل على مصدرٍ خارجي |

**وكان هذا الملفُّ يَحكم الاثنين ببوّابةِ `geom`، فيخرج بعد §4 متى كانت فارغة.**
وكان صحيحاً يومَ كُتب: يومَها كانت الهندسةُ كلُّها خارجَ git. **ثم نزلت
`0014`–`0016`** فصار `geom_simple` في كل قاعدة، و**CI يُشغِّل `db/apply.sh` ولا
يُشغِّل المحمِّل** (لا مصدرَ GDB هناك) — فالنتيجة أن فحوصَ الرسم كلَّها، ومنها
**حمولةُ خريطة الدخول نفسِها**، تُتخطّى في كل تشغيلةٍ وتُعَدّ خضراء.

وهو من عائلةِ ما يسمّيه MELK-0045 §١: **فحصٌ يقرأ العمودَ الخطأ**. هناك يمرّ
دائماً وهنا يُتخطّى دائماً، **والأثرُ واحد: أخضرُ لا يحرس شيئاً**.

فصار لكلِّ عمودٍ بوّابتُه، **وكلُّ ما يُتخطّى يُسمّى في الرأس وفي الذيل** — كي لا
يُحسَب فحصُ بنيةٍ فحصَ بيانات، ولا يُظَنَّ المُتخطّى ناجحاً.
"""

import json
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


# ═══ البوّابتان ═══
WITH_GEOM = scalar("select count(*) from catalog.admin_area where geom is not null") or 0
WITH_SIMPLE = scalar("select count(*) from catalog.admin_area"
                     " where geom_simple is not null") or 0
skipped = []

print("\n=== الوضع ===")
print(f"  هندسةُ الرسم   `geom_simple` : {WITH_SIMPLE} عقدة"
      f" — {'فحوصُ الرسم تعمل' if WITH_SIMPLE else 'مُتخطّاة: شغِّل db/apply.sh'}")
print(f"  هندسةُ الاشتقاق `geom`        : {WITH_GEOM} عقدة"
      f" — {'فحوصُ الاشتقاق تعمل' if WITH_GEOM else 'مُتخطّاة: شغِّل db/reference/load_boundaries.py'}")
print()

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

# **والفهرسُ الجزئيُّ لا يُستعمَل إلا إن لزم شرطُه من شرط الاستعلام.** فهرسٌ
# بـ`where geom is not null` ودالّةٌ لا تُرشِّح على ذلك = فهرسٌ موجودٌ لا يُمَسّ،
# و`pg_indexes` تقول «موجود» في الحالتين. فالمقابلةُ هنا بين الشرطين لا بالوجود
# وحدَه — وهي تعمل على كل قاعدةٍ ولو كانت الأعمدةُ فارغة.
idx = scalar(
    "select pg_get_indexdef(i.indexrelid) from pg_index i"
    "  join pg_class c on c.oid = i.indexrelid"
    "  join pg_class t on t.oid = i.indrelid"
    "  join pg_namespace n on n.oid = t.relnamespace"
    " where n.nspname='catalog' and t.relname='admin_area'"
    "   and c.relname='admin_area_geom_idx'"
) or ""
low = idx.lower()
check("فهرسُ الاشتقاق GiST على `geom`", "using gist" in low and "(geom)" in low,
      f"def={idx!r}")
check("وشرطُه الجزئيُّ هو شرطُ الدالّة نفسُه",
      "geom is not null" in low and "geom is not null" in body,
      "فهرسٌ جزئيٌّ لا يلزمه شرطُ الاستعلام لا يُستعمَل أبداً")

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

# ══════════════════════════════════════════════════════════════════════
#  هندسةُ الرسم — بوّابتُها `geom_simple`، وهي موجودةٌ بعد `db/apply.sh`
# ══════════════════════════════════════════════════════════════════════
if not WITH_SIMPLE:
    skipped.append("فحوصُ الرسم (§5–§7) — `geom_simple` فارغ؛ شغِّل db/apply.sh")
else:
    print("\n=== 5. المُبسَّطُ موجودٌ على الطبقات الثلاث وصحيحٌ هندسياً ===")
    # الهجراتُ `0014`–`0016` تَفحص اكتمالَ طبقتها عند التطبيق وتسقط بصوت.
    # والفحصُ يُعاد هنا لأن **إعادةَ تحميلٍ جزئيةً بعدها لا تمرّ على تلك
    # الحراسة**: `load_boundaries.py` يكتب فوق ما أودعته، فلو سقط في منتصف
    # المستوى الثالث بقيت القاعدةُ ناقصةً ولا هجرةَ تُعاد لتقول ذلك.
    with connections["default"].cursor() as cur:
        cur.execute("select level, count(*) filter (where geom_simple is not null),"
                    "       count(*) from catalog.admin_area group by level order by level")
        per_level = {lvl: (have, total) for lvl, have, total in cur.fetchall()}
    for lvl, label in ((1, "محافظة"), (2, "مركزاً وقسماً"), (3, "قريةً وشياخة")):
        have, total = per_level.get(lvl, (0, 0))
        check(f"المستوى {lvl} — {total} {label} كلُّها لها حدٌّ للرسم",
              total > 0 and have == total, f"got={have}/{total}")

    invalid = scalar("select count(*) from catalog.admin_area"
                     " where geom_simple is not null and not public.st_isvalid(geom_simple)")
    check("لا مضلّعَ غيرَ صحيحٍ بعد التبسيط", invalid == 0, f"got={invalid}")

    print("\n=== 6. حمولةُ الخريطة محتمَلةٌ على شبكةٍ مصرية ===")
    govs = areas.shapes()
    size_kb = len(json.dumps(govs, ensure_ascii=False).encode()) / 1024
    check("المحافظاتُ السبعُ والعشرون في نداءٍ واحد", len(govs["features"]) == 27,
          f"got={len(govs['features'])}")
    check(f"وحجمُها دون ٣٠٠ ك.ب ({size_kb:.0f})", size_kb < 300)

    # **أبناءُ عقدةٍ في كلِّ نداءٍ لا الطبقةُ كلُّها**: مراكزُ مصر مجتمعةً ١٫٤
    # ميجابايت، ومراكزُ محافظةٍ عشراتُ الكيلوبايتات.
    sharqia = areas.shapes(parent_id="EG007")
    kb = len(json.dumps(sharqia, ensure_ascii=False).encode()) / 1024
    check(f"مراكزُ الشرقية دون ١٥٠ ك.ب ({kb:.0f})", kb < 150)

    # **وقرى المركز تُرسَم** — وهي علّةُ `0016` كلِّها: المسارُ الذي يصفه
    # `AreaShapesView` بنفسه (مصرُ ← المحافظةُ ← المركزُ ← القرية) كان ينقطع
    # عند المركز. ولا يُفحَص بالحجم: القرى تُطلَب مركزاً مركزاً.
    villages = areas.shapes(parent_id="EG007014", level=3)
    check("وقرى أبوكبير تُرسَم على صفحة مركزها",
          len(villages["features"]) > 0, f"got={len(villages['features'])}")

    print("\n=== 7. غيرُ القابل للاختيار لا يُرسَم ===")
    # «خارج الزمام» يبقى في الشجرة **ويستقبل الدبوس**، ولا يُرسَم خياراً.
    drawn = {f["properties"]["name_ar"] for f in areas.shapes(parent_id="EG018")["features"]}
    check("«خارج الزمام» خارجَ معالم الخريطة", "خارج الزمام" not in drawn,
          f"got={sorted(drawn)[:3]}")

# ══════════════════════════════════════════════════════════════════════
#  هندسةُ الاشتقاق — بوّابتُها `geom`، ويكتبها المحمِّلُ وحدَه
# ══════════════════════════════════════════════════════════════════════
if not WITH_GEOM:
    skipped.append("فحوصُ الاشتقاق (§8–§11) — `geom` فارغ؛ "
                   "شغِّل db/reference/load_boundaries.py")
else:
    print("\n=== 8. مواضعُ معروفةٌ تقع في الصحيح ===")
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

    print("\n=== 9. الأعمقُ يفوز، والصحراءُ تسقط على العقدة المتبقّية ===")
    deep = scalar("select level from catalog.admin_area"
                  " where id = catalog.area_at_point(30.0444, 31.2357)")
    check("ميدان التحرير يُرجع المستوى الثالث", deep == 3, f"got={deep}")

    # **قاعُ الدبوس أثرُ تبليطٍ لا قاعدةُ احتياط** (MELK-0044): «خارج الزمام»
    # مضلَّعٌ حقيقيٌّ في الغطاء، فالدبوسُ في الظهير الصحراوي يقع **داخله** ولا
    # يحتاج إلى استثناءٍ في الكود. **و«ليست فارغة» وحدَها لا تُثبت شيئاً**: عقدةٌ
    # قابلةٌ للاختيار تُرجَع هنا تعني أن مضلّعَ مركزٍ عامرٍ تمدّد على الصحراء —
    # وهو عطبُ تحميلٍ يمرّ خضراءَ تحت فحصٍ يسأل «هل رجع شيء». فالمفحوصُ **أيَّةُ**
    # عقدةٍ رجعت.
    with connections["default"].cursor() as cur:
        cur.execute(
            "select a.id, a.kind, a.selectable, a.level from catalog.admin_area a"
            " where a.id = catalog.area_at_point(27.0, 30.6)")
        got = cur.fetchall()
    row = got[0] if got else None
    check("ظهيرُ أسيوط الصحراوي يجد عقدةً", row is not None, "فارغٌ — فجوةٌ في الغطاء")
    if row:
        check(f"  وهي عقدةٌ لا تُعرَض خياراً ({row[0]} · {row[1]})",
              row[2] is False, f"selectable={row[2]} kind={row[1]!r}")

    # **ونقطةُ الفحص تُؤخَذ من البيانات لا تُخمَّن.** إحداثيةٌ مكتوبةٌ بيدٍ قد
    # تقع في الجارة فينجح الفحصُ أو يفشل لسببٍ غيرِ الذي كُتب له. و
    # `ST_PointOnSurface` تُعطي نقطةً **داخل** الشكل بالتعريف — فالمفحوصُ أن
    # الاشتقاق يُرجع صاحبةَ النقطة نفسَها.
    #
    # **وهي حارسُ ترتيب (lat, lon) كذلك**: `ST_Y` خطُّ العرض و`ST_X` خطُّ الطول،
    # وعكسُهما يضع كلَّ نقطةٍ في المحيط الهندي فترجع الدالةُ فارغاً — وهو العطبُ
    # الذي يحذّر منه تعليقُ `0013` بنصّه.
    with connections["default"].cursor() as cur:
        cur.execute(
            "select r.id, r.name_ar, p.name_ar,"
            "       public.st_y(public.st_pointonsurface(r.geom)),"
            "       public.st_x(public.st_pointonsurface(r.geom))"
            "  from catalog.admin_area r"
            "  join catalog.admin_area p on p.id = r.parent_id"
            " where r.level = 2 and r.kind = 'خارج الزمام' and r.geom is not null"
            " order by r.id limit 5")
        residuals = cur.fetchall()
    check("الشجرةُ تحمل عُقَدَ «خارج الزمام» بمضلّعاتها", len(residuals) > 0,
          "لا عقدةَ متبقّيةٍ لها هندسة — فلا قاعَ للدبوس أصلاً")
    for node_id, name, gov, lat, lon in residuals:
        with connections["default"].cursor() as cur:
            cur.execute(
                "select a.id, a.level, a.parent_id, a.selectable"
                "  from catalog.admin_area a"
                " where a.id = catalog.area_at_point(%s, %s)", [lat, lon])
            hit = cur.fetchall()
        if not hit:
            check(f"دبوسٌ داخل «خارج الزمام» {gov} يجد عقدةً", False,
                  "فارغٌ — والنقطةُ من داخل المضلّع نفسِه، فهذا عطبُ احتواءٍ لا بيانات")
            continue
        hit_id, hit_level, hit_parent, hit_selectable = hit[0]
        markaz = hit_id if hit_level == 2 else hit_parent
        check(f"دبوسٌ داخل «خارج الزمام» {gov} ← {name}", markaz == node_id,
              f"got={markaz} ({hit_id} · المستوى {hit_level}) بدل {node_id}")
        check("  ولا تُعرَض خياراً", hit_selectable is False,
              f"selectable={hit_selectable}")

    print("\n=== 10. مستوى المركز يُبلِّط المحافظةَ كاملةً — لا فجوة ===")
    # **هذه هي الخاصّيةُ التي يقوم عليها MELK-0044 كلُّه**: «فلا توجد حالةُ نقطةٍ
    # داخل مصر خارج كلِّ المضلّعات» — وعليها وحدَها يصحّ أن «خارج الزمام» قاعٌ
    # بالبناء لا بقاعدة احتياط. والبنودُ الثلاثةُ من MELK-0045 §١.

    # ١ · **الاكتمال — والعددُ يُقرأ من الشجرة لا يُكتَب رقماً**، فالشجرةُ تتغيّر
    # بتغيُّر COD-AB وقد تغيّرت مرةً فعلاً (MELK-0040). وما يستثنيه المحمِّل
    # (`adm1_pcode == 'XHT'`) **خارجُ الشجرة أصلاً**، فلا قائمةَ استثناءاتٍ
    # ثانيةً هنا تتباعد عن الأولى.
    with connections["default"].cursor() as cur:
        cur.execute("select count(*), count(geom),"
                    "       count(*) filter (where geom is not null"
                    "                          and not public.st_isvalid(geom))"
                    "  from catalog.admin_area where level = 2")
        total2, have2, invalid2 = cur.fetchall()[0]
    check(f"كلُّ مراكز الشجرة الـ{total2} لها حدٌّ بدقّة المصدر", have2 == total2,
          f"got={have2}/{total2}")
    # ٢ · **والصلاحيةُ الهندسية**: مضلَّعٌ يلتفّ على نفسه يجعل `ST_Intersects`
    # تُجيب بلا خطأ، فيُسنَد الإعلانُ إلى مركزٍ غيرِ الذي فيه.
    check("وكلُّها صالحةٌ هندسياً", invalid2 == 0, f"got={invalid2} غيرَ صالح")

    # ٣ · **والتغطيةُ تُقاس بعَرض الفجوة لا بمساحتها.** الفرقُ بين محافظةٍ
    # واتحادِ مراكزها لا يخلو أبداً: الحدُّ المشتركُ يترك شظايا. **وعتبةُ مساحةٍ
    # تخلط شظيةً لا تُسقط شيئاً بفجوةٍ تُسقط دبوساً** — فتُحمِّر الطقمَ بلا عطب
    # أو تمرّ على عطب.
    #
    # **والشظيةُ تفترق عن الفجوة بالعَرض لا بالحجم**: حاجزٌ سالبٌ بـ0.002 درجة
    # (نحو ٢٢٠ متراً) يُفني كلَّ ما هو أضيقُ من ذلك ويُبقي ما هو أوسع. ثم تُقاس
    # البقيّةُ **بأصغر مركزٍ في الشجرة نفسِها** لا برقمٍ مكتوب — فالفجوةُ التي
    # تَعني شيئاً هي التي تبلغ حجمَ مركزٍ كامل.
    #
    # **وقِيس الفارقُ قبل أن يُكتب الفحص**، على الحالة الأسوأ للشظايا: هندسةُ
    # الرسم المُودَعةُ في `0014`–`0016` منسوخةً في `geom` — وفيها بُسِّط المستوى
    # الأول بتفاوت 0.004 والثاني بـ0.005 **كلٌّ على حدة**، فحدُّ المحافظة لا
    # ينطبق على اتحاد مراكزها. **وحتى هناك**: أسوأُ شظيةٍ بعد الحاجز 8.2e-7
    # درجة²، وأصغرُ مركزٍ 5.2e-5 — **ثلاثةٌ وستون ضعفاً بينهما**. وبدقّة المصدر
    # تنطبق الحدودُ بالتعريف فتضيق الشظايا أكثر، **فالهامشُ يتّسع ولا يضيق**.
    #
    # **وشرطُ `parent_id` جزءٌ من الفحص لا تضييقٌ له**: مضلَّعٌ حُمِّل على عقدةٍ في
    # محافظةٍ أخرى يترك فجوةً هنا ويبدو سليماً في أيِّ فحصٍ عامٍّ على الطبقة.
    with connections["default"].cursor() as cur:
        cur.execute(
            "with floor as (select min(public.st_area(geom)) as a"
            "                 from catalog.admin_area where level = 2 and geom is not null),"
            "     gap as ("
            "  select g.name_ar,"
            "         public.st_area(public.st_buffer("
            "           public.st_difference(g.geom, k.u), -0.002)) as a"
            "    from catalog.admin_area g"
            "    join lateral (select public.st_union(c.geom) as u"
            "                    from catalog.admin_area c"
            "                   where c.level = 2 and c.parent_id = g.id"
            "                     and c.geom is not null) k on true"
            "   where g.level = 1 and g.geom is not null and k.u is not null)"
            " select gap.name_ar, gap.a, floor.a"
            "   from gap, floor where gap.a >= floor.a order by gap.a desc")
        gaps = cur.fetchall()
    check("لا فجوةَ في محافظةٍ تبلغ حجمَ مركزٍ كامل", not gaps,
          " · ".join(f"{g[0]}: {g[1]:.6f} درجة² (وأصغرُ مركزٍ {g[2]:.6f})"
                     for g in gaps[:5]))

    print("\n=== 11. المُبسَّطُ أصغرُ بمراتب، ولا فجواتِ تبسيط ===")
    ratio = scalar("select round(100.0*sum(length(geom_simple::text))/"
                   "             nullif(sum(length(geom::text)),0), 1)"
                   "  from catalog.admin_area where geom is not null")
    check("المُبسَّطُ دون ١٠٪ من الكامل", ratio is not None and ratio < 10, f"got={ratio}٪")

    # **التبسيطُ بالغطاء لا بالمضلّع**: لو بُسِّط كلُّ مضلّعٍ وحدَه لاختلف الحدُّ
    # المشتركُ بين جارين فظهرت فجواتٌ بيضاء. وفرقُ المساحةِ هو ما يكشفها.
    full = scalar("select public.st_area(public.st_union(geom))"
                  "  from catalog.admin_area where level=1")
    simp = scalar("select public.st_area(public.st_union(geom_simple))"
                  "  from catalog.admin_area where level=1")
    drift = abs(full - simp) / full * 100 if full else 100
    check("مساحةُ المحافظات مجتمعةً تكاد لا تتغيّر (لا فجوات)", drift < 0.05,
          f"انحراف {drift:.4f}٪")

    # **والفهرسُ مستعمَلٌ لا موجوداً فقط**: اشتقاقُ المنطقة استعلامُ احتواءٍ في
    # مسار النشر، ومسحٌ متتابعٌ عليه يُفكّك 171 ميجابايت من TOAST لكل دبوس.
    #
    # **والمفحوصُ نسخةٌ من جسم الدالّة لا الدالّةُ نفسُها**، لأن `explain` على
    # نداءِ دالّةٍ SQL لا يُظهر خطّتها الداخلية. و§1 هو ما يُثبت أن الجسمَ لم
    # يزل بهذا الشكل — فالفحصان معاً لا أحدُهما.
    with connections["default"].cursor() as cur:
        cur.execute(
            "explain select a.id from catalog.admin_area a"
            " where a.geom is not null"
            "   and public.st_intersects(a.geom,"
            "         public.st_setsrid(public.st_point(31.2357, 30.0444), 4326))"
            " order by a.level desc, a.id limit 1")
        plan = "\n".join(r[0] for r in cur.fetchall())
    check("خطّةُ الاشتقاق تمرّ على admin_area_geom_idx",
          "admin_area_geom_idx" in plan, "مسحٌ متتابع:\n" + plan)

print("\n" + "=" * 48)
for line in skipped:
    print(f"  SKIP  {line}")
print(f"نجح {ok} · فشل {fail}" + (f" · مُتخطّىً {len(skipped)} كتلة" if skipped else ""))
sys.exit(1 if fail else 0)
