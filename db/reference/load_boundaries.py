# -*- coding: utf-8 -*-
"""يُحمِّل مضلّعاتِ الحدود الرسمية إلى PostGIS.

    python3 db/reference/load_boundaries.py <gdb>

**لماذا سكربتٌ لا هجرة:** ٧٫٢ مليون نقطة. هجرةٌ تحملها تكون مئاتِ الميجابايت
من WKB في git، تُراجَع بالعين مرةً ولا تُقرأ أبداً. والشجرةُ النصّيةُ في
`catalog/0009` مُودَعةٌ لأنها تُقرأ وتُصحَّح؛ والهندسةُ تُشتقّ من مصدرٍ خارجيٍّ
موسومٍ بإصداره.

**والمستوى الأوّلُ المُبسَّطُ مُودَعٌ في هجرة** (`catalog/0014`): 27 محافظةً
و197 كيلوبايت تُغني كلَّ نسخةٍ من المستودع عن أرشيفِ الخمسين ميجابايت لترى
خريطةَ الرئيسية. وهذا السكربتُ يبقى لما لا يُودَع: الحدِّ بدقّة المصدر الذي
يُشتقُّ عليه، والمستويين الثاني والثالث. ويعمل بعد الهجرات، فيكتب فوق ما
أودعته — وهو الأدقّ.

**وهو قابلٌ لإعادة التشغيل**: يكتب فوق ما كان، ولا يلمس أيَّ عمودٍ آخر.

═══ عقبتان بيئيّتان، رُصدتا في ٢٧ ديسمبر ٢٠٢٦ ═══

**١ · `fiona` لا حزمةَ جاهزةَ له على وِندوز لبايثون ٣٫١٤** (إصدارُ الـvenv هنا)،
فيُبنى من المصدر ويطلب GDAL. والمخرجُ الذي نجح: تشغيلُ هذا السكربت في بيئةٍ
مؤقتةٍ على ٣٫١٣ (بـ`uv` مثلاً) **بلا مساسٍ بالـvenv**.

**٢ · و`ST_CoverageSimplify` يحتاج GEOS 3.12 فأحدث، والصورةُ الحالية على 3.9.**
`postgis/postgis:16-3.4` مبنيةٌ على debian bullseye، وحزمةُ GEOS فيها 3.9 —
**فخطوةُ التبسيط تسقط ولا تكتب شيئاً**. وحدُّ الدقّة (`geom`) يُحمَّل وحدَه بلا
ضرر، لأن حدَّ الرسم (`geom_simple`) مُودَعٌ في الهجرات أصلاً.

**وترقيةُ الوسم إلى `16-3.5` لا تُصلح هذا**: هي كذلك على bullseye بنفس GEOS 3.9.
**والمُصلِحُ هو وسمُ alpine**: `postgis/postgis:16-3.5-alpine` على alpine تحمل
GEOS 3.13. **ويلزمه مجلّدُ بياناتٍ جديد** (`docker compose down -v`): تبديلُ
glibc بـmusl على مجلّدٍ قائمٍ يُغيّر ترتيبَ المقارنة النصّية، وفهارسُ النصّ
تُبنى عليه. وهو تغييرُ بنيةٍ لم يُجرَ بعد.

═══ وما ليس في git ═══

**حدُّ الدقّة (`geom`) لا يُودَع** (٧٫٢ مليون نقطة، أعلاه). فكلُّ `./dev.sh apply`
يمسحه، **ويلزم تشغيلُ هذا السكربت بعده**. و`geom_simple` يعود بالهجرات وحدَها،
فالخريطةُ تُرسَم ولو لم يُشغَّل — **والذي يسقط بصمتٍ هو `catalog.area_at_point`**،
أي الإسنادُ الجغرافيُّ الذي يشترطه MELK-0044 للنشر.

═══ لماذا حدٌّ كاملٌ وآخرُ مُبسَّط ═══

`geom` بدقّة المصدر **للاشتقاق**: دبوسٌ على حدِّ مركزين يجب أن يقع في الصحيح،
والتبسيطُ يُزيحه إلى الجار. و`geom_simple` **للرسم**: لا تُرسَل ٥٫٦ مليون
نقطةٍ إلى متصفّح.

والتبسيطُ بـ`ST_CoverageSimplify` لا `ST_SimplifyPreserveTopology`: الثاني
يُبسِّط كلَّ مضلّعٍ وحدَه، فحدُّ الشرقية مع الدقهلية يُبسَّط مرتين بنتيجتين —
**فتظهر فجواتٌ بيضاءُ وتداخلاتٌ على كلِّ حدٍّ مشترك**. والأولُ يرى الطبقةَ
غطاءً واحداً فيُبسِّط الحدَّ المشترك مرةً واحدةً لكلا الجارين.
"""

import sys
import io

import fiona
import psycopg2
from shapely.geometry import shape

# درجةٌ واحدةٌ ≈ ١١١ كم. والتفاوتُ بالمستوى لأن كلَّ مستوىً يُرى على مقياسٍ
# مختلف: المحافظاتُ على مصرَ كلِّها (البكسل ≈ كيلومتر)، والقرى داخل مركزٍ واحد.
TOLERANCE = {1: 0.004, 2: 0.0015, 3: 0.0004}


def dsn():
    import os
    return (
        f"host={os.environ.get('DB_HOST', '127.0.0.1')}"
        f" port={os.environ.get('DB_PORT', '5432')}"
        f" dbname={os.environ.get('DB_NAME', 'akar')}"
        f" user={os.environ.get('MIGRATION_DB_USER', 'postgres')}"
        f" password={os.environ.get('POSTGRES_PASSWORD', '')}"
    )


