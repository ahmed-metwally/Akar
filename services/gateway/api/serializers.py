"""The shapes the Gateway promises the client.

These are the contract: the schema in `contracts/openapi.yaml` is generated
from them, and the Flutter client is generated from that schema (issue #72). A
field renamed here is a field renamed in the app, which is exactly why the
check in tests/test_contract.py fails rather than warns.
"""
from rest_framework import serializers


# **ونوعُ الحساب قيمتان لا ثلاث**: `owner` و`developer`. **والباحثُ ليس نوعاً
# ثالثاً** — يتصفّح بلا حساب (MELK-0011)، ومن سجّل ليحفظ بحثَه فحسابُه `owner`،
# ودورُه يُعرف من فعله (MELK-0012). فالشاشةُ تسمّي القيمةَ «فرد» لا «مالك»:
# الاسمُ للإنسان، والقيمةُ للقاعدة.
ACCOUNT_TYPES = ("owner", "developer")


class AccountNameSerializer(serializers.Serializer):
    """الاسمُ الرباعيُّ مفصولاً كما يُخزَّن (identity/0003)."""

    given = serializers.CharField()
    father = serializers.CharField()
    grandfather = serializers.CharField()
    family = serializers.CharField()


class AccountSerializer(serializers.Serializer):
    """The account behind the current session.

    **ولا درجةَ اكتمالٍ ولا وسمَ ثقة** (MELK-0016 §4): الاسمُ ونوعُ الحساب كما
    خُزِّنا، لا حكمٌ عليهما. **والباحثُ ليس نوعاً** (MELK-0012): من لا يعرض
    شيئاً حسابُه `owner`، ودورُه يُعرف من فعله.
    """

    account_id = serializers.UUIDField(
        help_text="The account this access token belongs to.",
    )
    display_name = serializers.CharField(
        help_text="الاسمُ الرباعيُّ للعرض، مُشتقٌّ في القاعدة من الأجزاء الأربعة.",
    )
    name = AccountNameSerializer()
    account_type = serializers.ChoiceField(choices=ACCOUNT_TYPES)


class LocationSerializer(serializers.Serializer):
    """الموضعُ الدقيق للعقار — **نقطةُ المبنى**، يقع عليها الدبوس.

    وكان هذا العقدُ لا يحمل الإحداثيةَ الدقيقة أصلاً، بل مركزَ دائرةٍ مُزاحاً
    عنها (تذكرة 01). ونقضَ ذلك قرارُ مالك المنتج (٢٤ ديسمبر ٢٠٢٦).

    **وهو علنيٌّ بلا تسجيل** كبقية هذا العقد. فمن أراد حَجْبَه يوماً فالموضعُ
    حدُّ العرض هنا، لا الواجهة.
    """

    lat = serializers.FloatField(help_text="عرضُ موضع العقار.")
    lon = serializers.FloatField(help_text="طولُ موضع العقار.")


class PropertyAttributesSerializer(serializers.Serializer):
    """الخصائصُ الإلزامية الأربع. والغائبُ منها `null`، لا قيمةً مفترضة.

    الاكتمالُ يُعرض ولا يُرتِّب (MELK-0016 §4): نقصُ خاصيةٍ لا يخصم من ترتيب
    النتائج بأي صورة، وهذه الحقولُ للعرض وحده.
    """

    rooms = serializers.IntegerField(allow_null=True, help_text="عددُ الغرف.")
    bathrooms = serializers.IntegerField(allow_null=True, help_text="عددُ الحمامات.")
    finishing = serializers.CharField(allow_null=True, help_text="درجةُ التشطيب.")
    floor = serializers.IntegerField(allow_null=True, help_text="الطابق.")


class ListingSummarySerializer(serializers.Serializer):
    """الإعلانُ كما يظهر في قائمة.

    ولا حقلَ لرقم تليفونٍ هنا ولا في أي شكلٍ في هذا الملف: التواصلُ داخل المنصة
    (MELK-0008). ولا حقلَ «مستوى تحقّق»: كلُّ منشورٍ عدّى البوابةَ نفسها، ولا
    مستوياتِ ثقة (MELK-0019).
    """

    listing_id = serializers.UUIDField(help_text="معرّفُ الإعلان.")
    reference = serializers.CharField(
        help_text="رقمُ الإعلان المعلن — ستُّ خانات. يُقال في التليفون ويُبحث به.",
    )
    property_id = serializers.UUIDField(help_text="معرّفُ العقار — يثبت عبر إعلاناته.")
    purpose = serializers.CharField(help_text="بيعٌ أم إيجار.")
    price = serializers.DecimalField(max_digits=14, decimal_places=2,
                                     help_text="سعرُ الطلب المعلن.")
    published_at = serializers.DateTimeField(help_text="لحظةُ النشر.")
    markaz = serializers.CharField(help_text="مركزُ المحافظة.")
    property_type = serializers.CharField(help_text="نوعُ العقار.")
    area_size = serializers.DecimalField(max_digits=12, decimal_places=2,
                                         help_text="المساحة.")
    area_unit = serializers.CharField(help_text="وحدةُ المساحة.")
    attributes = PropertyAttributesSerializer()
    location = LocationSerializer(allow_null=True)


