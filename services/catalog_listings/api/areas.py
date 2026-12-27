"""شجرةُ مصر الإدارية: قراءتُها، والعُقَدُ التي تحمل إعلاناتٍ منشورة.

**مرجعٌ مشتركٌ مقروء، لا جدولُ خدمة.** `catalog.admin_area` لا تملكها خدمة،
وتقرؤها `catalog` و`listings` و`discovery`. ووضعُها في مخططِ إحداها هو الذي
كان سيُنشئ العبورَ الذي يمنعه MELK-0022 — فاستُثنيت بالاسم في
`0006_service_boundary_check.sql`، قراءةً وحدَها.

**والعدُّ يقع داخل `listings` وحدَها.** «كم إعلاناً في قرية القراموص» تجميعٌ
على `listings.listing.area_path`، ثم تُثرى العقدُ بأسمائها من المرجع. ولو كان
العكسَ — نقرأ الشجرةَ ثم نسأل عن كل عقدة — لصارت صفحةُ محافظةٍ واحدة ٥٣١
استعلاماً.
"""

import json

from django.db import connections

PUBLISHED = "published"

# عمقُ الشجرة اليوم ثلاثةٌ، ويقبل الجدولُ أربعة (التوابعُ والعزب — MELK-0031).
LEVEL_NAME = {1: "محافظة", 2: "مركز", 3: "قرية", 4: "تابع"}

# **المستوياتُ التي تُبنى لها صفحاتٌ اليوم: المحافظةُ والمركز** (قرارُ مالك
# المنتج، 16 ديسمبر 2026). والقرى في الشجرة وقابلةٌ للتصفُّح، ولا صفحاتِ لها
# ولا فهرسة في هذه الجولة.
#
# **ومُعامِلٌ لا ثابتٌ مُثبَّت**: حين تُفتح القرى يتغيّر مُعامِلٌ في النداء، لا
# شكلُ العقد ولا جسمُ الجواب. وثابتٌ مكتوبٌ في الدالّة كان سيعني هجرةَ عقدٍ
# لأجل قرارِ منتجٍ لا علاقةَ له بالشكل.
PAGE_LEVELS = (1, 2)


