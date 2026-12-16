"""نموذجُ القراءة: ما يُقرأ من المخططين، وكيف يُجمع بينهما.

**الجمعُ إسقاطٌ محليّ لا انضمامٌ عبر الحدّ** (MELK-0022): استعلامٌ على كل اتصال،
ثم ضمٌّ في بايثون. والدوران لا يرى أحدُهما مخططَ الآخر أصلاً، فالانضمامُ ليس
خياراً مكلفاً — هو خطأُ صلاحيةٍ عند أول طلب.

**والحدودُ المكتوبة على هذه الطبقة** (تذكرة 01): لا وسيطَ سعرٍ · ولا مؤشرَ سوق ·
ولا عرضاً منزوعَ التكرار. وكلُّ واحدةٍ منها تأتي من `analytics`، وهو حدٌّ حقيقيّ
بشبكةٍ بينه وبين هنا — **فأوّلُ واحدةٍ تُطلب يسبقها التحوّلُ إلى `discovery`**،
لا سطرٌ يُضاف هنا.
"""
import re
from decimal import Decimal, InvalidOperation

from django.conf import settings

from catalog_listings.api.models import Listing, ListingPhoto, PriceEvent, Property

PUBLISHED = "published"

# ترتيبٌ يختاره الباحث. **ولا يدخله اكتمالٌ ولا دفع** (MELK-0016 §4): ما يُعرض
# هنا حقولٌ يملكها `listings` وحدها، ولا حقلَ اكتمالٍ أو دفعٍ في النموذج أصلاً.
#
# **ولا ترتيبَ بالمساحة**، وهي أشهرُ ما يُطلب بعد السعر: المساحةُ صفةُ عقارٍ
# يملكها `catalog` خلف الحدّ، وترتيبُ صفحةٍ بها يستلزم قراءةَ كلِّ المطابق من
# المخططين ثم فرزَه في الذاكرة — فيسقط الترقيمُ ويُقرأ الحدُّ كلُّه في كل طلب.
# وموضعُه `discovery` حين يُبنى، لا التفافٌ هنا.
ORDERINGS = {
    "newest": ("-published_at", "id"),
    "price_asc": ("price", "id"),
    "price_desc": ("-price", "id"),
}
DEFAULT_ORDERING = "newest"

# رقمُ الإعلان: ستُّ خاناتٍ عشرية. وما سواه يُقرأ اسمَ مركز.
REFERENCE = re.compile(r"^\s*(\d{6})\s*$")

# الخصائصُ الإلزامية الأربع (MELK-0016 §1). تُسقَط بأسمائها صراحةً: الغائبُ منها
# يُرسَل `null` فتكتبه الواجهةُ «غير متوفر»، ولا يُرسَل الباقي كما هو كي لا تتسرّب
# مفاتيحُ لم يُقصد عرضُها.
MANDATORY_ATTRIBUTES = ("rooms", "bathrooms", "finishing", "floor")

# معجمُ أنواع العقار هو معجمُ القاعدة (`property_type` في `0001_init.sql`)، لا
# قائمةً تُكتب في الواجهة. وقيمةٌ خارجه تُرَدّ عند الحدّ بدل أن تُرسَل استعلاماً
# يرجع فارغاً فيبدو كأن لا عقارَ من ذلك النوع.
PROPERTY_TYPES = frozenset(
    {"apartment", "house", "villa", "building_land", "farm_land", "shop"}
)


def _page_size(requested) -> int:
    try:
        size = int(requested)
    except (TypeError, ValueError):
        return settings.LISTING_PAGE_SIZE
    return max(1, min(size, settings.LISTING_PAGE_SIZE_MAX))


def _attributes(raw) -> dict:
    source = raw if isinstance(raw, dict) else {}
    return {key: source.get(key) for key in MANDATORY_ATTRIBUTES}


def _property_view(prop: Property) -> dict:
    point = prop.approx_center
    return {
        "property_id": str(prop.id),
        "markaz": prop.markaz,
        "property_type": prop.type,
        "area_size": str(prop.area_size),
        "area_unit": prop.area_unit,
        "attributes": _attributes(prop.attributes),
        # دائرةٌ لا دبوس، ومركزُها ليس نقطةَ المبنى.
        "approx_center": None if point is None else {"lat": point.y, "lon": point.x},
        "approx_radius_m": prop.approx_radius_m,
    }


def _listing_view(listing: Listing, prop: dict | None) -> dict:
    return {
        "listing_id": str(listing.id),
        "reference": listing.reference,
        "purpose": listing.purpose,
        "price": str(listing.price),
        "published_at": listing.published_at,
        **(prop or {}),
    }


def _money(value):
    """سعرٌ مقروءٌ من مدخلٍ حرّ. غيرُ الرقم يُهمَل ولا يُسقط البحثَ كلَّه."""
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return amount if amount >= 0 else None


