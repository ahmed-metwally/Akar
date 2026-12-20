"""شجرةُ المواضع: المحافظةُ والمركز، والمصدرُ صفةُ كل صفّ — #136.

**والمصدرُ ليس تفصيلاً إدارياً.** قبل الشروع قُورنت ثلاثةُ مصادرٍ عامة بالستةَ
عشرَ مركزاً المشحونة في #121: GeoNames يقول 12 لمحافظة الشرقية، والمعرفة 13،
وويكي OSM 19. **ولا اثنان يتفقان**، وفي GeoNames «بهر البكر» — أثرُ نقحرةٍ آلية.

فالصفُّ يحمل مصدرَه وحالةَ تحقّقه، **فلا يصير أولُ استيرادٍ تقريبيٍّ حقيقةً بعد
شهر**. والصفحةُ على موضعٍ غيرِ مُتحقَّقٍ لا تُفهرَس (#138).
"""
import os
import psycopg2

FK_VIOLATION = "23503"
DENIED = "42501"
UNIQUE_VIOLATION = "23505"

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def _connect(user, password, options=None):
    kw = {"options": options} if options else {}
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=user, password=password,
        dbname=os.environ.get("DB_NAME", "akar"), **kw,
    )


owner = _connect("postgres", os.environ.get("POSTGRES_PASSWORD", ""))
owner.autocommit = True


def q(sql, params=None):
    with owner.cursor() as c:
        c.execute(sql, params)
        return c.fetchall()


def val(sql, params=None):
    try:
        with owner.cursor() as c:
            c.execute(sql, params)
            row = c.fetchone()
            return row[-1] if row else None
    except psycopg2.Error:
        owner.rollback()
        return None


def q_safe(sql, params=None):
    """الاستعلامُ الذي قد يسقط قبل أن تُنشأ البنية — فيُقرأ أحمرَ لا انهياراً."""
    try:
        with owner.cursor() as c:
            c.execute(sql, params)
            return c.fetchall()
    except psycopg2.Error:
        owner.rollback()
        return None


def attempt(sql, params=None):
    try:
        with owner.cursor() as c:
            c.execute(sql, params)
        return None
    except psycopg2.Error as exc:
        owner.rollback()
        return exc.pgcode


print("\n=== 1. المحافظاتُ السبعٌ والعشرون ===")

check("catalog.governorate موجود",
      val("""select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace
             where n.nspname = 'catalog' and c.relname = 'governorate'""") == 1)
check("وفيه 27 محافظة", val("select count(*) from catalog.governorate") == 27,
      str(val("select count(*) from catalog.governorate")))
check("والشرقيةُ فيه",
      val("select count(*) from catalog.governorate where name = 'الشرقية'") == 1)
check("والقاهرةُ فيه — النطاقُ مصر لا محافظةٌ واحدة",
      val("select count(*) from catalog.governorate where name = 'القاهرة'") == 1)


print("\n=== 2. والمركزُ تحت محافظته، فريدٌ فيها لا في الجمهورية ===")

check("مراكزُ كل المحافظات مزروعة",
      val("select count(*) from catalog.markaz") >= 170,
      str(val("select count(*) from catalog.markaz")))
check("ولا مركزَ بلا محافظة",
      val("select count(*) from catalog.markaz where governorate is null") == 0)
# والشرقيةُ معجمُها منتقىً بيد: ستةَ عشرَ في #121، وسابعَ عشرَ أضافته تذكرةُ القرى
# («العاشر من رمضان») — وكان نقصاً حقيقياً يمنع مالكاً هناك من الإعلان أصلاً.
check("والشرقيةُ على معجمها المُنتقى",
      val("select count(*) from catalog.markaz where governorate = 'الشرقية'") == 17,
      str(val("select count(*) from catalog.markaz where governorate = 'الشرقية'")))

# **والفرادةُ داخل المحافظة لا في الجمهورية**: أسماءُ المراكز تتكرر بين المحافظات
# (و«المنشأة» و«الواحات» و«البساتين» أمثلةٌ قائمة)، فمفتاحٌ على الاسم وحده يُسقط
# مركزاً حقيقياً بصمتٍ عند أول استيراد.
# **والحالةُ تُدخِل الاسمَ مرتين فعلاً، لا تَعُدّ ما هو موجود.** كانت هذه
# `check(..., True)` — تمرّ بالبناء ولا تخالف الكودَ أبداً — وأخفت أن المفتاح
# الأساسيَّ بقي على الاسم وحده، فالاسمُ كان فريداً في الجمهورية خلافاً للتذكرة.
#
# وأثرُه ليس نظرياً: المستوى الثاني في CAPMAS 365 وحدةً تشمل أقسامَ المدن،
# و«قسم أول» و«المنتزه» تتكرر في مدنٍ كثيرة — فالاستيرادُ كان سيُرفض أو تُبتلع
# صفوفُه بصمت.
TWIN = "مركزٌ مكرَّرُ الاسم"
attempt("delete from catalog.markaz where name = %s", (TWIN,))
first = attempt("""insert into catalog.markaz (governorate, name, sort_order, source)
                   values ('الشرقية', %s, 98, 'test')""", (TWIN,))
second = attempt("""insert into catalog.markaz (governorate, name, sort_order, source)
                    values ('الدقهلية', %s, 98, 'test')""", (TWIN,))