def _rows(cursor):
    columns = [c.name for c in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def node(area_id):
    """عقدةٌ واحدةٌ بأسلافها — ما تحتاجه الصفحةُ لتكتب عنوانَها وفتاتَ الخبز."""
    with connections["default"].cursor() as cur:
        cur.execute(
            "select id, level, parent_id, name_ar, name_en, slug, lat, lon"
            " from catalog.admin_area where id = %s",
            [area_id],
        )
        rows = _rows(cur)
    if not rows:
        return None
    found = rows[0]

    ancestors, parent = [], found["parent_id"]
    with connections["default"].cursor() as cur:
        while parent:
            cur.execute(
                "select id, level, parent_id, name_ar, name_en, slug"
                " from catalog.admin_area where id = %s",
                [parent],
            )
            got = _rows(cur)
            if not got:
                break
            ancestors.insert(0, got[0])
            parent = got[0]["parent_id"]

    found["level_name"] = LEVEL_NAME.get(found["level"], "")
    found["ancestors"] = ancestors
    return found


def children(area_id=None, levels=None):
    """أبناءُ عقدة، أو المحافظاتُ حين لا تُسمّى عقدة. **للاختيار والتنقُّل.**

    و`levels` يحصر المُرجَعَ في مستوياتٍ بعينها: الافتراضُ `PAGE_LEVELS` —
    المحافظةُ والمركز — فلا تُرجع صفحةُ مركزٍ ٥٣١ قريةً لا صفحاتِ لها بعد.
    ومن أراد القرى طلبها صراحةً، فهي في الشجرة لا محذوفةٌ منها.

    **و`selectable` يُرشَّح هنا وحدَه.** الشجرةُ الرسمية تحمل «خارج الزمام» —
    صحراءَ المحافظة خارج الحيّز المعمور — ومنشآتٍ إداريةً كالدائرة الجمركية.
    لا أحدَ يفتح القائمةَ فيختار «خارج الزمام»: صاحبُ الأرض هناك يقول «طريق
    أسيوط الصحراوي».

    **ولا يُرشَّح في `with_listings`**، وهذا مقصود: الدبوسُ الواقعُ في الصحراء
    يسقط على تلك العقدة، فإن حملت إعلاناً صار لها صفحة. ولو رشّحناها هناك
    أيضاً لقالت صفحةُ المحافظة «٦ إعلانات» وعرضت مراكزَ مجموعُها ٥ — وهو
    بعينه الفرقُ بين العدّاد والقائمة الذي أُصلح من قبل.
    """
    wanted = list(PAGE_LEVELS if levels is None else levels)
    # **والجذرُ يُفترض حين لا يُطلب مستوىً ولا عقدة.** `/areas` بلا معامل يعني
    # «أعطني رأسَ الشجرة» — المحافظاتِ السبعَ والعشرين. لكنّ `?level=2` طلبٌ
    # صريحٌ لطبقةٍ كاملة، وحصرُه في الجذر كان يُرجعه فارغاً دائماً: لا عقدةَ
    # من المستوى الثاني بلا أب. فالشرطُ يسقط متى سُمّي المستوى.
    if area_id is not None:
        where, params = ["parent_id = %s"], [area_id]
    elif levels is None:
        where, params = ["parent_id is null"], []
    else:
        where, params = [], []
    where.append("level = any(%s)")
    params.append(wanted)
    where.append("selectable")

    with connections["default"].cursor() as cur:
        cur.execute(
            "select id, level, parent_id, name_ar, name_en, slug"
            f" from catalog.admin_area where {' and '.join(where)} order by name_ar",
            params,
        )
        return _rows(cur)


def by_slug(slugs):
    """يحلّ مساراً من الـ slugs إلى عقدة: ['sharkia', 'abu-kabir', 'el-ahraz'].

    **ويُطابق داخل الأب لا في الشجرة كلِّها**: «الرياض» قريةٌ في أكثر من مركز،
    وفرادةُ الـ slug داخل أبيه وحدَه (`admin_area_slug_idx`). فمطابقةٌ عامةٌ
    بالاسم كانت سترجع قريةً من محافظةٍ أخرى بلا خطأٍ ظاهر.
    """
    parent = None
    found = None
    with connections["default"].cursor() as cur:
        for part in slugs:
            if parent is None:
                cur.execute(
                    "select id, level, parent_id, name_ar, name_en, slug"
                    " from catalog.admin_area where parent_id is null and slug = %s",
                    [part],
                )
            else:
                cur.execute(
                    "select id, level, parent_id, name_ar, name_en, slug"
                    " from catalog.admin_area where parent_id = %s and slug = %s",
                    [parent, part],
                )
            rows = _rows(cur)
            if not rows:
                return None
            found = rows[0]
            parent = found["id"]
    return found


def with_listings(levels=None, parent_id=None, seller_type="owner"):
    """العُقَدُ التي تحمل إعلاناً منشوراً، وعددُ ما تحمله.

    **وهذا ما تُبنى عليه الصفحاتُ المُولَّدة** (MELK-0031): لا تُولَّد صفحةٌ ولا
    تُفهرَس لعقدةٍ فارغة — صفحةٌ تقول «لا إعلاناتِ هنا» مضروبةً في ٥٧١٦ هي
    بالضبط ما يَعدّه محرِّكُ البحث محتوىً هزيلاً فيُضعِف النطاقَ كلَّه.

    والعدُّ **مُجمَّعٌ صعوداً**: صفحةُ المحافظة تحمل ما في مراكزها وقراها،
    وصفحةُ المركز تحمل ما في قراه. و`area_path` هو ما يجعل ذلك مجّانياً — فهو
    يحمل العقدةَ وأسلافَها، و`unnest` يَعُدّ الصفَّ مرةً في كل عقدةٍ من مساره.
    **ولا يُحسب مرتين في المستوى الواحد**، لأن المسارَ يحمل من كل مستوىً عقدةً
    واحدة.

    وهذا بعينه ما يجعل ٣٦٥ صفحةَ مركزٍ مملوءة: إعلانٌ مُسجَّلٌ على قريةٍ يظهر
    في صفحة مركزها ومحافظته. ولولاه لكانت المراكزُ فارغةً والقرى مملوءةً —
    والقرى لا صفحاتِ لها اليوم.
    """
    # **وملّاكٌ وحدَهم بالافتراض، كالخلاصة.** وحداتُ المطوّرين فهرسٌ ثانٍ
    # منفصل (MELK-0012)، والخلاصةُ الافتراضية تُرشِّح `owner`. وبغير هذا
    # الشرطِ تقول صفحةُ المحافظة «14 إعلاناً» وتعرض 13 — أمسكه أولُ تشغيلٍ
    # كاملٍ عبر البوّابة، وهو بعينه العيبُ الذي من أجله صار العدّادُ عددَ
    # المطابق لا طولَ الصفحة.
    with connections["listings"].cursor() as cur:
        cur.execute(
            "select node, count(*) as listing_count"
            "  from listings.listing l, unnest(l.area_path) as node"
            " where l.status = %s and l.seller_type = %s"
            " group by node",
            [PUBLISHED, seller_type],
        )
        counts = {row["node"]: row["listing_count"] for row in _rows(cur)}

    if not counts:
        return []

    params = [list(counts)]
    where = ["id = any(%s)"]
    wanted = list(PAGE_LEVELS if levels is None else levels)
    if wanted:
        where.append("level = any(%s)")
        params.append(wanted)
    if parent_id:
        where.append("parent_id = %s")
        params.append(parent_id)

    with connections["default"].cursor() as cur:
        cur.execute(
            "select id, level, parent_id, name_ar, name_en, slug"
            f" from catalog.admin_area where {' and '.join(where)}"
            " order by level, name_ar",
            params,
        )
        nodes = _rows(cur)

    for item in nodes:
        item["listing_count"] = counts.get(item["id"], 0)
        item["level_name"] = LEVEL_NAME.get(item["level"], "")
    return nodes


def shapes(parent_id=None, level=None):
    """حدودُ الأبناءِ للرسم على الخريطة — GeoJSON جاهزٌ بلا تحويلٍ في العميل.

    **هذا ما تُبنى عليه شاشةُ الدخول**: خريطةُ مصر ← المحافظة ← المركز ←
    القرية. ولا تُرجع إلا المُبسَّط: الحدُّ الكامل ١٧١ ميجابايت، والمُبسَّطُ
    ٣٪ منه — ومحافظاتُ مصر السبعُ والعشرون ١٩٢ كيلوبايت مجتمعةً.

    **وأبناءُ عقدةٍ واحدةٍ في كلِّ نداء**، لا الطبقةُ كلُّها: مراكزُ مصر كلُّها
    ١٫٤ ميجابايت، ومراكزُ محافظةٍ واحدةٍ عشراتُ الكيلوبايتات. فالتدرُّجُ هو ما
    يجعل الخريطةَ محتمَلةً على شبكةٍ مصرية.

    و`geom_simple` الفارغُ يعني أن `load_boundaries.py` لم يُشغَّل بعد:
    تُرجع الدالةُ مجموعةً فارغةً، فتُظهِر الواجهةُ القائمةَ المنسدلةَ بدل
    الخريطة — تعطُّلٌ ظاهرٌ لا صامت.
    """
    where = ["geom_simple is not null", "selectable"]
    params = []
    if parent_id is None:
        where.append("parent_id is null")
    else:
        where.append("parent_id = %s")
        params.append(parent_id)
    if level is not None:
        where.append("level = %s")
        params.append(level)

    with connections["default"].cursor() as cur:
        cur.execute(
            # **الـ`coalesce` داخلَ الكائن لا حولَه.** التجميعُ بلا `group by`
            # يُرجع صفّاً واحداً دائماً، وعلى صفرِ صفوفٍ يُعطي `jsonb_agg`
            # قيمةَ `null` **داخل** الكائن — فالكائنُ نفسُه ليس فارغاً ولا
            # يلتقطه `coalesce` خارجي، فيصل إلى العميل `features: null`
            # فينكسر عنده لا عندنا.
            "select jsonb_build_object("
            "    'type', 'FeatureCollection',"
            "    'features', coalesce(jsonb_agg("
            "      jsonb_build_object("
            "        'type', 'Feature',"
            "        'id', id,"
            # **ونقطةُ الوسم معها.** الاسمُ يُرسَم على الخريطة، وموضعُه لا
            # يُحسب من المضلّع: مركزُ الثقل يقع خارجَ الشكل في كلِّ محافظةٍ
            # مقعّرة (البحر الأحمر، الوادي الجديد)، فيطير الاسمُ إلى جارتها.
            # والمصدرُ الرسميُّ يحمل نقطةَ وسمٍ لكلِّ عقدة (MELK-0040)، وهي
            # موضوعةٌ داخلَ الشكل بالتعريف.
            "        'properties', jsonb_build_object("
            "          'id', id, 'name_ar', name_ar, 'slug', slug, 'level', level,"
            "          'lat', lat, 'lon', lon),"
            "        'geometry', public.st_asgeojson(geom_simple)::jsonb)"
            "      order by name_ar), '[]'::jsonb))"
            "  from catalog.admin_area where " + " and ".join(where),
            params,
        )
        built = cur.fetchone()[0]
    # المُشغِّلُ يُعيد `jsonb` نصّاً أحياناً وقاموساً أحياناً بحسب نسخته.
    # والفرقُ لا يظهر إلا عند أول نداءٍ حقيقي، فيُحسَم هنا مرّةً.
    return json.loads(built) if isinstance(built, str) else built
