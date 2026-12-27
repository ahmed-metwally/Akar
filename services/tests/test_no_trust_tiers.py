"""لا تصنيفَ ثقةٍ ولا مصدرَ معلومةٍ يصل الباحث — #95 · MELK-0019.

**ولماذا مسحٌ لا تأكيدٌ على أسماء.** الفكرةُ عادت **ثلاثَ مرّاتٍ بثلاثِ صياغات**:
سلّمَ أدلةٍ بشارة (MELK-0004)، ثم محورَ ثقةٍ في المقارنة (MELK-0017 §2)، ثم
مستوياتِ مصدرٍ للمعلومة. **والصياغةُ تتغيّر والمِكانيزم واحد.** فاختبارٌ يقول
`assert "verification_level" not in body` يُغلق البابَ على الصياغة الثالثة
ويفتحه للرابعة. فالمسحُ هنا **متكرّرٌ على جسم الاستجابة كلِّه** — كلُّ مفتاحٍ
وكلُّ قيمةٍ نصّية، في أيِّ عمق — على **عائلةِ** المفردات لا على حقلٍ بعينه.

**والحدُّ المرسوم هو ما يُعرض للباحث لا ما يُحسب داخلياً** (MELK-0019): درجةُ
الحياة وتشابهُ الوجه ونتيجةُ مطابقة الاسم تبقى للمراجِع، وليست من شأن هذا الملف.

**وما يبقى مسموحاً يُختبر أنه يمرّ**، لئلا يُقرأ الرفضُ أوسعَ مما هو: «غير
متوفر» الصريحة، وإشاراتُ السوق الملاحَظة (مدةُ العرض · خفضُ السعر)، والسطرُ
الثابت. ونصُّ المالك نفسِه ليس حكمَ منصة — فلو كتب في التشطيب «تم التحقق منها»
**فذاك كلامُه**، والمسحُ يميّز حقولَ المنصة من نصِّ المُعلِن.

يحتاج Postgres نافذاً بعد `db/apply.sh`. والسيمُ هو الطبقةُ التي تُغذّي الـGateway،
كما في `test_listing_read.py` — لا الـGateway نفسُه، فسطحُه في `test_gateway.py`.
"""
import os
import re
import sys
import uuid

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "catalog_listings"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
django.setup()

import psycopg2  # noqa: E402

from _shared.db_identity import db_identity  # noqa: E402
from catalog_listings.api import read  # noqa: E402

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


# ═══════════════ عائلةُ المفردات، لا الحقلُ الواحد ═══════════════
#
# **تُكتب بالجذر لا بالصيغة**: «تحقّق» تمسك «متحقَّق» و«التحقق» و«verified»
# تمسك `verification_level` و`is_verified` و`verifiedBy`. والعربيةُ تُجرَّد من
# التشكيل قبل المطابقة، فالمشكِّلُ لا يفلت.
TIER_WORDS = (
    # الإنجليزية — أسماءُ حقولٍ غالباً
    "verif", "trust", "confidence", "credib", "reliab", "assur",
    "attested", "unconfirmed", "unverified", "provenance",
    "source_level", "evidence", "proof", "document_type", "doc_type",
    "badge", "tier", "rating", "score", "vetted", "authentic",
    # العربية — نصٌّ معروضٌ غالباً
    "تحقق", "موثق", "موثوق", "مؤكد", "مصدق", "معتمد",
    "صرح بها", "صرحها", "مستخرجة من", "تمت مراجعت", "ميدانيا",
    "درجة ثقة", "مستوى ثقة", "نوع المستند", "سند", "شارة",
)

# **ونصُّ المُعلِن ليس حكمَ منصة.** قيمُ `attributes` يكتبها المالك، فلو كتب
# «تم التحقق منها» في التشطيب فذاك كلامُه لا تصنيفُ المنصة. والمفاتيحُ تُمسح
# دائماً — فحقلٌ تضيفه المنصةُ هنا يُمسك.
OWNER_TEXT_FIELDS = ("attributes",)

_HARAKAT = re.compile(r"[\u064b-\u0652\u0670\u0640]")


def norm(s: str) -> str:
    return _HARAKAT.sub("", str(s)).replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").lower()


def sweep(node, path="$", *, in_owner_text=False):
    """يرجع كلَّ إصابةٍ من العائلة: [(المسار، الموضع، الكلمة)]."""
    hits = []
    if isinstance(node, dict):
        for k, v in node.items():
            nk = norm(k)
            for w in TIER_WORDS:
                if norm(w) in nk:
                    hits.append((f"{path}.{k}", "مفتاح", w))
            hits += sweep(
                v, f"{path}.{k}", in_owner_text=in_owner_text or k in OWNER_TEXT_FIELDS
            )
    elif isinstance(node, (list, tuple)):
        for i, v in enumerate(node):
            hits += sweep(v, f"{path}[{i}]", in_owner_text=in_owner_text)
    elif isinstance(node, str) and not in_owner_text:
        nv = norm(node)
        for w in TIER_WORDS:
            if norm(w) in nv:
                hits.append((path, "قيمة", w))
    return hits