def area_id(pcode):
    """نفسُ اشتقاق `build_admin_area.py` — ولو اختلفا لحُمِّلت الهندسةُ على
    عقدٍ خطأ بلا أيِّ خطأٍ ظاهر. فالدالتان تُقرآن معاً."""
    return "EG" + pcode.replace("EGY.", "").replace(".", "")


def rows(gdb, level):
    key = f"adm{level}_pcode"
    with fiona.open(gdb, layer=f"egy_admin{level}") as src:
        for feat in src:
            prop, geom = feat["properties"], feat["geometry"]
            if prop.get("adm1_pcode") == "XHT" or not geom:
                continue          # مثلّثُ حلايب خارجَ الشجرة (MELK-0040)
            shaped = shape(geom)
            if shaped.geom_type == "Polygon":
                from shapely.geometry import MultiPolygon
                shaped = MultiPolygon([shaped])
            yield area_id(prop[key]), shaped.wkb_hex


def load(gdb):
    conn = psycopg2.connect(dsn())
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            for level in (1, 2, 3):
                cur.execute(
                    "create temp table geom_in (id text primary key, wkb text)"
                    " on commit drop"
                )
                buf = io.StringIO()
                count = 0
                for node_id, wkb in rows(gdb, level):
                    buf.write(f"{node_id}\t{wkb}\n")
                    count += 1
                buf.seek(0)
                cur.copy_from(buf, "geom_in", columns=("id", "wkb"))

                # **مطابقةُ المفاتيح تُفحَص قبل الكتابة.** هندسةٌ لعقدةٍ لا
                # وجودَ لها تعني أن السكربتَ والمولِّدَ افترقا في الاشتقاق —
                # وهو عطبٌ صامتٌ تماماً لولا هذا الفحص.
                cur.execute(
                    "select count(*) from geom_in g"
                    " where not exists (select 1 from catalog.admin_area a where a.id = g.id)"
                )
                orphans = cur.fetchone()[0]
                if orphans:
                    raise SystemExit(
                        f"المستوى {level}: {orphans} مضلّعاً بلا عقدةٍ مقابلة — "
                        "اشتقاقُ المفتاح في هذا السكربت يخالف `build_admin_area.py`."
                    )

                cur.execute(
                    "update catalog.admin_area a"
                    "   set geom = st_multi(st_geomfromwkb(decode(g.wkb, 'hex'), 4326))"
                    "  from geom_in g where g.id = a.id"
                )
                written = cur.rowcount
                cur.execute("drop table geom_in")

                # التبسيطُ داخل القاعدة: دالةُ نافذةٍ على الطبقة كلِّها، فالحدُّ
                # المشتركُ يُبسَّط مرةً واحدةً لكلا الجارين.
                #
                # **وفي نقطةِ حفظٍ لا في معاملة `geom`**: على GEOS أقدمَ من 3.12
                # (العقبة ٢ أعلاه) يسقط التبسيط — وكان سقوطُه يُرجِع المعاملةَ
                # كلَّها، فلا يُحفَظ `geom` أيضاً، خلافاً لما يقوله هذا الرأس.
                # و`geom` هو ما يحتاجه `area_at_point`؛ و`geom_simple` مُودَعٌ في
                # الهجرات فيبقى كما هو.
                cur.execute("savepoint simplify")
                try:
                    cur.execute(
                        "update catalog.admin_area a set geom_simple = s.g"
                        "  from (select id, st_multi(st_coveragesimplify(geom, %s) over ()) as g"
                        "          from catalog.admin_area where level = %s and geom is not null) s"
                        " where s.id = a.id",
                        (TOLERANCE[level], level),
                    )
                    cur.execute("release savepoint simplify")
                    note = f"حُمِّل وبُسِّط (تفاوت {TOLERANCE[level]}°)"
                except psycopg2.Error as exc:
                    cur.execute("rollback to savepoint simplify")
                    note = ("حُمِّل حدُّ الدقّة وحدَه — التبسيطُ سقط، و`geom_simple`"
                            f" باقٍ من الهجرات: {str(exc).splitlines()[0]}")
                print(f"  المستوى {level}: {written} مضلّعاً {note}")
                conn.commit()

        # **الصحّةُ تُفحَص بعد التبسيط لا قبله.** التبسيطُ قد يُنتج مضلّعاً
        # يلتفّ على نفسه، و`st_intersects` عليه يُعطي جواباً بلا خطأ.
        with conn.cursor() as cur:
            cur.execute(
                "select level, count(*) from catalog.admin_area"
                " where geom_simple is not null and not st_isvalid(geom_simple)"
                " group by level"
            )
            broken = cur.fetchall()
            if broken:
                print("  تحذير — مضلّعاتٌ غيرُ صحيحةٍ بعد التبسيط:", dict(broken))
                cur.execute(
                    "update catalog.admin_area set geom_simple = st_multi(st_makevalid(geom_simple))"
                    " where geom_simple is not null and not st_isvalid(geom_simple)"
                )
                print(f"  أُصلِحت {cur.rowcount}")
                conn.commit()
            cur.execute(
                "select level, count(*) filter (where geom is not null),"
                "       pg_size_pretty(sum(length(geom::text))::bigint)"
                "  from catalog.admin_area group by level order by level"
            )
            print("\n  المستوى · له هندسة · الحجم")
            for lvl, have, size in cur.fetchall():
                print(f"    {lvl}  ·  {have}  ·  {size}")
    finally:
        conn.close()


if __name__ == "__main__":
    load(sys.argv[1])
