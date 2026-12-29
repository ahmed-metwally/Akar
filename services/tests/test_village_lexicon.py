"""معجمُ القرى: المفتاحُ مركّبٌ لأن الاسم وحده يخلط المواضع — #143.

**والعطبُ الذي يُغلق هنا إسنادُ عقارٍ إلى موضعٍ ليس موضعه.** في الشرقية ثلاثةُ
أسماءٍ مكرَّرة بين مراكز مختلفة — **الرياض · الحماديين · الروضة** — فمفتاحٌ على
اسم القرية وحده يقبل «الرياض» تحت أيّ مركزٍ كان، ويُخزَّن بلا شكوى.

وهو صنفُ العطب نفسُه الذي كُتب MELK-0030 لأجله: لا يسقط بصوت، بل يُرجع للباحث
نتيجةً في مكانٍ آخر — أو فراغاً يُقرأ «لا إعلانات معروضة بعد».

والقريةُ **عنوانٌ لا مقياس** (MELK-0033): لا وسيطَ عليها ولا مؤشرَ ولا إشعار.
"""
import os
import psycopg2

FK_VIOLATION = "23503"
DENIED = "42501"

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
        user=user,
        password=password,
        dbname=os.environ.get("DB_NAME", "akar"),
        **kw,
    )


owner = _connect("postgres", os.environ.get("POSTGRES_PASSWORD", ""))
owner.autocommit = True


def q(sql, params=None):
    with owner.cursor() as c:
        c.execute(sql, params)
        return c.fetchall()


print("\n=== 1. المعجمُ مزروعٌ ومطابقٌ للرقم الرسمي ===")

total = q("select count(*) from catalog.village")[0][0]
# **509 هو الرقم الرسمي المنشور لعدد قرى المحافظة**، وهو ما سمح بزرع المصدر:
# لم تُقبل القائمةُ لأنها متاحة، بل لأن عددَها طابق المنشور بالضبط.
check("عددُ القرى 509 كالرقم الرسمي", total == 509, str(total))

mk = q("select count(distinct markaz) from catalog.village")[0][0]
check("موزَّعةً على 13 مركزاً", mk == 13, str(mk))

# والشياخاتُ الحضرية ليست قرى، فلا تدخل: قسما الزقازيق وأقسامُ المدن غائبةٌ قصداً.
urban = q(
    "select count(*) from catalog.village where markaz in "
    "('الصالحية الجديدة','القرين','القنايات','العاشر من رمضان')"
)[0][0]
check("ولا شياخةَ حضريةٍ دخلت المعجم", urban == 0, str(urban))

print("\n=== 2. والعاشر من رمضان دخل معجمَ المراكز ===")

# **MELK-0013 يمنع أي قيدٍ جغرافي على النشر**، وغيابُه كان يمنع مالكاً هناك من
# الإعلان أصلاً. وكونُه سوقاً أوّلياً يُفصل في التحليل شأنٌ آخر (MELK-0016).
present = q(
    "select exists (select 1 from catalog.markaz where name = 'العاشر من رمضان')"
)[0][0]
check("العاشر من رمضان في catalog.markaz", present is True)

print("\n=== 3. والمفتاحُ المركّب يمنع الخلط، لا يكتشفه ===")

OWNER_ID = "14300000-0000-4000-8000-000000000001"
with owner.cursor() as c:
    c.execute(
        """insert into identity.app_user
           (id, phone, given_name, father_name, grandfather_name, family_name)
           values (%s, '+201000000143', 'مالكُ اختبارِ القرى', 'أحمد', 'علي', 'متولي')
           on conflict (id) do nothing""",
        (OWNER_ID,),
    )


def insert_property(markaz, village):
    """عقارٌ بمركزٍ وقريةٍ مُعطَيين. يُرجع رمزَ الخطأ أو None عند النجاح."""
    try:
        with owner.cursor() as c:
            c.execute(
                """insert into catalog.property
                       (owner_id, type, markaz, village, area_id, area_size, area_unit, location)
                   values (%s, 'apartment', %s, %s,
                           (select id from catalog.admin_area where level = 2 and parent_id = 'EG007' and btrim(regexp_replace(name_ar, '^(مركز|قسم)[[:space:]]+', '')) = %s order by name_ar like 'مركز%%' desc limit 1), 120, 'sqm',
                           st_setsrid(st_makepoint(31.50, 30.58), 4326)::geography)
                   returning id""",
                (OWNER_ID, markaz, village, markaz),
            )
            return None
    except psycopg2.Error as exc:
        owner.rollback()
        return exc.pgcode


