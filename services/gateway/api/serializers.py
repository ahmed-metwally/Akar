"""The shapes the Gateway promises the client.

These are the contract: the schema in `contracts/openapi.yaml` is generated
from them, and the Flutter client is generated from that schema (issue #72). A
field renamed here is a field renamed in the app, which is exactly why the
check in tests/test_contract.py fails rather than warns.
"""
from rest_framework import serializers


class AccountSerializer(serializers.Serializer):
    """The account behind the current session."""

    account_id = serializers.UUIDField(
        help_text="The account this access token belongs to.",
    )


class ApproxCenterSerializer(serializers.Serializer):
    """مركزُ دائرةِ العرض — **لا نقطةُ المبنى**.

    الإحداثيةُ الدقيقة غيرُ محمولةٍ في هذا العقد أصلاً: لا محجوبةً ولا غيرَ
    معروضة. والمركزُ مُزاحٌ عن المبنى إزاحةً عشوائية تُحسب مرةً في `catalog`،
    لأن دائرةً مركزُها المبنى تكشفه أيّاً كان نصفُ قطرها.
    """

    lat = serializers.FloatField(help_text="عرضُ مركز الدائرة المُزاح.")
    lon = serializers.FloatField(help_text="طولُ مركز الدائرة المُزاح.")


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
    approx_center = ApproxCenterSerializer(allow_null=True)
    approx_radius_m = serializers.IntegerField(help_text="نصفُ قطر دائرة العرض بالمتر.")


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
