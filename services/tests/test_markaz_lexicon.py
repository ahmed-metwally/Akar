"""معجمُ المراكز: القاعدةُ تملكه، والواجهةُ نسخةٌ تُفحص — #121.

**والعطبُ الذي يُغلق هنا كذبٌ لا خطأ**: `markaz` كان نصّاً حرّاً بلا معجم،
و`web/src/lib/markaz.ts` يكتب ستةَ عشرَ اسماً في العميل. فاختلافُ إملاءٍ واحد —
«أبو كبير» مقابل «أبوكبير» — يُرجع فراغاً يُقرأ على الشاشة «لا إعلانات معروضة
بعد»، فيبحث القارئُ عن إعلاناتٍ موجودةٍ ولا يراها.

وهو نفسُ العطب الذي أصلحته التذكرة 04 في أنواع العقار حين أسندت المعجمَ إلى
القاعدة (MELK-0011 §ت-11).
"""
import os
import pathlib
import re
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


print("\n=== 1. المعجمُ في القاعدة ===")

# **والمقارنةُ على محافظةٍ بعينها منذ #136**: الجدولُ صار وطنياً (27 محافظة)،
# و`markaz.ts` قائمةُ الشرقية وحدها — فمقارنتُه بالجدول كلِّه تقارن قائمةً
# بمحافظةٍ واحدة بشجرةِ الجمهورية، وتحمرّ على 159 مركزاً صحيحاً.
rows = q("select name from catalog.markaz where governorate = 'الشرقية' order by name")
names = [r[0] for r in rows]
check("معجمُ الشرقية مزروع", len(names) >= 16, str(len(names)))
check("ولا اسمَ مكرَّرٌ فيه", len(names) == len(set(names)))

check(
    "والزقازيق فيه",
    "الزقازيق" in names,
)

print("\n=== 2. والقيدُ يجعل الخطأ مستحيلاً لا مُكتشَفاً ===")

OWNER_ID = "12100000-0000-4000-8000-000000000001"
with owner.cursor() as c:
    c.execute(
        """insert into identity.app_user (id, phone, display_name)
           values (%s, '+201000000121', 'مالكُ اختبارِ المعجم')
           on conflict (id) do nothing""",
        (OWNER_ID,),
    )


def insert_property(markaz):
    """عقارٌ بمركزٍ مُعطى. يُرجع رمزَ الخطأ أو None عند النجاح."""
    try:
        with owner.cursor() as c:
            c.execute(
                """insert into catalog.property
                       (owner_id, type, markaz, area_size, area_unit, location)
                   values (%s, 'apartment', %s, 120, 'sqm',
                           st_setsrid(st_makepoint(31.50, 30.58), 4326)::geography)
                   returning id""",
                (OWNER_ID, markaz),
            )
            return None
    except psycopg2.Error as exc:
        owner.rollback()
        return exc.pgcode


check("مركزٌ من المعجم يُقبل", insert_property("الزقازيق") is None)

# **والإملاءُ المختلف هو الحالةُ بعينها**: «أبو كبير» بمسافةٍ مقابل «أبوكبير».
# قبل هذه التذكرة كان يُخزَّن بلا شكوى، ثم لا يُرى على الشاشة أبداً.
check(
    "و«أبو كبير» بمسافةٍ تُرفض، لا تُخزَّن لتختفي",
    insert_property("أبو كبير") == FK_VIOLATION,
    str(insert_property("أبو كبير")),
)
check(
    "ومركزٌ من محافظةٍ أخرى يُرفض",
    insert_property("طنطا") == FK_VIOLATION,
)
check(
    "والفراغُ يُرفض",
    insert_property("") == FK_VIOLATION,
)

print("\n=== 3. والمعجمُ لا تكتبه الخدمة ===")

svc = _connect(
    "akar_catalog",
    os.environ.get("SERVICE_DB_PASSWORD", ""),
    options="-c search_path=pg_catalog",
)
svc.autocommit = True


def svc_try(sql):
    try:
        with svc.cursor() as c:
            c.execute(sql)
        return None
    except psycopg2.Error as exc:
        return exc.pgcode


check("دورُ catalog يقرأ المعجم", svc_try("select count(*) from catalog.markaz") is None)
check(
    "ولا يكتب فيه — المعجمُ يُعدَّل بهجرة",
    svc_try("insert into catalog.markaz (name, sort_order) values ('مركزٌ مُفتعَل', 99)")
    == DENIED,
)
check(
    "ولا يحذف منه",
    svc_try("delete from catalog.markaz where false") == DENIED,
)

# **والصلاحيةُ معلنةٌ كذلك، لا سلوكاً وحده.** الرفضُ أعلاه يأتي بـ42501 من RLS
# نفسِها — سياسةُ `for select` وحدها تمنع الإدراج ولو كانت الصلاحيةُ ممنوحة.
# فالسلوكُ لا يفرّق بين الحارسين، وصلاحيةُ إدراجٍ ممنوحةٌ اليوم تصير باباً
# مفتوحاً يومَ تُضاف سياسةُ إدراجٍ لسببٍ آخر. (نفسُ منهج `test_service_schemas`.)
for priv in ("INSERT", "UPDATE", "DELETE"):
    granted = q(
        "select has_table_privilege('akar_catalog', 'catalog.markaz', %s)", (priv,)
    )[0][0]
    check(f"ولا {priv} معلنةٌ له على المعجم", granted is False, str(granted))

print("\n=== 4. ونسخةُ الواجهة تُطابق المصدر ===")

# **ولمَ فحصٌ لا حذف**: النقطةُ `GET /api/v1/markaz` تذكرةُ عقدٍ أخرى، وحتى تنزل
# تبقى القائمةُ في العميل. والفرقُ أن اختلافَها يحمرّ **في البوابة** بدل أن يظهر
# على الشاشة فراغاً — فالنسخةُ مكشوفةٌ لا صامتة.
ts = pathlib.Path(__file__).resolve().parents[2] / "web/src/lib/markaz.ts"
raw = ts.read_text(encoding="utf-8")
block = re.search(r"SHARQIA_MARKAZ\s*=\s*\[(.*?)\]\s*as const", raw, re.S)
check("markaz.ts فيه قائمةٌ تُقرأ", block is not None)
if block:
    in_ts = re.findall(r'"([^"]+)"', block.group(1))
    check("ولا اسمَ مكرَّرٌ فيها", len(in_ts) == len(set(in_ts)))
    check(
        "وهي نفسُ معجم القاعدة اسماً اسماً",
        set(in_ts) == set(names),
        f"في الملف لا القاعدة: {sorted(set(in_ts) - set(names))} · "
        f"في القاعدة لا الملف: {sorted(set(names) - set(in_ts))}",
    )

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
