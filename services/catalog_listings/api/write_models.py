"""نماذجُ الكتابة — منفصلةٌ عن نماذج القراءة بقصد.

**ولا نموذجَ كتابةٍ للعقار هنا**: العقارُ يُدرَج بـ SQL صريحٍ في
`management/commands/enter_listing.py`، لأن `location` تحتاج دالّةَ PostGIS
و`search_path` مضبوطٌ على `pg_catalog` وحده بقصد. وإرخاؤه لتَحلّ الدالّةُ
يُعيد فتح ما أُغلق، والجملةُ المؤهَّلة تحلّ المسألة في موضعها — **فتظهر
الإحداثيةُ الدقيقة في جملةٍ واحدة في المشروع كلِّه**.

`api/models.py` لا يحمل `location` ولا `entered_by` ولا `ownership_proven`،
**وغيابُها هناك هو الضمانة**: لا يصدر في أيِّ `SELECT` يبنيه مسارُ القراءة ما
لا يعرفه نموذجُه، فلا يَسقط حقلٌ في مُسلسِلٍ يكتبه أحدٌ لاحقاً.

والكتابةُ تحتاج الثلاثة، فتأخذها هنا. وجدولان لنموذجين أمرٌ مقصود لا تكرار:
**الفصلُ هو السياسة**، وتوحيدُهما يُعيد الحقولَ إلى مسار القراءة بسطرٍ واحد.

ولا يُستورَد هذا الملفُّ في `read.py` ولا في أي عرضٍ يخدم الباحث — ويحرس ذلك
اختبارٌ في `tests/test_admin_entry.py`.
"""
import uuid

from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Func, Value


class ListingDraft(models.Model):
    """`listings.listing` من جهة الكتابة.

    و`ownership_proven` لا يضبطه الإدخالُ الإداري: القاعدةُ ترفض `published`
    بدونه بقيدٍ (`listing_published_needs_proof`)، فالحقلُ هنا للقراءة والنقل
    لا للادّعاء.
    """

    DB_ALIAS = "listings"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    # **تملؤه القاعدةُ بتسلسلها**، و`db_default` هو الذي يقول ذلك لـ Django:
    # بدونه يُدرج Django عموداً صريحاً بقيمة NULL فيكسر قيدَ `not null` — وهو
    # ما حدث فعلاً، وأمسكه اختبارُ الإدخال الإداري. ومعه يُحذف العمودُ من جملة
    # الإدراج ويُستردّ في `returning`، فيعرف الأمرُ الرقمَ فورَ الحفظ.
    reference = models.TextField(
        db_default=Func(
            Value("listings.listing_reference_seq"),
            function="nextval",
            output_field=models.TextField(),
        ),
    )
    property_id = models.UUIDField()
    # إسقاطُ صفات العقار (0006): يُكتب مع الإعلان ويُرشَّح به محلياً.
    markaz = models.TextField(null=True)
    area_id = models.TextField(null=True)
    area_path = ArrayField(models.TextField(), null=True)
    property_type = models.TextField(null=True)
    rooms = models.SmallIntegerField(null=True)
    bathrooms = models.SmallIntegerField(null=True)
    finishing = models.TextField(null=True)
    floor = models.SmallIntegerField(null=True)
    area_size = models.DecimalField(max_digits=12, decimal_places=2, null=True)
    area_unit = models.TextField(null=True)
    owner_id = models.UUIDField()
    purpose = models.TextField()
    price = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.TextField()
    seller_type = models.TextField()
    ownership_proven = models.BooleanField(default=False)
    ownership_decision = models.UUIDField(null=True)
    entered_by = models.UUIDField(null=True)
    entered_at = models.DateTimeField(null=True)
    published_at = models.DateTimeField(null=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'listings"."listing'


class ListingEvent(models.Model):
    """سجلُّ ما جرى على الإعلان، داخل الحدّ. مُضافٌ فقط."""

    DB_ALIAS = "listings"

    id = models.BigAutoField(primary_key=True)
    listing_id = models.UUIDField()
    type = models.TextField()
    actor_id = models.UUIDField(null=True)
    payload = models.JSONField(default=dict)
    occurred_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'listings"."listing_event'
