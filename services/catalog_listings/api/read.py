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
from django.db.models import F, Func, TextField, Value

from catalog_listings.api.models import Listing, ListingPhoto, PriceEvent, Property

PUBLISHED = "published"

# ترتيبٌ يختاره الباحث. **ولا يدخله اكتمالٌ ولا دفع** (MELK-0016 §4): ما يُعرض
# هنا حقولٌ يملكها `listings` وحدها، ولا حقلَ اكتمالٍ أو دفعٍ في النموذج أصلاً.
ORDERINGS = {
    "newest": ("-published_at", "id"),
    "price_asc": ("price", "id"),
    "price_desc": ("-price", "id"),
    # **والمساحةُ صارت ممكنة** بإسقاط `0006`، وكانت متعذّرة: فرزُها كان يستلزم
    # قراءةَ كلِّ المطابق من المخططين ثم فرزَه في الذاكرة، فيسقط الترقيم.
    "area_desc": ("-area_size_p", "id"),
    "area_asc": ("area_size_p", "id"),
}
DEFAULT_ORDERING = "newest"

# رقمُ الإعلان: ستُّ خاناتٍ عشرية. وما سواه يُقرأ اسمَ مركز.
REFERENCE = re.compile(r"^\s*(\d{6})\s*$")

# **الهمزاتُ والتاءُ المربوطةُ والألفُ المقصورةُ والمسافةُ لا تفرّق اسمين** (تذكرة 296):
# المحفوظُ «أبوكبير» والباحثُ يكتب «ابو كبير»، وكلاهما مركزٌ واحد. فيُوحَّد الطرفان
# بالقاعدة نفسها: في Python للمكتوب، وبـ`translate` في Postgres للمحفوظ.
FOLD_FROM, FOLD_TO = "أإآةى ", "اااهي"


def fold_arabic(text):
    """«أبو كبير» → «ابوكبير». ما في `FOLD_FROM` بلا مقابلٍ في `FOLD_TO` يُحذف."""
    table = {ord(c): (FOLD_TO[i] if i < len(FOLD_TO) else None) for i, c in enumerate(FOLD_FROM)}
    return text.translate(table)

# الخصائصُ الإلزامية الأربع (MELK-0016 §1). تُسقَط بأسمائها صراحةً: الغائبُ منها
# يُرسَل `null` فتكتبه الواجهةُ «غير متوفر»، ولا يُرسَل الباقي كما هو كي لا تتسرّب
# مفاتيحُ لم يُقصد عرضُها.
MANDATORY_ATTRIBUTES = ("rooms", "bathrooms", "finishing", "floor")

# معجمُ أنواع العقار هو معجمُ القاعدة (`property_type` في `0001_init.sql`)، لا
# قائمةً تُكتب في الواجهة. وقيمةٌ خارجه تُرَدّ عند الحدّ بدل أن تُرسَل استعلاماً
# يرجع فارغاً فيبدو كأن لا عقارَ من ذلك النوع.
# وصار عشرين قسماً بـMELK-0057 (`db/migrations/0016`).
PROPERTY_TYPES = frozenset({
    "apartment", "house", "villa", "building", "building_land", "farm_land",
    "shop", "pharmacy", "office", "studio", "room", "kiosk", "rest_house",
    "warehouse", "compound", "workshop", "farm", "factory", "station", "tower",
})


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
    # **دبوسٌ على الموضع الدقيق** منذ `0017` — كانت دائرةً مركزُها نقطةٌ مُزاحة.
    point = prop.location
    return {
        "property_id": str(prop.id),
        "markaz": prop.markaz,
        "property_type": prop.type,
        "area_size": str(prop.area_size),
        "area_unit": prop.area_unit,
        "attributes": _attributes(prop.attributes),
        "location": None if point is None else {"lat": point.y, "lon": point.x},
        # الموضعُ في المبنى: ما يُميِّز وحدةً من أختها على الشاشة التي يختار
        # فيها المُعلِن عقارَه بدل أن يُنشئ مكرَّراً (#34 · MELK-0015 §2).
        "floor_number": prop.floor_number,
        "unit_number": prop.unit_number,
    }


