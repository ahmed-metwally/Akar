"""معجمُ المراكز: القاعدةُ تملكه، والواجهةُ نسخةٌ تُفحص — #121.

**والعطبُ الذي يُغلق هنا كذبٌ لا خطأ**: `markaz` كان نصّاً حرّاً بلا معجم،
و`web/src/lib/markaz.ts` يكتب ستةَ عشرَ اسماً في العميل. فاختلافُ إملاءٍ واحد —
«أبو كبير» مقابل «أبوكبير» — يُرجع فراغاً يُقرأ على الشاشة «لا إعلانات معروضة
بعد»، فيبحث القارئُ عن إعلاناتٍ موجودةٍ ولا يراها.

وهو نفسُ العطب الذي أصلحته التذكرة 04 في أنواع العقار حين أسندت المعجمَ إلى
القاعدة (MELK-0011 §ت-11).
"""
import os
import psycopg2

FK_VIOLATION = "23503"
CHECK_VIOLATION = "23514"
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

rows = q("select name from catalog.markaz order by name")
names = [r[0] for r in rows]
check("جدولُ catalog.markaz موجودٌ ومزروع", len(names) >= 16, str(len(names)))
check("ولا اسمَ مكرَّرٌ فيه", len(names) == len(set(names)))

check(
    "والزقازيق فيه",
    "الزقازيق" in names,
)

print("\n=== 2. والقيدُ يجعل الخطأ مستحيلاً لا مُكتشَفاً ===")

OWNER_ID = "12100000-0000-4000-8000-000000000001"
with owner.cursor() as c:
    c.execute(
        """insert into identity.app_user
           (id, phone, given_name, father_name, grandfather_name, family_name)
           values (%s, '+201000000121', 'مالكُ اختبارِ المعجم', 'أحمد', 'علي', 'متولي')
           on conflict (id) do nothing""",
        (OWNER_ID,),
    )


def insert_property(markaz, area_id="EG007014"):
    """عقارٌ بمركزٍ وعقدةٍ مُعطَيين. يُرجع (رمزَ الخطأ، المركزَ المخزَّن)."""
    try:
        with owner.cursor() as c:
            c.execute(
                """insert into catalog.property
                       (owner_id, type, markaz, area_id, area_size, area_unit, location)
                   values (%s, 'apartment', %s, %s, 120, 'sqm',
                           st_setsrid(st_makepoint(31.50, 30.58), 4326)::geography)
                   returning markaz""",
                (OWNER_ID, markaz, area_id),
            )
            return None, c.fetchone()[0]
    except psycopg2.Error as exc:
        owner.rollback()
        return exc.pgcode, None


# **والضمانُ انتقل من المعجم إلى العقدة** (`catalog/0019` · MELK-0038): الاسمُ
# يُشتقّ من `area_id`، وما يخالفه يُرفض. فالخطأُ ما زال مستحيلاً — لكن في مصر
# كلِّها، لا في معجم الشرقية وحدَها.
check("مركزٌ يوافق عقدتَه يُقبل", insert_property("أبوكبير")[0] is None)

# **والإملاءُ المختلف هو الحالةُ بعينها**: «أبو كبير» بمسافةٍ مقابل «أبوكبير».
# قبل #121 كان يُخزَّن بلا شكوى، ثم لا يُرى على الشاشة أبداً.
check(
    "و«أبو كبير» بمسافةٍ تُرفض، لا تُخزَّن لتختفي",
    insert_property("أبو كبير")[0] == CHECK_VIOLATION,
    str(insert_property("أبو كبير")),
)
check(
    "ومركزٌ صحيحٌ على عقدةِ مركزٍ آخر يُرفض",
    insert_property("الزقازيق")[0] == CHECK_VIOLATION,
)

# **وMELK-0038 فتح ما كان مغلقاً**: مركزٌ خارج الشرقية يُنشَر بعقدته. وكان
# `property_markaz_fk` يُسقطه — «معجمٌ محصورٌ يمنع نشراً».
tanta = q(
    "select id from catalog.admin_area where level = 2 and name_ar = 'مركز طنطا'"
)
check("وعقدةُ مركز طنطا في الشجرة", len(tanta) == 1, str(tanta))
if tanta:
    check(
        "ومركزٌ من محافظةٍ أخرى بعقدته يُقبل",
        insert_property("طنطا", tanta[0][0])[0] is None,
    )
    check(
        "وطنطا على عقدة أبوكبير تُرفض",
        insert_property("طنطا")[0] == CHECK_VIOLATION,
    )

# **والفراغُ يُملأ من العقدة لا يُخزَّن فراغاً**: لا اسمَ يُكتب بيدٍ أصلاً.
code, stored = insert_property("")
check("والفراغُ يُملأ من العقدة", code is None and stored == "أبوكبير", f"{code} {stored!r}")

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

# ═══════ §4 حُذف — نزلت نقطةُ العقد ═══════
#
# **وMELK-0030 نفسه أمر بحذفه**: «وحين تنزل [نقطةُ العقد]، يُحذف `markaz.ts`
# ويُحذف معه فحصُ §4». وقد نزلت أوسعَ مما تَوقَّع القرار — لا `GET /api/v1/markaz`
# بالمراكز الستةَ عشرَ، بل `GET /api/v1/areas` بشجرة مصر كلِّها من المصدر الرسمي
# (MELK-0038 · MELK-0040). فحُذف `web/src/lib/markaz.ts`، وحُذف فحصُه هنا.
#
# وما كان §4 يحرسه لم يَعُد له موضع: الواجهةُ لم تعد نسخةً تُقارَن، بل تقرأ
# الشجرةَ من العقد وترشِّح بمعرّفٍ من `pcode` لا باسمٍ يُملى — فاختلافُ الإملاء
# الذي وُضع الفحصُ له لا يمكن أن يقع أصلاً.
#
# وأقسامُ 1 و2 و3 أعلاه باقيةٌ كما هي: معجمُ `catalog.markaz` وملكيتُه وقيدُه
# وحدودُ صلاحياته — وهي حكمُ MELK-0030 لا آليةُ نسخته في العميل.

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
