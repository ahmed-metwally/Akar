"""التابع: نصٌّ حرٌّ مطبَّعٌ للمطابقة — #146 · MELK-0034.

**والعطبُ الذي يُغلق هنا هو عطبُ MELK-0030 عائداً من بابٍ آخر**: حقلٌ حرٌّ بلا
تطبيعٍ عربيٍّ يجعل «نجع الشيخ أحمد» و«نجع الشيخ احمد» موضعين في القاعدة،
وأحدُهما لا يُرى أبداً.

**والتطبيعُ في القاعدة لا في الخدمة** عمداً: كاتبٌ واحدٌ ينسى استدعاءَه فيُخزَّن
صفٌّ لا يُطابَق — والعمودُ المُولَّد لا ينسى.
"""
import os
import psycopg2

CHECK_VIOLATION = "23514"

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


def q(sql, params=None):
    with owner.cursor() as c:
        c.execute(sql, params)
        return c.fetchall()


print("\n=== 1. التطبيعُ يجمع ما يفترقُ إملاءً ===")

# كلُّ زوجٍ هنا حالةٌ واقعيةٌ تُكتب بالوجهين في الشرقية.
PAIRS = [
    ("نجع الشيخ أحمد", "نجع الشيخ احمد", "الهمزة"),
    ("عزبة الحاجة  فاطمة", "عزبه الحاجه فاطمه", "التاء المربوطة والمسافات"),
    ("نَجْع الْعَرَب", "نجع العرب", "التشكيل"),
    ("نجـــع البقر", "نجع البقر", "التطويل"),
    ("عزبة مصطفى", "عزبه مصطفي", "الألف المقصورة"),
]
for a, b, why in PAIRS:
    same = q("select catalog.normalize_arabic(%s) = catalog.normalize_arabic(%s)", (a, b))[0][0]
    check(f"«{a}» = «{b}» ({why})", same is True)

# **والتطبيعُ للمطابقة لا للعرض**: ما كتبه المالك يبقى كما كتبه.
check(
    "ولا يطبّع التطبيعُ ما لا يجب جمعُه",
    q("select catalog.normalize_arabic('نجع البقر') = catalog.normalize_arabic('نجع الثور')")[0][0]
    is False,
)
check("والفراغُ يصير NULL لا نصّاً فارغاً", q("select catalog.normalize_arabic('   ')")[0][0] is None)

print("\n=== 2. والعمودُ مُولَّدٌ في القاعدة لا محسوبٌ في الخدمة ===")

OWNER_ID = "14600000-0000-4000-8000-000000000001"
with owner.cursor() as c:
    c.execute(
        """insert into identity.app_user
           (id, phone, given_name, father_name, grandfather_name, family_name)
           values (%s, '+201000000146', 'مالكُ اختبارِ التابع', 'أحمد', 'علي', 'متولي')
           on conflict (id) do nothing""",
        (OWNER_ID,),
    )

village = q("select markaz, name from catalog.village where markaz = 'فاقوس' limit 1")[0]


def insert_property(tabi, village_name=village[1], markaz=village[0]):
    """يُرجع (رمزُ الخطأ, القيمةُ المطبَّعة المخزَّنة)."""
    try:
        with owner.cursor() as c:
            c.execute(
                """insert into catalog.property
                       (owner_id, type, markaz, village, tabi, area_id, area_size, area_unit, location)
                   values (%s, 'apartment', %s, %s, %s,
                           (select id from catalog.admin_area where level = 2 and parent_id = 'EG007' and btrim(regexp_replace(name_ar, '^(مركز|قسم)[[:space:]]+', '')) = %s order by name_ar like 'مركز%%' desc limit 1), 120, 'sqm',
                           st_setsrid(st_makepoint(31.80, 30.73), 4326)::geography)
                   returning tabi_normalized""",
                (OWNER_ID, markaz, village_name, tabi, markaz),
            )
            return None, c.fetchone()[0]
    except psycopg2.Error as exc:
        owner.rollback()
        return exc.pgcode, None


code, stored = insert_property("نَجْع الشيخ أحمد")
check("إدخالٌ بتشكيلٍ وهمزةٍ يُقبل", code is None, str(code))
# **ولم تُستدعَ أيُّ دالةِ تطبيعٍ من التطبيق** — القاعدةُ ولّدته وحدها.
check("والمخزَّنُ مطبَّعٌ بلا تدخّلٍ من الخدمة", stored == "نجع الشيخ احمد", repr(stored))

print("\n=== 3. والحقلُ الحرُّ ليس صندوقَ ملاحظات ===")

# **حقلٌ حرٌّ بلا حدٍّ يُكتب فيه رقمُ هاتفٍ أو وصفُ عقار** — فيلتفّ على MELK-0003
# (قناةُ التواصل داخل المنصة) من بابٍ لم يُغلق.
check("ونصٌّ أطولُ من 60 يُرفض بـ23514", insert_property("ن" * 61)[0] == CHECK_VIOLATION)
check("وحرفٌ واحدٌ يُرفض", insert_property("ن")[0] == CHECK_VIOLATION)

# **والتابعُ لا يُذكر بلا قرية**: نجعٌ بلا قريةٍ عنوانٌ لا يُبلَغ.
check(
    "وتابعٌ بلا قريةٍ يُرفض بـ23514",
    insert_property("نجع العرب", village_name=None, markaz="الزقازيق")[0] == CHECK_VIOLATION,
)
check("وقريةٌ بلا تابعٍ تُقبل", insert_property(None)[0] is None)

print("\n=== 4. والتابعُ ليس وجهَ فلترةٍ ولا وحدةَ قياس ===")

# **لا جدولَ معجمٍ له**، وهذا مقصودٌ لا نقص: ما لا يُحقَّق لا يُكتب قائمةً مغلقة
# (MELK-0034). ووجودُ جدولٍ يوماً يعني أن أحداً اختلق القائمة.
exists = q("select to_regclass('catalog.tabi') is not null")[0][0]
check("ولا جدولَ معجمٍ للتوابع", exists is False)

# ولا مفتاحَ أجنبيَّ عليه — فالقيدُ وعدٌ بمجموعةٍ مغلقةٍ لا نملكها.
#
# و`attname::text` لازمٌ لا تجميل: `attname` نوعُه `name`، و`array_agg` عليه
# يُعطي `name[]`، ولا عاملَ `name[] @> text[]` في PostgreSQL — فالاستعلامُ كان
# يرفع `UndefinedFunction` قبل أن يصل إلى أيِّ تأكيد.
fks = q(
    """select count(*) from pg_constraint
       where conrelid = 'catalog.property'::regclass and contype = 'f'
         and (select array_agg(attname::text) from pg_attribute
              where attrelid = conrelid and attnum = any(conkey)) @> array['tabi']"""
)[0][0]
check("ولا مفتاحَ أجنبيَّ على العمود", fks == 0, str(fks))

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