check("نفسُ الاسم في محافظتين مقبول", first is None and second is None,
      f"{first} · {second}")
attempt("delete from catalog.markaz where name = %s", (TWIN,))

check("والمفتاحُ الأساسيُّ على الزوج لا على الاسم",
      (val("""select pg_get_constraintdef(oid) from pg_constraint
              where conrelid = 'catalog.markaz'::regclass and contype = 'p'""") or "")
      == "PRIMARY KEY (governorate, name)",
      str(val("""select pg_get_constraintdef(oid) from pg_constraint
                 where conrelid = 'catalog.markaz'::regclass and contype = 'p'""")))
check("ومركزان بنفس الاسم في نفس المحافظة مرفوضان",
      attempt("""insert into catalog.markaz (governorate, name, sort_order, source)
                 select governorate, name, 99, 'test' from catalog.markaz limit 1""")
      == UNIQUE_VIOLATION)
check("ومحافظةٌ غيرُ موجودةٍ تُرفض",
      attempt("""insert into catalog.markaz (governorate, name, sort_order, source)
                 values ('محافظةٌ لا وجودَ لها', 'مركزٌ ما', 1, 'test')""") == FK_VIOLATION)


print("\n=== 3. والمصدرُ وحالةُ التحقّق صفةُ كل صفّ ===")

cols = {r[0] for r in (q_safe(
    """select a.attname from pg_attribute a join pg_class c on c.oid = a.attrelid
       join pg_namespace n on n.oid = c.relnamespace
       where n.nspname = 'catalog' and c.relname = 'markaz'
         and a.attnum > 0 and not a.attisdropped""") or [])}
for col in ("governorate", "name", "name_en", "pcode", "source", "verified",
            "centroid", "boundary", "sort_order"):
    check(f"عمودُ {col}", col in cols, str(sorted(cols)))

check("ولا صفَّ بلا مصدر",
      val("select count(*) from catalog.markaz where source is null") == 0)
# ولا صفَّ يدّعي التحقّقَ قبل أن يأتي CAPMAS.
check("ولا موضعَ مُتحقَّقٍ بعد — CAPMAS لم يأتِ",
      val("select count(*) from catalog.markaz where verified") == 0,
      str(val("select count(*) from catalog.markaz where verified")))
sources = {r[0] for r in (q_safe("select distinct source from catalog.markaz") or [])}
check("والمصادرُ مُعلَنةٌ لا مخلوطة", sources and sources <= {"curated", "geonames"}, str(sources))

# **ومحافظةٌ إما منتقاةٌ أو مزروعة، لا مخلوطة.** وهذا ما يمنع «أبوكبير» و«أبو
# كبير» أن يصيرا مركزين في جدولٍ واحد — وهو عطبُ #121 نفسُه مضروباً في 27.
mixed = q_safe("""select governorate from catalog.markaz
                  group by governorate having count(distinct source) > 1""")
check("ولا محافظةَ من مصدرين معاً", not mixed, str(mixed))


print("\n=== 4. والعقارُ مقيَّدٌ بالزوج معاً ===")

OWNER_ID = "13600000-0000-4000-8000-000000000001"
with owner.cursor() as c:
    c.execute("""insert into identity.app_user (id, phone, display_name)
                 values (%s, '+201000001360', 'مالكُ اختبارِ الشجرة')
                 on conflict (id) do nothing""", (OWNER_ID,))


def add_property(gov, markaz):
    return attempt(
        """insert into catalog.property
               (owner_id, type, governorate, markaz, area_size, area_unit, location)
           values (%s, 'apartment', %s, %s, 100, 'sqm',
                   st_setsrid(st_makepoint(31.5, 30.58), 4326)::geography)""",
        (OWNER_ID, gov, markaz))


check("زوجٌ صحيحٌ يُقبل", add_property("الشرقية", "الزقازيق") is None)
# **وهذا هو ما يضيفه القيدُ المركّب**: «الزقازيق» مركزٌ حقيقي، و«الدقهلية» محافظةٌ
# حقيقية — والزوجُ كذبٌ. وقيدٌ على كلٍّ على حدةٍ يقبله.
check("ومركزٌ حقيقيٌّ في محافظةٍ حقيقيةٍ ليست له يُرفض",
      add_property("الدقهلية", "الزقازيق") == FK_VIOLATION,
      str(add_property("الدقهلية", "الزقازيق")))
check("ومحافظةٌ لا وجودَ لها تُرفض",
      add_property("محافظةٌ موهومة", "الزقازيق") == FK_VIOLATION)


print("\n=== 5. والخدمةُ تقرأ ولا تكتب ===")

svc = _connect("akar_catalog", os.environ.get("SERVICE_DB_PASSWORD", ""),
               options="-c search_path=pg_catalog")
svc.autocommit = True


def svc_try(sql):
    try:
        with svc.cursor() as c:
            c.execute(sql)
        return None
    except psycopg2.Error as exc:
        return exc.pgcode


check("تقرأ المحافظات", svc_try("select count(*) from catalog.governorate") is None)
check("وتقرأ المراكز", svc_try("select count(*) from catalog.markaz") is None)
for table in ("governorate", "markaz"):
    for priv in ("INSERT", "UPDATE", "DELETE"):
        granted = q("select has_table_privilege('akar_catalog', %s, %s)",
                    (f"catalog.{table}", priv))[0][0]
        check(f"ولا {priv} على {table}", granted is False, str(granted))

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
