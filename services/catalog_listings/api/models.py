"""نماذجُ وحدة `catalog` + `listings`.

كلُّها `managed = False`: السكيمةُ يملكها SQL المكتوب بيد في
`db/catalog/migrations` و`db/listings/migrations`، وDjango لا يُنشئ ولا يُعدّل
ولا يحذف جدولاً هنا (`.scratch/00-product-spec/spec.md` §ت-2).

وأسماءُ الجداول **مؤهَّلةٌ بمخططها**: `search_path` مضبوطٌ على `pg_catalog`
وحده، فلا يُحلّ اسمٌ غيرُ مؤهَّل إلى جدول خدمةٍ أخرى بالصدفة.

و`DB_ALIAS` يقرؤه `config/routers.py`: لكلِّ مخططٍ اتصالُه بدوره.
"""
from django.contrib.gis.db import models as gis
from django.contrib.postgres.fields import ArrayField
from django.db import models


class Property(models.Model):
    """العقارُ كيانٌ مستقلٌّ عن الإعلان (MELK-0001)، و`catalog` يملكه.

    **والإحداثيةُ الدقيقةُ تُقرَأ وتُعرَض منذ `0017`.** كان الحقلُ غائباً عن
    هذا النموذج عمداً، وغيابُه هو الضمانة (تذكرة 01: «ما لا يُحمَل لا
    يُسرَّب»). ونقضَ ذلك قرارُ مالك المنتج (٢٤ ديسمبر ٢٠٢٦): دبوسٌ على الموضع
    الدقيق لا دائرةٌ حوله.

    **والضمانةُ التي سقطت كانت بنيوية**، فما يحلّ محلَّها يجب أن يكون بنيوياً
    كذلك إن أُريد حَجْبُ الموضع يوماً: شرطٌ عند حدِّ العرض يُسقط الحقل، لا سطرُ
    `fields` في مُسلسِلٍ ينساه ثاني من يكتب مُسلسِلاً.
    """

    DB_ALIAS = "default"

    id = models.UUIDField(primary_key=True)
    owner_id = models.UUIDField()
    type = models.TextField()
    markaz = models.TextField()
    area_size = models.DecimalField(max_digits=12, decimal_places=2)
    area_unit = models.TextField()
    # الموضعُ الدقيق — ما يقع عليه الدبوس.
    location = gis.PointField(geography=True, srid=4326, null=True)
    # مهجورٌ ويساوي `location` منذ `0017`. يبقى في النموذج لأن العمودَ باقٍ،
    # ولا يُقرأ في أيِّ عرض.
    approx_center = gis.PointField(geography=True, srid=4326, null=True)
    approx_radius_m = models.IntegerField()
    attributes = models.JSONField()
    public_listing_count = models.SmallIntegerField()

    # **المبنى، والموضعُ فيه** (#34). و`null` مقصودةٌ لا ناقصة: فيلّا أو أرضٌ
    # أو عقارٌ لم يجد صاحبُه مبناه بعد.
    building_id = models.UUIDField(null=True)
    floor_number = models.IntegerField(null=True)
    unit_number = models.TextField(null=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'catalog"."property'


class Listing(models.Model):
    """الإعلان. و`property_id` **معرّفٌ مجرّد لا مفتاحٌ أجنبيّ في الـ ORM**.

    المفتاحُ قائمٌ في القاعدة، لكنّ حقلَ علاقةٍ هنا يُغري Django بانضمامٍ عبر
    الحدّ — وهو ما يمنعه MELK-0022 ويمنعه الدورُ نفسه بصلاحياته. فالقراءةُ عبر
    الحدّ إسقاطٌ محليّ يكتبه `read.py` صراحةً.
    """

    DB_ALIAS = "listings"

    id = models.UUIDField(primary_key=True)
    # رقمُ الإعلان المعلن: ستُّ خاناتٍ تُقال في التليفون. وهو غيرُ المعرّف —
    # هذا للناس وذاك للنظام.
    reference = models.TextField()
    # إسقاطُ صفات العقار (0006): يُرشَّح ويُرتَّب بها داخل `listings` وحدَها.
    # **والمعروضُ على البطاقة يبقى من العقار**: هذه للاستعلام لا للعرض، فنسختان
    # تُعرضان تختلفان يوماً ما — وما يراه الباحث يجب أن يكون المصدر.
    markaz_p = models.TextField(db_column="markaz", null=True)
    # عقدةُ الشجرة ومسارُها (0007): المرشِّحُ الجغرافيُّ كلُّه يقوم عليهما.
    area_id = models.TextField(null=True)
    area_path = ArrayField(models.TextField(), null=True)
    property_type_p = models.TextField(db_column="property_type", null=True)
    rooms_p = models.SmallIntegerField(db_column="rooms", null=True)
    bathrooms_p = models.SmallIntegerField(db_column="bathrooms", null=True)
    finishing_p = models.TextField(db_column="finishing", null=True)
    floor_p = models.SmallIntegerField(db_column="floor", null=True)
    area_size_p = models.DecimalField(db_column="area_size", max_digits=12,
                                      decimal_places=2, null=True)
    property_id = models.UUIDField()
    owner_id = models.UUIDField()
    purpose = models.TextField()
    price = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.TextField()
    seller_type = models.TextField()
    published_at = models.DateTimeField(null=True)
    created_at = models.DateTimeField()

    # موافقةُ المالك على واتساب (تذكرة 263). والرقمُ في `identity` لا هنا.
    contact_whatsapp = models.BooleanField(default=False)

    class Meta:
        managed = False
        db_table = 'listings"."listing'


class ListingPhoto(models.Model):
    DB_ALIAS = "listings"

    id = models.UUIDField(primary_key=True)
    listing_id = models.UUIDField()
    storage_path = models.TextField()
    sort_order = models.SmallIntegerField()

    class Meta:
        managed = False
        db_table = 'listings"."listing_photo'


class PriceEvent(models.Model):
    """واقعةُ سعرٍ مُلاحَظة بتاريخها (MELK-0007). مُضافةٌ فقط، والقاعدةُ تمنع تعديلها."""

    DB_ALIAS = "listings"

    id = models.UUIDField(primary_key=True)
    listing_id = models.UUIDField()
    # محمولٌ على الحدث: المرورُ بإعلانٍ منتهٍ لبلوغ عقاره يُسقطه `listing_read`.
    property_id = models.UUIDField()
    price = models.DecimalField(max_digits=14, decimal_places=2)
    observed_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = 'listings"."price_event'
