"""نماذجُ `verification` — `managed = False`، والسكيمةُ يملكها SQL المكتوب بيد.

**ولا نموذجَ يكتب `status`.** القرارُ يمرّ بـ`verification.decide_evidence`
وحدَها، و`0002` سحب `update` عن دور الخدمة — فالنموذجُ هنا للقراءة والإدخال
الأول، والكتابةُ على الحالة ممنوعةٌ بالصلاحيات لا بالاتفاق (MELK-0004).
"""

import uuid

from django.db import models


class OwnershipEvidence(models.Model):
    """إثباتُ ملكيةٍ لزوج (مُعلِن، عقار).

    **والزوجُ هو الهوية** (MELK-0005): `property_id` ليس قابلاً للفراغ، وهذا
    بعينه ما كان ناقصاً في جيل نوفمبر فاستحالت البوابةُ قيداً — مستندٌ عامٌّ
    يُعدّي كلَّ عقارات الحساب.

    و`property_id` بلا مفتاحٍ أجنبي: العقارُ في مخطط `catalog` خلف الحدّ
    (MELK-0022). الثابتُ محفوظٌ هنا، والتحققُ من وجوده ليس من شأن هذه الخدمة.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    lister_id = models.UUIDField()
    property_id = models.UUIDField()

    primary_doc_kind = models.TextField()

    meter_kind = models.TextField(null=True)
    meter_holder_name = models.TextField(null=True)
    meter_relation = models.TextField(null=True)
    meter_exempt = models.BooleanField(default=False)
    meter_exempt_reason = models.TextField(null=True)

    name_match_result = models.TextField(null=True)
    name_match_basis = models.TextField(null=True)

    status = models.TextField(default="pending")

    reviewed_by = models.UUIDField(null=True)
    reviewed_at = models.DateTimeField(null=True)
    reviewer_rule_note = models.TextField(null=True)
    rejection_note = models.TextField(null=True)

    projected_at = models.DateTimeField(null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"verification"."ownership_evidence"'


class EvidenceEvent(models.Model):
    """سجلُّ ما جرى — مُضافٌ فقط، والمحفِّزُ في القاعدة هو الذي يمنع غيرَ ذلك."""

    id = models.BigAutoField(primary_key=True)
    evidence_id = models.UUIDField()
    type = models.TextField()
    actor_id = models.UUIDField(null=True)
    payload = models.JSONField(default=dict)
    occurred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = '"verification"."evidence_event"'


class Reviewer(models.Model):
    """المراجِعُ البشري — هويةٌ تفتح مستنداتِ الملكية وصفَّ المراجعة.

    وليس مستخدمَ منصة: لا يتصفّح ولا ينشر. ولذلك هو في مخطط `verification`
    لا في `identity` — انظر رأس `0004_reviewer.sql`.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.TextField(unique=True)
    password_hash = models.TextField()
    totp_secret = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_login_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = '"verification"."reviewer"'

    def __str__(self):  # pragma: no cover - عرضٌ في الإدارة والسجلّ
        return self.username