SUF = uuid.uuid4().hex[:8]
OWNER = uuid.uuid4()
P_A, P_B = uuid.uuid4(), uuid.uuid4()
L_A, L_B, L_OLD = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


def seed():
    conn = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get(
            "MIGRATION_DB_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "")
        ),
        dbname=os.environ.get("DB_NAME", "akar"),
    )
    conn.autocommit = True
    with conn.cursor() as c:
        c.execute(
            "insert into identity.app_user (id, phone, given_name, father_name,"
            " grandfather_name, family_name) values (%s,%s,%s,'أحمد','علي','متولي')",
            (str(OWNER), f"+2012{SUF[:7]}", "مالك"),
        )
        # **وفي خصائص أحدهما نصٌّ من العائلة بيد المالك**: هذا هو الفرقُ الذي
        # يجب أن يميّزه المسح — كلامُ المُعلِن لا تصنيفُ المنصة.
        # **عُقَدٌ حقيقيةٌ من الشجرة لا نصٌّ حر** (MELK-0031): `area_id` صار إلزامياً
        # على العقار بـMELK-0044 — الإسنادُ الجغرافي شرطُ نشر. والعقدتان من مراكز
        # الشرقية: EG007003 الزقازيق · EG007014 أبوكبير.
        rows = [
            (P_A, "الزقازيق", "EG007003", 160,
             '{"rooms":3,"finishing":"تشطيب كامل تم التحقق منه"}'),
            (P_B, "أبوكبير", "EG007014", 120, "{}"),
        ]
        AREA_OF, MARKAZ_OF = {}, {}
        for pid, markaz, area_id, area, attrs in rows:
            AREA_OF[pid], MARKAZ_OF[pid] = area_id, markaz
            c.execute(
                "insert into catalog.property (id, owner_id, type, markaz, area_id,"
                " area_size, area_unit, location, approx_radius_m, attributes,"
                " public_listing_count)"
                " values (%s,%s,'apartment',%s,%s,%s,'sqm',"
                " st_point(31.5,30.58)::geography, 500, %s::jsonb, 1)",
                (str(pid), str(OWNER), markaz, area_id, area, attrs),
            )
        # إعلانٌ سابقٌ منتهٍ على نفس العقار: تاريخُ السعر يُقرأ منه في `detail`.
        c.execute(
            # **والمنشورُ يحمل إسنادَه**: قيدا `listing_published_has_area` و
            # `listing_published_has_projection` يوجبان `area_id` و`area_path`
            # و`markaz` و`property_type` على كل منشور (MELK-0044).
            "insert into listings.listing (id, property_id, owner_id, purpose, price,"
            " status, published_at, seller_type, ownership_proven, area_id, area_path,"
            " markaz, property_type) values"
            " (%s,%s,%s,'sale',1700000,'published', now() - interval '90 day','owner',"
            " true,'EG007003',%s,'الزقازيق','apartment')",
            (str(L_OLD), str(P_A), str(OWNER), ["EG007003", "EG007"]),
        )
        c.execute(
            # **مؤرشفٌ بسبب، لا «منتهي المدة»**: `expired` لم تعد قيمةً في
            # `listings.listing_status` (listings/0009) — المنتهي يُخفى، والمنتهي
            # الذي له `ended_at` مؤرشفٌ، والأرشفةُ لا تكون بغير سبب.
            "update listings.listing set status='archived',"
            " archive_reason='withdrawn',"
            " ended_at = now() - interval '60 day' where id=%s",
            (str(L_OLD),),
        )
        for lid, pid, price, days in ((L_A, P_A, 1500000, 3), (L_B, P_B, 950000, 1)):
            c.execute(
                "insert into listings.listing (id, property_id, owner_id, purpose, price,"
                " status, published_at, seller_type, ownership_proven, area_id,"
                " area_path, markaz, property_type) values"
                " (%s,%s,%s,'sale',%s,'published', now() - make_interval(days => %s),"
                " 'owner', true, %s, %s, %s, 'apartment')",
                (str(lid), str(pid), str(OWNER), price, days,
                 AREA_OF[pid], [AREA_OF[pid], "EG007"], MARKAZ_OF[pid]),
            )
    conn.close()


seed()

print("\n=== 1. مسحُ جسم الاستجابة على كل سطحٍ قائم ===")