def _listing_view(listing: Listing, prop: dict | None, cover: str | None = None) -> dict:
    return {
        "listing_id": str(listing.id),
        "reference": listing.reference,
        "purpose": listing.purpose,
        "price": str(listing.price),
        "published_at": listing.published_at,
        # غلافٌ واحدٌ لا مصفوفة: البطاقةُ تعرض واحدةً، وبقيةُ الصور في التفصيل.
        #
        # **ومعرّفٌ لا مسارُ تخزين.** مسارُ التخزين تفصيلٌ داخليٌّ في `listings`،
        # ولو خرج في العقد لبنى المتصفحُ عنوانَه منه — فصار تغييرُ مكان الملفات
        # كسراً للعميل. والمعرّفُ مبهم: البوّابةُ وحدها تعرف كيف يُترجَم بايتات.
        #
        # و`None` حين لا صورةَ — لا سلسلةٌ فارغة: الغيابُ حالةٌ تُرسَم (إطارٌ بلا
        # صورة)، والفارغةُ تُمرَّر إلى `src` فتطلب الصفحةَ نفسَها من الخادم.
        "cover_photo": cover,
        # **الموافقةُ نعم/لا، والرقمُ ليس هنا** (MELK-0008، تذكرة 263): حمولةُ
        # الفهرس تصل كلَّ زائر، ووضعُ الرقم فيها هو «عرضُ الرقم للجميع عند
        # النشر» الذي رفضه القرار. فالبطاقةُ تعرف أن تعرض الزرَّ لا أن تفتحه.
        "contact_whatsapp": bool(listing.contact_whatsapp),
        **(prop or {}),
    }


def _count(raw):
    """عددٌ صحيحٌ موجب أو `None`.

    **وما ليس عدداً يُحذف من الترشيح لا يُسقط الطلب**: الرابطُ يأتي من خارجنا،
    و`?min_rooms=كثير` فيه خطأُ من كتبه لا خطأُ الباحث — فيُتجاهَل المرشِّحُ
    وحدَه وتبقى النتائج.
    """
    try:
        value = int(str(raw))
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