class ListingPageSerializer(serializers.Serializer):
    """صفحةٌ من الإعلانات، مرتَّبةٌ بالأحدث نشراً ولا شيءَ غيرُه."""

    page = serializers.IntegerField(help_text="رقمُ الصفحة، يبدأ من واحد.")
    page_size = serializers.IntegerField(help_text="عددُ العناصر في الصفحة.")
    total = serializers.IntegerField(
        help_text="عددُ الإعلانات المطابقة كلِّها، لا عددُ هذه الصفحة. "
                  "وعرضُ طول الصفحة مكانَه يقول للباحث إنّ هذا كلُّ السوق.",
    )
    has_next = serializers.BooleanField(help_text="هل بعدها صفحة.")
    items = ListingSummarySerializer(many=True)


class PricePointSerializer(serializers.Serializer):
    """واقعةُ سعرٍ مُلاحَظة بتاريخها — لا سعرَ بيعٍ مُبلَّغ (MELK-0007)."""

    price = serializers.DecimalField(max_digits=14, decimal_places=2,
                                     help_text="سعرُ الطلب عند تلك اللحظة.")
    observed_at = serializers.DateTimeField(help_text="لحظةُ الملاحظة.")


class ListingDetailSerializer(ListingSummarySerializer):
    """إعلانٌ واحد: خصائصُه الإلزامية وصورُه وتاريخُ سعر **عقاره**.

    والتاريخُ عبر إعلاناتِ العقار المتعاقبة لا عبر هذا الإعلان وحده، فإعادةُ
    النشر لا تُصفّره (MELK-0001 · MELK-0007).
    """

    photos = serializers.ListField(
        child=serializers.CharField(),
        help_text="مساراتُ صور الإعلان بترتيب عرضها.",
    )
    price_history = PricePointSerializer(many=True)


class AreaNodeSerializer(serializers.Serializer):
    """عقدةٌ في شجرة مصر الإدارية.

    **والـ slug فريدٌ داخل أبيه لا في الشجرة**: «الرياض» قريةٌ في أكثر من مركز،
    والمسارُ الكاملُ هو ما يفصلهما. فالعميلُ يبني الرابطَ من سلسلة الأسلاف لا
    من الـ slug وحدَه.
    """

    id = serializers.CharField(help_text="معرّفٌ ثابت، مثل EG13 · EG1305.")
    level = serializers.IntegerField(
        help_text="1 محافظة · 2 مركز أو قسم · 3 قرية أو شياخة · 4 تابع (لم يُملأ بعد)."
    )
    parent_id = serializers.CharField(allow_null=True)
    name_ar = serializers.CharField()
    name_en = serializers.CharField()
    slug = serializers.CharField(help_text="للرابط. فريدٌ داخل الأب لا في الشجرة.")


class AreaCountSerializer(AreaNodeSerializer):
    """عقدةٌ ومعها عددُ ما تحمله من إعلاناتٍ منشورة.

    **والعدُّ تراكميّ**: المحافظةُ تحمل ما في مراكزها وقراها، لأن كلَّ إعلانٍ
    يُعَدّ في عقدته وأسلافها.
    """

    listing_count = serializers.IntegerField()
    level_name = serializers.CharField()


class AreaTreeSerializer(serializers.Serializer):
    node = AreaNodeSerializer(allow_null=True)
    children = AreaNodeSerializer(many=True)


class AreaCountPageSerializer(serializers.Serializer):
    items = AreaCountSerializer(many=True)


class AreaShapesSerializer(serializers.Serializer):
    """مجموعةُ معالمَ GeoJSON — عقدٌ بحدودها المُبسَّطة.

    **الهندسةُ تمرّ كما هي بلا وصفِ حقول.** GeoJSON معيارٌ قائمٌ بذاته
    (RFC 7946)، ووصفُ تعشيقِ إحداثياته في OpenAPI يُنتج مخططاً لا يقرؤه أحدٌ
    ولا يحرس شيئاً — ويُكلِّف مولِّدَ العميل نوعاً لا يُستعمَل. والعميلُ يُسلِّمها
    إلى مكتبة الخرائط كما وصلت.
    """

    type = serializers.CharField()
    features = serializers.ListField(child=serializers.DictField())


# **ثابتٌ مُسمّىً لا قائمةٌ داخل الحقل**: مولّدُ العقد يسمّي النوعَ المُعدَّد
# باسم الحقل (`KindEnum`)، فحقلُ `kind` ثانٍ في السطح يجعله يُعيد تسمية الأول —
# **فرقٌ في العقد يمسّ نقطةً لم تتغيّر**. وبالثابت يُثبَّت الاسمُ في
# `ENUM_NAME_OVERRIDES`، ويبقى لكلٍّ اسمُه.
VISIT_EVENT_KINDS = (
    "page_view",
    "search",
    "listing_view",
    "save_search",
    "contact_click",
    "signup",
    "publish_start",
)