pair = q(
    "select markaz, name from catalog.village where markaz = 'أبوكبير' order by name limit 1"
)[0]
check("قريةٌ في مركزها تُقبل", insert_property(pair[0], pair[1]) is None)

# **وهذا الفحصُ هو سببُ وجود المفتاح المركّب.** الاسمُ موجودٌ في المعجم، لكنه
# ليس في هذا المركز — ومفتاحٌ على الاسم وحده كان يقبله صامتاً.
dup = q(
    """select v1.markaz, v2.markaz, v1.name
       from catalog.village v1 join catalog.village v2
         on v1.name = v2.name and v1.markaz <> v2.markaz
       order by v1.name limit 1"""
)
check("ويوجد فعلاً اسمٌ مكرَّرٌ بين مركزين", len(dup) == 1, str(dup))
if dup:
    home, other, name = dup[0]
    # **الصفُّ الذي كان يمرّ**: الاسمُ في المعجم ومقبولٌ تحت مركزيه، فيُسند
    # تحت مركزٍ ثالثٍ لا يملكه — ويُخزَّن بلا شكوى لو كان المفتاحُ على الاسم وحده.
    third = q(
        "select name from catalog.markaz where name not in (%s, %s) limit 1",
        (home, other),
    )[0][0]
    code = insert_property(third, name)
    check(f"و«{name}» تحت «{third}» يُرفض بـ23503", code == FK_VIOLATION, str(code))
    check(f"وتحت «{home}» الذي يملكها تُقبل", insert_property(home, name) is None)

# **والفراغُ مقبولٌ قصداً**: `match simple` تقبل الصفَّ متى كان أحدُ العمودين
# فارغاً — ومدينةُ الزقازيق وأقسامُها لا قريةَ لها، فإلزامُه يمنع نشراً حضرياً.
check("ومركزٌ بلا قرية يُقبل", insert_property("الزقازيق", None) is None)

# واسمٌ مخترَعٌ يُرفض — نصٌّ حرٌّ ممنوعٌ كما في المراكز.
check(
    "واسمٌ ليس في المعجم يُرفض بـ23503",
    insert_property("أبوكبير", "قريةٌ لا وجود لها") == FK_VIOLATION,
)

print("\n=== 4. والخدمةُ تقرأ ولا تكتب ===")

svc = _connect("akar_catalog", os.environ.get("SERVICE_DB_PASSWORD", ""))


def svc_try(sql):
    try:
        with svc.cursor() as c:
            c.execute(sql)
            svc.commit()
            return None
    except psycopg2.Error as exc:
        svc.rollback()
        return exc.pgcode


with svc.cursor() as c:
    c.execute("select count(*) from catalog.village")
    check("الخدمةُ تقرأ المعجم", c.fetchone()[0] == 509)

check(
    "ولا تُدرج فيه",
    svc_try("insert into catalog.village (markaz, name) values ('أبوكبير','دسٌّ')")
    is not None,
)
check(
    "ولا تحذف منه",
    svc_try("delete from catalog.village where markaz = 'أبوكبير'") is not None,
)

# **والصلاحيةُ معلنةٌ كذلك، لا سلوكاً وحده** — نفسُ منهج `test_markaz_lexicon` §3:
# الرفضُ أعلاه قد يأتي من RLS، وصلاحيةُ إدراجٍ ممنوحةٌ اليوم تصير باباً مفتوحاً
# يومَ تُضاف سياسةُ إدراجٍ لسببٍ آخر. فيُفحص الحارسان منفصلين.
for priv in ("insert", "update", "delete"):
    granted = q(
        "select has_table_privilege('akar_catalog', 'catalog.village', %s)", (priv,)
    )[0][0]
    check(f"ولا {priv} معلنةٌ له على المعجم", granted is False, str(granted))

rls = q(
    "select relrowsecurity, relforcerowsecurity from pg_class "
    "where oid = 'catalog.village'::regclass"
)[0]
check("وRLS مفعَّلةٌ ومفروضة", rls == (True, True), str(rls))

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
