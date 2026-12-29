# -*- coding: utf-8 -*-
"""#210 · MELK-0045 — بوابةُ الجاهزية الجغرافية.

**والاختبارُ السلبيُّ أولاً** (MELK-0045 §٣): قاعدةٌ طُبِّقت عليها الهجراتُ
ولم يُشغَّل عليها المحمِّل يجب **ألّا** تمرّ فحصَ الجاهزية. وبغير هذه الحالة
يكون الفحصُ نفسُه هو العطب: فحصٌ يقرأ `geom_simple` بدل `geom` **يمرّ على كل
قاعدةٍ معطوبة** ويُعطي ثقةً كاذبة — وهي الحالةُ القائمةُ فعلاً بعد `apply.sh`:
`geom_simple` محمَّلٌ من `0014`–`0016` و`geom` فارغٌ في كلِّ صفّ.
"""
import os
import sys

import psycopg2

ok = fail = 0


def check(label, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {label}")
    else:
        fail += 1
        print(f"  FAIL  {label} {detail}")


conn = psycopg2.connect(
    host=os.environ.get("DB_HOST", "127.0.0.1"),
    port=os.environ.get("DB_PORT", "5432"),
    dbname=os.environ.get("DB_NAME", "akar"),
    user="postgres",
    password=os.environ["POSTGRES_PASSWORD"],
)
conn.autocommit = True


def scalar(sql, *args):
    with conn.cursor() as c:
        c.execute(sql, args or None)
        row = c.fetchone()
        return row[0] if row else None


print("=== 1. الحالُ الذي يصفه القرار قائمٌ فعلاً، لا مُفترَض ===")

simple = scalar("select count(geom_simple) from catalog.admin_area")
exact = scalar("select count(geom) from catalog.admin_area")
check("المضلّعُ المبسَّطُ محمَّلٌ من الهجرات", simple > 0, f"={simple}")
check("والدقيقُ فارغٌ — وهذا هو العطب", exact == 0, f"={exact}")

print("\n=== 2. والفحصُ يَرُدُّ هذه القاعدة — وإلا فهو نفسُه العطب ===")

# **والحالُ تُنشأ هنا لا تُفترَض من ترتيب الملفات.** ملفٌّ أسبقُ في
# `run-tests.sh` قد يكون كتب سجلَّ جاهزية، فاختبارٌ يتّكل على غيابه يمرّ أو
# يسقط بحسب من سبقه — وذاك فحصٌ عن الترتيب لا عن السلوك.
conn.autocommit = False
try:
    with conn.cursor() as c:
        c.execute("delete from catalog.boundary_readiness")
        c.execute("select catalog.boundary_ready()")
        check("لا سجلَّ ⇒ غيرُ جاهزة — تفشل مغلقةً", c.fetchone()[0] is False)
        c.execute("select catalog.boundary_failure()")
        check("  والسببُ يقول إنه لم يُفحص بعد",
              "لم يُشغَّل فحصُ الجاهزية" in (c.fetchone()[0] or ""))
finally:
    conn.rollback()
    conn.autocommit = True


print("\n=== 3. والفحصُ الثقيل يسمّي أيَّ فراغٍ هو — لا «غيرُ جاهزة» وكفى ===")

with conn.cursor() as c:
    c.execute("select is_ready, failure, expected, with_geom,"
              " invalid_geom, coverage_gaps"
              " from catalog.recheck_boundary_readiness()")
    is_ready, failure, expected, with_geom, invalid, gaps = c.fetchone()

check("الفحصُ يقول: غيرُ جاهزة", is_ready is False, f"={is_ready!r}")
check("والمطلوبُ مقروءٌ من الشجرة لا رقماً ثابتاً",
      expected == scalar("select count(*) from catalog.admin_area where level=2"),
      f"={expected}")
check("والمقيسُ `geom` لا `geom_simple` — وإلا مرّ الفحصُ على كل قاعدةٍ معطوبة",
      with_geom == 0, f"={with_geom}")
# **والسببُ يسمّي المحمِّلَ بالاسم**: مشغِّلٌ يقرأ «غيرُ جاهزة» بلا سببٍ يُعيد
# التحميلَ عشواً، أو يطارد فجوةً ليست ثَمّ.
check("والسببُ يسمّي ما يُفعل", failure and "load_boundaries.py" in failure, repr(failure))
check("ولا يقول «فجوة» على تحميلٍ لم يقع", gaps == 0, f"={gaps}")

print("\n=== 4. و«جاهزة» قابلةٌ للبلوغ — وإلا فالدالّةُ تقول «لا» دائماً ===")

# **وهذه الحالةُ مرآةُ السلبيّة**: فحصٌ يَرُدّ كلَّ قاعدةٍ يمرّ الاختبارَ
# السلبيَّ ويمنع النشرَ إلى الأبد. فتُحمَّل مضلّعاتٌ اصطناعيةٌ وتُلغى بعدها —
# ولا أرشيفَ COD-AB هنا (نحو ٥٠ ميجابايت، خطوةُ تهيئةٍ لا خطوةُ فحص).
conn.autocommit = False
try:
    with conn.cursor() as c:
        # مربّعٌ صغيرٌ لكلِّ مركز، متجاوراتٌ لا متداخلة؛ والمحافظةُ اتحادُ
        # أبنائها بالضبط — فالتغطيةُ تامّةٌ بالبناء، ولا فجوةَ تُقاس.
        c.execute("""
            with numbered as (
              select id, row_number() over (order by id) - 1 as n
                from catalog.admin_area where level = 2
            )
            update catalog.admin_area a
               set geom = public.st_setsrid(public.st_makeenvelope(
                     25.0 + (nm.n % 20) * 0.5,  22.0 + (nm.n / 20) * 0.5,
                     25.5 + (nm.n % 20) * 0.5,  22.5 + (nm.n / 20) * 0.5), 4326)
              from numbered nm where nm.id = a.id
        """)
        c.execute("""
            update catalog.admin_area g
               set geom = (select public.st_union(c2.geom)
                             from catalog.admin_area c2
                            where c2.parent_id = g.id and c2.geom is not null)
             where g.level = 1
               and exists (select 1 from catalog.admin_area c3
                            where c3.parent_id = g.id and c3.geom is not null)
        """)
        c.execute("select is_ready, failure, with_geom, coverage_gaps"
                  " from catalog.recheck_boundary_readiness()")
        r_ready, r_failure, r_with, r_gaps = c.fetchone()
        check("بتحميلٍ تامٍّ صالحٍ مغطٍّ ⇒ جاهزة", r_ready is True,
              f"ready={r_ready!r} failure={r_failure!r}")
        check("  ولا سببَ عيب", r_failure is None, repr(r_failure))
        check("  وكلُّ مركزٍ له مضلّع", r_with == expected, f"={r_with}")
        check("  ولا فجوة", r_gaps == 0, f"={r_gaps}")

        c.execute("select catalog.boundary_ready()")
        check("والقراءةُ الرخيصةُ تتبع السجلَّ لا تُعيد الفحص",
              c.fetchone()[0] is True)

        print("\n=== 4ب. وفجوةٌ فعليةٌ تُكتشف — لا عتبةٌ لا تُبلَغ أبداً ===")
        # **والتغطيةُ لم تكن مفحوصةً قط**: القسمُ ٤ يبني المحافظةَ اتحادَ
        # أبنائها، فالفجوةُ صفرٌ بالبناء — ورفعُ العتبة إلى مليونٍ بقي أخضر.
        #
        # **وتُوسَّع المحافظةُ لا يُحذف مركز**: حذفُ مضلّعِ مركزٍ يجعل
        # `with_geom < expected`، فيَرُدُّ فرعُ «ناقص» قبل أن تُقاس التغطيةُ
        # أصلاً — فلا تُفحص. فالتحميلُ يبقى تامّاً، والمحافظةُ تكبر على أبنائها.
        # **والمقدارُ مضبوطٌ بين العتبتين بقصد**: فجوةٌ بملايين الكيلومترات
        # تتجاوز أيَّ عتبةٍ معقولة، فحالةٌ بها لا تفحص العتبةَ بل وجودَ الشرط.
        # فتُضاف رقعةٌ بنحو ٤٩٠ كم² — فوق عتبةِ الكيلومتر الواحد ودون أيِّ
        # عتبةٍ مبالَغة.
        c.execute("""
            update catalog.admin_area g
               set geom = public.st_union(g.geom, public.st_setsrid(
                     public.st_makeenvelope(36.0, 20.0, 36.2, 20.2), 4326))
             where g.id = (select parent_id from catalog.admin_area
                            where level = 2 and geom is not null
                            order by id limit 1)
        """)
        c.execute("select is_ready, failure, with_geom, coverage_gaps"
                  " from catalog.recheck_boundary_readiness()")
        g_ready, g_failure, g_with, g_gaps = c.fetchone()
        check("محافظةٌ أوسعُ من اتحادِ مراكزها ⇒ غيرُ جاهزة", g_ready is False,
              f"ready={g_ready!r} gaps={g_gaps}")
        check("  والتحميلُ ما زال تامّاً — فالسببُ التغطيةُ لا النقص",
              g_with == expected, f"={g_with}")
        check("  وتُعَدُّ الفجوة", g_gaps >= 1, f"={g_gaps}")
        check("  والسببُ يقول «فجوة» ويسمّي ما يقع فيها",
              g_failure and "فجوة" in g_failure and "دبوس" in g_failure,
              repr(g_failure))

        # وتُعاد المحافظةُ إلى اتحاد أبنائها، كي يفحص القسمُ ٥ الصلاحيةَ وحدَها.
        c.execute("""
            update catalog.admin_area g
               set geom = (select public.st_union(c2.geom)
                             from catalog.admin_area c2
                            where c2.parent_id = g.id and c2.geom is not null)
             where g.level = 1
               and exists (select 1 from catalog.admin_area c3
                            where c3.parent_id = g.id and c3.geom is not null)
        """)
        c.execute("select is_ready from catalog.recheck_boundary_readiness()")
        check("  وبإعادتها تعود جاهزة — فالفجوةُ هي ما رَدَّها لا شيءٌ آخر",
              c.fetchone()[0] is True)

        # **والعتبةُ من طرفها الآخر**: حدودُ المصدر لا تلتقي بالميكرون، وعتبةٌ
        # صفريةٌ تَرُدُّ كلَّ تحميلٍ حقيقيٍّ على فرقٍ لا يُسقط دبوساً. فرقعةٌ
        # بنحو خمسِ مئةِ متر² تمرّ — والتي قبلها بـ٤٩٠ كم² لا تمرّ.
        c.execute("""
            update catalog.admin_area g
               set geom = public.st_union(g.geom, public.st_setsrid(
                     public.st_makeenvelope(36.0, 20.0, 36.002, 20.002), 4326))
             where g.id = (select parent_id from catalog.admin_area
                            where level = 2 and geom is not null
                            order by id limit 1)
        """)
        c.execute("select is_ready, coverage_gaps"
                  " from catalog.recheck_boundary_readiness()")
        t_ready, t_gaps = c.fetchone()
        check("  وفرقٌ دون الكيلومترِ المربّعِ لا يُعَدُّ فجوةً — وإلا رُدَّ كلُّ "
              "تحميلٍ حقيقيّ", t_ready is True and t_gaps == 0,
              f"ready={t_ready!r} gaps={t_gaps}")

        # وتُعاد مرةً أخرى، كي يفحص القسمُ ٥ الصلاحيةَ وحدَها.
        c.execute("""
            update catalog.admin_area g
               set geom = (select public.st_union(c2.geom)
                             from catalog.admin_area c2
                            where c2.parent_id = g.id and c2.geom is not null)
             where g.level = 1
               and exists (select 1 from catalog.admin_area c3
                            where c3.parent_id = g.id and c3.geom is not null)
        """)

        print("\n=== 5. ومضلّعٌ غيرُ صالحٍ هندسياً يُرَدّ — ST_Intersects عليه غيرُ موثوقة ===")
        # فراشةٌ: مضلّعٌ يقطع نفسَه. `ST_Intersects` عليه تُرجع جواباً لا يُعرف
        # أصحيحٌ هو — وهذا أسوأُ من غيابه.
        c.execute("""
            update catalog.admin_area set geom = public.st_setsrid(
              public.st_geomfromtext(
                'POLYGON((25 22, 26 23, 26 22, 25 23, 25 22))'), 4326)
             where id = (select id from catalog.admin_area
                          where level = 2 order by id limit 1)
        """)
        c.execute("select is_ready, failure, invalid_geom"
                  " from catalog.recheck_boundary_readiness()")
        i_ready, i_failure, i_invalid = c.fetchone()
        check("مضلّعٌ يقطع نفسَه ⇒ غيرُ جاهزة", i_ready is False, f"={i_ready!r}")
        check("  ويُعَدّ غيرَ صالح", i_invalid == 1, f"={i_invalid}")
        check("  والسببُ يقول «غيرُ صالحٍ هندسياً» لا «ناقص»",
              i_failure and "صالح" in i_failure, repr(i_failure))
finally:
    conn.rollback()
    conn.autocommit = True

check("والمضلّعاتُ الاصطناعيةُ أُلغيت — لا تُلوَّث فحوصُ الحدود بعدها",
      scalar("select count(geom) from catalog.admin_area") == 0)
check("والسجلُّ عاد إلى ما كان قبل المعاملة — لا أثرَ للمضلّعات الاصطناعية",
      scalar("select coalesce((select with_geom from"
             " catalog.boundary_readiness), 0)") == 0)


print("\n=== 6. والنشرُ يُمنع — ورسالتان لأن العلاجين اثنان ===")


PROP_AREA = scalar("select id from catalog.admin_area where level = 2"
                   " order by id limit 1")
# **واسمُ المركز يُقرأ من العقدة نفسِها لا يُكتب نصّاً.** كنتُ ثبّتُّ «أبوكبير»
# بينما العقدةُ تُقرأ من الشجرة، فسقط الفحصُ في CI بـ`CheckViolation: المركزُ
# «أبوكبير» لا يوافق العقدة EG001001` — وقيمتان إحداهما من البيانات والأخرى من
# يدي تتباعدان كلَّما تغيّرت الشجرة.
#
# **ومنذ #273 يُشتقُّ المركزُ من العقدة** ولا يُقيَّد بمعجم الشرقية، فقراءتُه من
# `name_ar` هي عينُ ما تفعله القاعدة.
PROP_MARKAZ = scalar("select name_ar from catalog.admin_area where id = %s",
                     PROP_AREA)

# **واسمُ الحساب يُكتب بالشكل القائم، لا بشكلٍ مُفترَض.** الأجزاءُ الأربعةُ
# تأتي مع #190، وقبله يحمل `app_user` عمودَ `display_name` وحدَه. **وجلساتٌ
# متوازيةٌ تُنزل الفرعين بترتيبٍ لا يعرفه هذا الملف** (AGENTS.md)، فحالةٌ
# تفترض أحدَ الشكلين تحمرُّ على ترتيبِ الدمج لا على سلوكٍ تفحصه.
QUAD_NAME = scalar(
    "select count(*) = 4 from information_schema.columns"
    " where table_schema='identity' and table_name='app_user'"
    "   and column_name in ('given_name','father_name','grandfather_name',"
    "                       'family_name')")


def make_owner(c, phone_):
    c.execute("select set_config('app.service','auth',false)")
    if QUAD_NAME:
        c.execute("insert into identity.app_user (phone, given_name, father_name,"
                  " grandfather_name, family_name)"
                  " values (%s,'أ','ب','ج','د') returning id", (phone_,))
    else:
        c.execute("insert into identity.app_user (phone, display_name)"
                  " values (%s,'أ ب ج د') returning id", (phone_,))
    return c.fetchone()[0]



def try_publish(listing_id):
    """ينشر ويُرجع نصَّ الخطأ، أو None عند النجاح.

    **ونقطةُ حفظٍ حول كلِّ محاولة**: استثناءٌ يُجهض المعاملةَ كلَّها، فما
    بعده من قراءاتٍ يسقط بـ`InFailedSqlTransaction` — والقسمُ ٧ كلُّه قراءةٌ
    **بعد** محاولةٍ فاشلة: أهي تركت الصفَّ كما كان أم خمّنت له منطقة.
    """
    with conn.cursor() as c:
        c.execute("savepoint try_pub")
        try:
            c.execute("select listings.publish_listing(%s)", (listing_id,))
            c.execute("release savepoint try_pub")
            return None
        except psycopg2.Error as e:
            c.execute("rollback to savepoint try_pub")
            return str(e)


conn.autocommit = False
try:
    with conn.cursor() as c:
        owner = make_owner(c, '+201000009210')
        c.execute("select set_config('app.service','catalog',false)")
        c.execute(
            "insert into catalog.property (owner_id, type, markaz, area_id,"
            " area_size, area_unit, location, approx_radius_m, attributes,"
            " public_listing_count, entered_by, entered_at, created_at)"
            " values (%s,'apartment',%s,%s,120,'sqm',"
            "   public.st_point(31.67,30.72)::public.geography,500,'{}'::jsonb,1,"
            "   %s, now(), now()) returning id",
            (owner, PROP_MARKAZ, PROP_AREA, owner))
        prop = c.fetchone()[0]
        c.execute("insert into listings.listing (property_id, owner_id, purpose,"
                  " price, ownership_proven) values (%s,%s,'sale',1000000,true)"
                  " returning id", (prop, owner))
        unassigned = c.fetchone()[0]

    # البيئةُ غيرُ جاهزةٍ الآن (لا سجلّ) — فالمنعُ الأولُ هو هذا.
    env_msg = try_publish(unassigned)
    check("بيئةٌ غيرُ جاهزة ⇒ لا نشر", env_msg is not None)
    check("  والرسالةُ تقول إنه عملُ مشغِّلِ البيئة",
          env_msg and "مشغِّلِ البيئة" in env_msg, repr(env_msg)[:160])
    check("  وتسمّي المحمِّلَ والفحص",
          env_msg and "load_boundaries.py" in env_msg
          and "recheck_boundary_readiness" in env_msg, repr(env_msg)[:160])
finally:
    try:
        conn.rollback()
    finally:
        conn.autocommit = True

conn.autocommit = False
try:
    with conn.cursor() as c:
        # تُجهَّز البيئةُ اصطناعياً كما في القسم ٤، كي ينتقل المنعُ إلى سببه
        # الثاني: الإسنادُ نفسُه.
        c.execute("""
            with numbered as (
              select id, row_number() over (order by id) - 1 as n
                from catalog.admin_area where level = 2
            )
            update catalog.admin_area a
               set geom = public.st_setsrid(public.st_makeenvelope(
                     25.0 + (nm.n % 20) * 0.5,  22.0 + (nm.n / 20) * 0.5,
                     25.5 + (nm.n % 20) * 0.5,  22.5 + (nm.n / 20) * 0.5), 4326)
              from numbered nm where nm.id = a.id
        """)
        c.execute("""
            update catalog.admin_area g
               set geom = (select public.st_union(c2.geom)
                             from catalog.admin_area c2
                            where c2.parent_id = g.id and c2.geom is not null)
             where g.level = 1
               and exists (select 1 from catalog.admin_area c3
                            where c3.parent_id = g.id and c3.geom is not null)
        """)
        c.execute("select is_ready from catalog.recheck_boundary_readiness()")
        assert c.fetchone()[0] is True

        owner = make_owner(c, '+201000009211')
        c.execute("select set_config('app.service','catalog',false)")
        c.execute(
            "insert into catalog.property (owner_id, type, markaz, area_id,"
            " area_size, area_unit, location, approx_radius_m, attributes,"
            " public_listing_count, entered_by, entered_at, created_at)"
            " values (%s,'apartment',%s,%s,120,'sqm',"
            "   public.st_point(31.67,30.72)::public.geography,500,'{}'::jsonb,1,"
            "   %s, now(), now()) returning id",
            (owner, PROP_MARKAZ, PROP_AREA, owner))
        prop = c.fetchone()[0]
        c.execute("insert into listings.listing (property_id, owner_id, purpose,"
                  " price, ownership_proven) values (%s,%s,'sale',1000000,true)"
                  " returning id", (prop, owner))
        unassigned = c.fetchone()[0]

    geo_msg = try_publish(unassigned)
    check("بيئةٌ جاهزةٌ وإعلانٌ بلا إسناد ⇒ لا نشر", geo_msg is not None)
    check("  والرسالةُ تقول إنه عملُ المُعلِن لا المشغِّل",
          geo_msg and "عملُ المُعلِن" in geo_msg, repr(geo_msg)[:200])
    check("  وتفترق عن رسالةِ البيئة — ورسالةٌ واحدةٌ لهما تُرسل كلَّ واحدٍ "
          "إلى عملِ الآخر",
          geo_msg and env_msg and geo_msg != env_msg)
    check("  وتسمّي كلَّ ما ينقص لا أوّلَه",
          geo_msg and all(w in geo_msg for w in
                          ("المنطقة", "مسارُ المنطقة", "المركز", "نوعُ العقار")),
          repr(geo_msg)[:200])

    print("\n=== 6ب. وكلُّ واحدٍ من الأربعة يَرُدُّ وحدَه ===")

    # **والحارسُ كان مفحوصاً بالأربعةِ فارغةً معاً**: فطفرةٌ تُسقط ثلاثةَ شروطٍ
    # من أصلِ أربعةٍ بقيت خضراء. والمهمُّ أن الرادَّ هو **الحارسُ** برسالته،
    # لا القيدُ بنصِّه: `listing_published_has_area` و`has_projection` يَرُدّان
    # كذلك، لكن بلغةٍ ليست للمُعلِن — وهو بعينه ما بُني الحارسُ ليسبقه.
    with conn.cursor() as c:
        c.execute("select id, parent_id from catalog.admin_area"
                  " where level = 2 order by id limit 1")
        mk_id, mk_gov = c.fetchone()
    full = {"area_id": mk_id, "area_path": [mk_gov, mk_id],
            "markaz": PROP_MARKAZ, "property_type": "apartment"}
    for missing in ("area_id", "area_path", "markaz", "property_type"):
        vals = dict(full)
        vals[missing] = None
        with conn.cursor() as c:
            c.execute("savepoint one_missing")
            c.execute(
                "update listings.listing set area_id=%s, area_path=%s,"
                " markaz=%s, property_type=%s where id=%s",
                (vals["area_id"], vals["area_path"], vals["markaz"],
                 vals["property_type"], unassigned))
        m = try_publish(unassigned)
        check(f"ناقصُ {missing} وحدَه ⇒ لا نشر", m is not None)
        check(f"  ورَدَّه الحارسُ لا القيد ({missing})",
              m and "MELK-0044" in m and "check constraint" not in m,
              repr(m)[:140])
        with conn.cursor() as c:
            c.execute("rollback to savepoint one_missing")

    print("\n=== 7. ولا قاعدةَ fallback جغرافية (MELK-0044) ===")

    # **وهذه الحالةُ هي الفرقُ بين «يُمنع» و«يُخمَّن»**: دالّةٌ تُسنِد أقربَ
    # مضلّعٍ تمرّ القسمَ ٦ بنجاحٍ لأنها تنشر — فيُفحص الصفُّ بعد المحاولة.
    with conn.cursor() as c:
        c.execute("select status, area_id, area_path from listings.listing where id = %s",
                  (unassigned,))
        st, aid, mk = c.fetchone()
    check("لم يُنشر", st != "published", f"={st}")
    check("ولم تُخمَّن له منطقة", aid is None, f"={aid}")
    check("ولا مسارَ منطقة", mk is None, f"={mk}")

    # ولا يكفي ألّا يُخمِّن: لا بدّ أن يَنشر حين يكون الإسنادُ صريحاً، وإلا
    # كانت البوابةُ سدّاً لا بوابة.
    with conn.cursor() as c:
        c.execute("select id, parent_id from catalog.admin_area"
                  " where level = 2 order by id limit 1")
        markaz_id, gov = c.fetchone()
        # **و`area_path` معها**: القيدُ `listing_published_has_area` يشترط
        # الاثنين، والحارسُ يفحص ما يفحصه القيد.
        # **والأربعةُ معاً**: قيدان يحرسان صفَّ المنشور — `has_area` يشترط
        # `area_id` و`area_path`، و`has_projection` يشترط `markaz`
        # و`property_type`. والحارسُ يفحص ما يفحصانه.
        c.execute("update listings.listing set area_id = %s, area_path = %s,"
                  " markaz = (select name_ar from catalog.admin_area where id = %s),"
                  " property_type = 'apartment' where id = %s",
                  (markaz_id, [gov, markaz_id], markaz_id, unassigned))
    _m = try_publish(unassigned)
    check("وبإسنادٍ صريحٍ يُنشر", _m is None, repr(_m)[:300])
    with conn.cursor() as c:
        c.execute("select status from listings.listing where id = %s", (unassigned,))
        check("  والحالةُ منشور", c.fetchone()[0] == "published")
finally:
    conn.rollback()
    conn.autocommit = True

print(f"\n{'='*48}\nنجح {ok} · فشل {fail}")
sys.exit(1 if fail else 0)