class VisitEventRequestSerializer(serializers.Serializer):
    """حدثُ تصفُّحٍ واحد كما يُرسله العميل (MELK-0051).

    **والمعرّفان اختياريّان بقصد**: أولُ زيارةٍ لا تحملهما، فيُولَّدان ويُرجَعان —
    وبإلزامهما يصير على العميل أن يَخترع معرّفاً قبل أن يَعرف شكلَه.

    **والعنوانُ ليس حقلاً هنا**: يُقرأ من الطلب في الـ Gateway، ولو قُبل من الجسم
    لصار كلُّ زائرٍ قادراً على إعلان جغرافيةٍ ليست له.
    """

    visitor_id = serializers.UUIDField(required=False, allow_null=True)
    visit_id = serializers.UUIDField(required=False, allow_null=True)
    kind = serializers.ChoiceField(choices=VISIT_EVENT_KINDS, default="page_view")
    entry_path = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    referrer_host = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    utm_source = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    utm_medium = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    utm_campaign = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    locale = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    # **ولا حقلَ موضعٍ مأذونٍ به بعد.** `geo_source = 'granted'` يلزمه شيئان لا
    # وجودَ لهما اليوم: موضعٌ في الواجهة يطلب إذنَ المتصفّح، ومسارٌ يُحوّل النقطةَ
    # إلى عقدةٍ إدارية (`catalog` لا يَعرض بحثاً بالنقطة). فلا يُعلَن في العقد
    # حقلٌ لا تستطيع المنظومةُ الوفاءَ به — وإعلانُه يجعل العميلَ يُرسل ما يُهمَل.
    # أبعادُ النيّة: ما تصفَّحه لا ما هو فيه.
    area_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    purpose = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    property_type = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    price_min = serializers.DecimalField(max_digits=14, decimal_places=2,
                                         required=False, allow_null=True)
    price_max = serializers.DecimalField(max_digits=14, decimal_places=2,
                                         required=False, allow_null=True)
    listing_reference = serializers.CharField(required=False, allow_blank=True,
                                              allow_null=True)


class VisitAckSerializer(serializers.Serializer):
    """ما يُرجَع للعميل ليحفظه ويُرسله في التالي.

    **و`session_gap_minutes` هو عمرُ كعكةِ الجلسة نفسُه** — يُرجَع بدل أن يُكتب
    في الواجهة، فيبقى المصدرُ واحداً: قيمةٌ في مخطط الخدمة (MELK-0023).
    """

    visitor_id = serializers.UUIDField()
    visit_id = serializers.UUIDField()
    session_gap_minutes = serializers.IntegerField()


# ═══ التسجيل (تذكرة #252 · #65) ═══

#: أجزاءُ الاسم أربعةٌ بقرار: `display_name` عمودٌ مولَّدٌ في القاعدة، فاسمٌ
#: كاملٌ يُرسَل نصّاً واحداً يسقط عند الإدخال لا عند العرض.
NAME_PARTS = ("given_name", "father_name", "grandfather_name", "family_name")


class RegistrationStartRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=32)
    # بصمةُ الجهاز معرّفٌ معتِمٌ لهذا المتصفّح، لا بصمةُ عتادٍ ولا تتبُّع:
    # حدُّ المعدّل «لكل رقم ولكل جهاز» شرطٌ أمنيٌّ في `ARCHITECTURE.md` §8.
    device_hash = serializers.CharField(max_length=128)


class RegistrationStartSerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()
    expires_in = serializers.IntegerField()


class RegistrationVerifyRequestSerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()
    code = serializers.CharField(max_length=16)
    given_name = serializers.CharField(max_length=64)
    father_name = serializers.CharField(max_length=64)
    grandfather_name = serializers.CharField(max_length=64)
    family_name = serializers.CharField(max_length=64)
    account_type = serializers.ChoiceField(choices=ACCOUNT_TYPES)


class RegistrationVerifySerializer(serializers.Serializer):
    account_id = serializers.UUIDField()
    access_token = serializers.CharField()
    created = serializers.BooleanField()
# ═══ رفعُ مستندِ إثبات (تذكرة #244) ═══
#
# **والأنواعُ قائمةٌ مغلقةٌ في العقد لا نصٌّ حرّ**: عميلٌ مُولَّدٌ من العقد يُخطئ
# النوعَ وقتَ الكتابة لا وقتَ الرفع، والمالكُ لا يدفع ثمنَ خطأٍ في اسم حقل.
DOCUMENT_KINDS = (
    "national_id_front",
    "national_id_back",
    "ownership_proof",
)


class EvidenceDocumentUploadSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=DOCUMENT_KINDS)
    file = serializers.FileField()


class EvidenceDocumentAckSerializer(serializers.Serializer):
    document_id = serializers.UUIDField()
    kind = serializers.CharField()
    byte_size = serializers.IntegerField()