with db_identity():
    bodies = {
        "قائمةُ التصفّح": read.feed(page_size=50),
        "القائمةُ مُرشَّحةً بالمركز والنوع والسعر": read.feed(
            markaz="الزقازيق", property_type="apartment", min_price=1, max_price=9_000_000
        ),
        "فهرسُ المشاريع": read.feed(seller_type="developer", page_size=50),
        "صفحةُ العقار": read.detail(str(L_A)),
        "صفحةُ عقارٍ بلا خصائص": read.detail(str(L_B)),
    }

for label, body in bodies.items():
    hits = sweep(body)
    check(f"{label} — لا تصنيفَ ثقةٍ ولا مصدرَ معلومة", not hits, f"إصابات: {hits[:3]}")

print("\n=== 2. والمسحُ نفسُه يمسك الصياغةَ الرابعة، لا الثالثة وحدها ===")

# **برهانٌ على أن المسحَ ليس تأكيداً فارغاً**: أربعُ صياغاتٍ لم تُكتب في أيِّ
# قرار، ثلاثٌ منها بأسماءٍ لم تُذكر في #95 أصلاً — كلُّها تُمسك.
for shape in (
    {"items": [{"listing_id": "x", "source_level": "declared_by_owner"}]},
    {"items": [{"listing_id": "x", "listingConfidence": 0.8}]},
    {"items": [{"listing_id": "x", "note": "مستخرجة من مستند"}]},
    {"items": [{"listing_id": "x", "nested": {"deep": {"trustBadge": "gold"}}}]},
):
    key = next(iter(shape["items"][0].keys() - {"listing_id"}))
    check(f"يُمسك `{key}`", bool(sweep(shape)))

check(
    "ولا يُمسك ما لا إصابةَ فيه",
    not sweep({"items": [{"listing_id": "x", "price": "1500000", "markaz": "الزقازيق"}]}),
)

print("\n=== 3. وما يبقى مسموحاً يمرّ ===")

check(
    "«غير متوفر» الصريحة تمرّ",
    not sweep({"items": [{"listing_id": "x", "floor": "غير متوفر"}]}),
)
check(
    "وإشاراتُ السوق الملاحَظة تمرّ",
    not sweep({"items": [{"days_on_market": 41, "price_drop_count": 2, "gap_to_median_pct": -7}]}),
)
# **والسطرُ الثابت يُمسك عمداً ولا يُستثنى.** فيه «مُتحقَّقة»، وهو من العائلة
# نصّاً. ولو استُثني بقاعدةٍ لصار الاستثناءُ بابَ العودة: يكفي أن تُكتب الصياغةُ
# الرابعة بصيغته لتمرّ. فموضعُه **الواجهة** لا جسمُ الاستجابة — نصٌّ ثابتٌ في
# العميل، لا حقلٌ يرسله الخادم. وهذا ما تعنيه «سطرٌ لا محور».
check(
    "والسطرُ الثابت من العائلة نصّاً — فموضعُه الواجهةُ لا جسمُ الاستجابة",
    bool(sweep({"notice": "كل العقارات المنشورة على MELK مُتحقَّقة بنفس الشرط"})),
)
check(
    "ونصُّ المالك في الخصائص ليس حكمَ منصة",
    not sweep({"items": [{"attributes": {"finishing": "تشطيب كامل تم التحقق منه"}}]}),
)
check(
    "لكنَّ حقلاً تضيفه المنصةُ داخل الخصائص يُمسك",
    bool(sweep({"items": [{"attributes": {"verification_level": "high"}}]})),
)

print("\n=== 4. ولا ترتيبَ ولا ترجيحَ بحالة التحقق ===")

with db_identity():
    order = [i["listing_id"] for i in read.feed(page_size=50)["items"]]
check(
    "الترتيبُ بالأحدث نشراً: B قبل A",
    order.index(str(L_B)) < order.index(str(L_A)),
    f"الترتيب: {order[:4]}",
)

# **ولا تباينَ في حالة التحقق بين المنشورات أصلاً**، وهذا أقوى من أيِّ ترتيب:
# القاعدةُ تمنع نشرَ إعلانٍ بلا دليلِ ملكية، فلا يوجد بين ما يراه الباحثُ
# إعلانٌ «أقلُّ تحقُّقاً» ليُرتَّب به. فالغيابُ بنيويٌّ لا امتناعٌ عن العرض.
conn = psycopg2.connect(
    host=os.environ.get("DB_HOST", "localhost"),
    port=os.environ.get("DB_PORT", "5433"),
    user=os.environ.get("MIGRATION_DB_USER", "postgres"),
    password=os.environ.get("MIGRATION_DB_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "")),
    dbname=os.environ.get("DB_NAME", "akar"),
)
conn.autocommit = True
with conn.cursor() as c:
    c.execute(
        "select count(*) from listings.listing"
        " where status = 'published' and ownership_proven is not true"
    )
    check("ولا منشورٌ بلا دليلِ ملكية — فلا تباينَ يُرتَّب به", c.fetchone()[0] == 0)
conn.close()

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
