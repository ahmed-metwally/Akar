"""موديلاتُ خدمة `analytics`.

كلُّها `managed = False`: السكيمةُ يملكها SQL المكتوب بيد في
`db/analytics/migrations`، وDjango لا يُنشئ ولا يُعدّل ولا يحذف جدولاً هنا
(ADR-0005 قرار 1).

والأسماءُ مؤهَّلةٌ بالمخطط بقصد: `search_path` مُقلَّصٌ (انظر
`_shared.settings_base`) فاسمٌ غيرُ مؤهَّلٍ لا يُصيب جدولَ خدمةٍ أخرى سهواً.

**و`account_id` حقلٌ لا مفتاحٌ أجنبيّ** (MELK-0022): لا صلاحيةَ لهذه الوحدة على
`identity` أصلاً، فلو كُتب `ForeignKey` لعَمِل في Django وسقط في القاعدة.
"""
import uuid

from django.db import models


class Visitor(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    first_seen_at = models.DateTimeField()
    last_seen_at = models.DateTimeField()
    account_id = models.UUIDField(null=True)
    linked_at = models.DateTimeField(null=True)

    class Meta:
        managed = False
        db_table = 'analytics"."visitor'


class Visit(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    visitor = models.ForeignKey(
        Visitor, on_delete=models.DO_NOTHING, db_column="visitor_id", related_name="visits"
    )
    started_at = models.DateTimeField()
    last_event_at = models.DateTimeField()
    entry_path = models.TextField(null=True)
    referrer_host = models.TextField(null=True)
    utm_source = models.TextField(null=True)
    utm_medium = models.TextField(null=True)
    utm_campaign = models.TextField(null=True)
    device = models.TextField(null=True)
    locale = models.TextField(null=True)
    country = models.TextField(null=True)
    admin_area_code = models.TextField(null=True)
    city = models.TextField(null=True)
    geo_source = models.TextField(null=True)
    geo_accuracy_m = models.IntegerField(null=True)
    ip_hash = models.BinaryField(null=True)

    class Meta:
        managed = False
        db_table = 'analytics"."visit'


class VisitEvent(models.Model):
    id = models.BigAutoField(primary_key=True)
    visit = models.ForeignKey(
        Visit, on_delete=models.DO_NOTHING, db_column="visit_id", related_name="events"
    )
    at = models.DateTimeField()
    kind = models.TextField()
    area_id = models.TextField(null=True)
    purpose = models.TextField(null=True)
    property_type = models.TextField(null=True)
    price_min = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    price_max = models.DecimalField(max_digits=14, decimal_places=2, null=True)
    listing_reference = models.TextField(null=True)
    detail = models.JSONField(default=dict)

    class Meta:
        managed = False
        db_table = 'analytics"."visit_event'