def _number(raw):
    """رقمٌ عشريٌّ غيرُ سالب أو `None`. كـ`_count` في سببه."""
    if raw in (None, ""):
        return None
    try:
        value = Decimal(str(raw))
    except (InvalidOperation, ValueError):
        return None
    return value if value >= 0 else None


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
    area_id=None,
    markaz=None,
    property_type=None,
    min_price=None,
    max_price=None,
    min_rooms=None,
    min_bathrooms=None,
    finishing=None,
    min_area=None,
    max_area=None,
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

    # **الترشيحُ كلُّه داخل `listings`** (0006). وكان يُقرأ معرّفُ كلِّ عقارٍ
    # يوافق المركزَ على اتصال `catalog` ثم يُرسَل `property_id in (...)` —
    # يعمل على بضع مئات، ويسقط على «الزقازيق» في سوقٍ حقيقية: قائمةٌ من عشرة
    # آلاف معرّفٍ تُبنى وتُرسَل في كل طلب. والإسقاطُ الكامل يُلغيها.
    #
    # **والعقدةُ تُرشِّح نفسَها وما تحتها** (0007): `area_path` يحمل العقدةَ
    # وأسلافَها، فصفحةُ المحافظة تعرض مراكزَها وقراها بشرطٍ واحدٍ بفهرس GIN —
    # بلا استعلامٍ تكراريٍّ على الشجرة في كل طلب.
    if area_id:
        rows = rows.filter(area_path__contains=[area_id])

    # و`markaz` النصّيُّ **مهجور** (MELK-0031): يبقى ليعمل ما بُني عليه حتى
    # ينتقل الويبُ إلى العقدة، ثم يُحذف. ولا يُجمَع مع `area_id`: من أرسل
    # العقدةَ فقد حسم المكان.
    if markaz and not area_id:
        # `icontains` لا `exact`: الباحثُ يكتب «الزقازيق» وقد يكتب «زقازيق».
        rows = rows.annotate(
            markaz_folded=Func(
                F("markaz_p"), Value(FOLD_FROM), Value(FOLD_TO), function="translate",
                output_field=TextField(),
            )
        ).filter(markaz_folded__icontains=fold_arabic(markaz))
    kind = property_type if property_type in PROPERTY_TYPES else None
    if kind:
        rows = rows.filter(property_type_p=kind)
    least_rooms, least_baths = _count(min_rooms), _count(min_bathrooms)
    if least_rooms is not None:
        # **«‎+3‎» لا «‎3‎» بالضبط**: الباحثُ عن ثلاث غرفٍ يقبل أربعاً، ومطابقةٌ
        # دقيقة تُخفي عنه ما يريده. والدقيقةُ خيارٌ يُطلب، لا الافتراض.
        rows = rows.filter(rooms_p__gte=least_rooms)
    if least_baths is not None:
        rows = rows.filter(bathrooms_p__gte=least_baths)
    if finishing:
        rows = rows.filter(finishing_p=finishing)
    low_area, high_area = _number(min_area), _number(max_area)
    if low_area is not None:
        rows = rows.filter(area_size_p__gte=low_area)
    if high_area is not None:
        rows = rows.filter(area_size_p__lte=high_area)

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

    # الخطوةُ الثالثة: غلافُ كلِّ إعلانٍ في **استعلامٍ واحد** لا نداءً لكلِّ بطاقة.
    # الترتيبُ هو ترتيبُ التفصيل نفسُه، فأولُ صفٍّ لكلِّ إعلانٍ هو غلافُه —
    # ولا تختلف صورةُ البطاقة عن أولى صور الصفحة.
    covers: dict[str, str] = {}
    for listing_id, photo_id in (
        ListingPhoto.objects.filter(listing_id__in=[l.id for l in window])
        .order_by("listing_id", "sort_order", "id")
        .values_list("listing_id", "id")
    ):
        covers.setdefault(str(listing_id), str(photo_id))

    # **وما لا يُقرأ عقارُه يسقط، ولا يُعرض نصفَه.** العقارُ يُقرأ بشرط
    # `public_listing_count > 0`، وهو إسقاطٌ يُكتب على اتصالٍ آخر — فنافذةُ
    # انحرافٍ بينهما تُنتج بطاقةً بلا مركزٍ ولا نوعٍ ولا مساحة. وبطاقةٌ نصفُها
    # فارغ تُقرأ عطباً في المنصة، وهي أسوأ من صفٍّ غائب يُصحِّحه الاستدراك.
    items = [
        _listing_view(l, props[str(l.property_id)], covers.get(str(l.id)))
        for l in window
        if str(l.property_id) in props
    ]
    return {
        "page": number,
        "page_size": size,
        "total": total,
        "has_next": has_next,
        "items": items,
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
    if prop is None:
        # كما في الخلاصة: صفحةُ إعلانٍ بلا مركزٍ ولا مساحةٍ تُقرأ عطباً. والغيابُ
        # هنا يعني انحرافَ الإسقاط، ويُصحِّحه `reconcile_listing_counts`.
        return None
    # معرّفٌ ومسارٌ معاً: الغلافُ يخرج معرّفاً كما في الخلاصة — ولو خرج هنا
    # مساراً وهناك معرّفاً لحمل الحقلُ الواحدُ معنيين بحسب المسار الذي جاء منه.
    photo_rows = list(
        ListingPhoto.objects.filter(listing_id=listing.id)
        .order_by("sort_order", "id")
        .values_list("id", "storage_path")
    )
    # على العقار مباشرةً، لا عبر إعلاناته: الإعلانُ المنتهي مخفيٌّ عن القارئ
    # المجهول بسياسته، فالمرورُ به يُسقط تاريخَه بلا خطأٍ ظاهر.
    history = (
        PriceEvent.objects.filter(property_id=listing.property_id)
        .order_by("observed_at", "id")
        .values("price", "observed_at")
    )

    view = _listing_view(
        listing,
        _property_view(prop) if prop else None,
        str(photo_rows[0][0]) if photo_rows else None,
    )
    view["photos"] = [path for _id, path in photo_rows]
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


def contact(listing_id: str) -> dict | None:
    """رقمُ واتساب لهذا الإعلان — **مسارٌ داخليٌّ لا يُوجَّه من الخارج**.

    البوّابةُ وحدها تناديه، وبعد أن تتحقّق من المصادقة (MELK-0014). وغيرُ
    المنشور لا يُفرَّق عن غير الموجود: سياسةُ القراءة تُخفيه، والفرقُ نفسُه
    معلومة.
    """
    row = (
        Listing.objects.filter(id=listing_id)
        .values_list("contact_whatsapp", "contact_whatsapp_phone")
        .first()
    )
    if row is None:
        return None
    consented, phone = row
    # القيدُ في الهجرة يمنع «أذِن بلا رقم»، وهذا الشرطُ يحرس الطرفَ الثاني:
    # لو سقط القيدُ يوماً، لا يخرج من هنا إذنٌ بلا رقمٍ يُفتح به زرٌّ فارغ.
    if not consented or not phone:
        return {"whatsapp": False, "phone": None}
    return {"whatsapp": True, "phone": phone}