def feed(
    *,
    q=None,
    purpose=None,
    markaz=None,
    property_type=None,
    min_price=None,
    max_price=None,
    sort=None,
    seller_type="owner",
    page=1,
    page_size=None,
):
    """القائمةُ المنشورة.

    **الترتيبُ بالأحدث نشراً وحدَه** — لا اكتمالَ خصائصَ ولا موضعَ مدفوع
    (MELK-0016 §4). والنموذجُ لا يحمل حقلَ اكتمالٍ ولا حقلَ دفعٍ أصلاً، فليس
    الترتيبُ امتناعاً عن قراءتهما بل غيابُهما.

    **والافتراضُ الملّاك**، وقسمُ المشاريع فهرسٌ ثانٍ صريح يُطلب باسمه
    (MELK-0012 الضابط 3). والفصلُ في الاستعلام: المرشِّحُ موضوعٌ هنا دائماً، فلا
    يسقط بنسيانِ من يكتب واجهةً جديدة.

    **والمرشِّحاتُ أربعة لا اثنان.** §ت-11 أجّل نوعَ العقار ونطاقَ السعر إلى
    طبقةٍ لاحقة، **ثم نقض مالكُ المنتج ذلك التأجيل** (15 ديسمبر 2026) مع اعتماد
    تصميم الواجهة، والنقضُ مسجَّلٌ في تذكرة 04 ونصُّها يوجب على هذا المحرّك
    دعمَهما. فالأربعةُ هنا تنفيذُ قرارٍ مسجَّل لا توسيعٌ بالانجراف.
    """
    size = _page_size(page_size)
    try:
        number = max(1, int(page))
    except (TypeError, ValueError):
        number = 1

    rows = Listing.objects.filter(status=PUBLISHED, seller_type=seller_type)
    if purpose in ("sale", "rent"):
        rows = rows.filter(purpose=purpose)

    # **صندوقٌ واحدٌ حرّ**، لأن الباحث يكتب ما يعرفه لا ما نُصنّفه: رقمَ إعلانٍ
    # سمعه في التليفون، أو اسمَ مركز. والرقمُ يُميَّز بشكله لا بخانةٍ ثانية
    # يختارها — فمن يعرف الرقم يلصقه ويصل.
    typed = (q or "").strip()
    if typed:
        as_reference = REFERENCE.match(typed)
        if as_reference:
            rows = rows.filter(reference=as_reference.group(1))
        elif not markaz:
            markaz = typed

    low, high = _money(min_price), _money(max_price)
    if low is not None:
        rows = rows.filter(price__gte=low)
    if high is not None:
        rows = rows.filter(price__lte=high)

    kind = property_type if property_type in PROPERTY_TYPES else None
    if markaz or kind:
        # الخطوةُ الأولى من الإسقاط: المركزُ والنوعُ صفتا عقارٍ يملكها `catalog`،
        # فتُقرأ معرّفاتُه على اتصاله ثم تُرشَّح بها الإعلاناتُ على اتصالها.
        narrowed = Property.objects.filter(public_listing_count__gt=0)
        if markaz:
            # `icontains` لا `exact`: الباحثُ يكتب «الزقازيق» وقد يكتب «زقازيق».
            narrowed = narrowed.filter(markaz__icontains=markaz)
        if kind:
            narrowed = narrowed.filter(type=kind)
        ids = list(narrowed.values_list("id", flat=True))
        if not ids:
            return {"page": number, "page_size": size, "total": 0,
                    "items": [], "has_next": False}
        rows = rows.filter(property_id__in=ids)

    # **العددُ الكلّي، لا عددُ الصفحة.** وكان المعروض طولَ الصفحة، فيقول الشريطُ
    # «20 إعلاناً» على صفحةٍ من خمسين — **فيُقرأ أن هذا كلُّ السوق**. ورقمٌ خاطئٌ
    # هنا أسوأ من لا رقم، لأن الباحث يبني عليه قراره بالبقاء أو الانصراف.
    total = rows.count()

    rows = rows.order_by(*ORDERINGS.get(sort or DEFAULT_ORDERING, ORDERINGS[DEFAULT_ORDERING]))
    start = (number - 1) * size
    window = list(rows[start : start + size + 1])
    has_next = len(window) > size
    window = window[:size]

    # الخطوةُ الثانية: عقاراتُ هذه الصفحة وحدها، في استعلامٍ واحد على الاتصال الآخر.
    props = {
        str(p.id): _property_view(p)
        for p in Property.objects.filter(id__in=[l.property_id for l in window])
    }
    return {
        "page": number,
        "page_size": size,
        "total": total,
        "has_next": has_next,
        "items": [_listing_view(l, props.get(str(l.property_id))) for l in window],
    }


def detail(listing_id):
    """إعلانٌ واحد، بهوية عقاره وتاريخِ سعره المُلاحَظ.

    **وتاريخُ السعر على العقار لا على الإعلان** (MELK-0001 · MELK-0007): يُقرأ
    عبر إعلاناتِ العقار المتعاقبة، فوحدةٌ عُرضت مرتين تُظهر تاريخَها كاملاً ولا
    يُصفَّر بإعادة النشر.
    """
    listing = Listing.objects.filter(id=listing_id, status=PUBLISHED).first()
    if listing is None:
        return None

    prop = Property.objects.filter(id=listing.property_id).first()
    photos = (
        ListingPhoto.objects.filter(listing_id=listing.id)
        .order_by("sort_order", "id")
        .values_list("storage_path", flat=True)
    )
    # على العقار مباشرةً، لا عبر إعلاناته: الإعلانُ المنتهي مخفيٌّ عن القارئ
    # المجهول بسياسته، فالمرورُ به يُسقط تاريخَه بلا خطأٍ ظاهر.
    history = (
        PriceEvent.objects.filter(property_id=listing.property_id)
        .order_by("observed_at", "id")
        .values("price", "observed_at")
    )

    view = _listing_view(listing, _property_view(prop) if prop else None)
    view["photos"] = list(photos)
    view["price_history"] = [
        {"price": str(row["price"]), "observed_at": row["observed_at"]}
        for row in history
    ]
    return view
