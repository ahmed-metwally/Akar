"""نموذجُ القراءة: ما يُقرأ من المخططين، وكيف يُجمع بينهما.

**الجمعُ إسقاطٌ محليّ لا انضمامٌ عبر الحدّ** (MELK-0022): استعلامٌ على كل اتصال،
ثم ضمٌّ في بايثون. والدوران لا يرى أحدُهما مخططَ الآخر أصلاً، فالانضمامُ ليس
خياراً مكلفاً — هو خطأُ صلاحيةٍ عند أول طلب.

**والحدودُ المكتوبة على هذه الطبقة** (تذكرة 01): لا وسيطَ سعرٍ · ولا مؤشرَ سوق ·
ولا عرضاً منزوعَ التكرار. وكلُّ واحدةٍ منها تأتي من `analytics`، وهو حدٌّ حقيقيّ
بشبكةٍ بينه وبين هنا — **فأوّلُ واحدةٍ تُطلب يسبقها التحوّلُ إلى `discovery`**،
لا سطرٌ يُضاف هنا.
"""
from decimal import Decimal, InvalidOperation

from django.conf import settings

from catalog_listings.api.models import Listing, ListingPhoto, PriceEvent, Property

PUBLISHED = "published"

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
        # الموضعُ في المبنى: ما يُميِّز وحدةً من أختها على الشاشة التي يختار
        # فيها المُعلِن عقارَه بدل أن يُنشئ مكرَّراً (#34 · MELK-0015 §2).
        "floor_number": prop.floor_number,
        "unit_number": prop.unit_number,
    }


def _listing_view(listing: Listing, prop: dict | None) -> dict:
    return {
        "listing_id": str(listing.id),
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
    purpose=None,
    markaz=None,
    property_type=None,
    min_price=None,
    max_price=None,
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
            narrowed = narrowed.filter(markaz=markaz)
        if kind:
            narrowed = narrowed.filter(type=kind)
        ids = list(narrowed.values_list("id", flat=True))
        if not ids:
            return {"page": number, "page_size": size, "items": [], "has_next": False}
        rows = rows.filter(property_id__in=ids)

    rows = rows.order_by("-published_at", "id")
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


def properties_in_building(building_id: str) -> dict:
    """عقاراتُ مبنىً واحد — الشاشةُ التي يقع فيها فعلُ إزالة التكرار.

    **وهي الأصلُ البيانيُّ الأول** (MELK-0015 §2): اختيارُ المُعلِن عقاراً
    موجوداً بدل إنشاء جديدٍ هو إزالةُ التكرار نفسُها. فالترتيبُ بالطابق ثم
    الوحدة — كما يقرأ إنسانٌ لوحةَ مبنى — لا بتاريخ إدخال.

    **ولا يُرشَّح بالنشر هنا**: المُعلِن يبحث عن **عقاره**، وعقارُه قد لا يكون
    معروضاً. فترشيحُ غير المنشور يُخفيه عنه فيُنشئ مكرَّراً — وهو العطبُ الذي
    وُجدت هذه الشاشةُ لمنعه.
    """
    rows = (
        Property.objects.filter(building_id=building_id)
        .order_by("floor_number", "unit_number", "id")
    )
    return {"items": [_property_view(p) for p in rows]}
