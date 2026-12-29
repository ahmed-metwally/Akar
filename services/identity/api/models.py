"""Models for the `identity` service.

Every model is `managed = False`: the schema is owned by hand-written SQL in
db/identity/migrations, and Django never creates, alters or drops a table here
(ADR-0005 decision 1).

Table names are schema-qualified on purpose. search_path is kept minimal
(see _shared.settings_base), so an unqualified name cannot resolve to another
service's table by accident.
"""
from django.db import models


class AccountType(models.TextChoices):
    """مالك أو مطوّر (MELK-0012).

    **والباحثُ ليس نوعاً ثالثاً**: الدورُ مشتقٌّ من الفعل، فمن يبحث لا يحتاج
    حساباً من نوعٍ خاص. والقيمُ هنا نسخةٌ من `identity.account_type` في القاعدة،
    والقاعدةُ هي الحارس — هذه لتوليد العقد لا للتحقق.
    """

    OWNER = "owner", "مالك"
    DEVELOPER = "developer", "مطوّر"


class AppUser(models.Model):
    """الحسابُ كما تملكه `identity`.

    **والاسمُ أربعةُ أعمدة لا نصٌّ واحد** (#32 · MELK-0005): مطابقةُ أقارب صاحب
    العدّاد تعمل على الأجزاء — الأبُ هو 2-3-4، والأخُ يشارك 2-3-4، والابنُ يحتوي
    1-2-3. وتقطيعُ نصٍّ مخزَّنٍ لاحقاً خسارةٌ لا تُستعاد.

    و`display_name` مُشتقٌّ في القاعدة (`generated always … stored`)، فهو هنا
    `editable=False` — وكتابتُه تفشل في القاعدة لا في بايثون.
    """

    id = models.UUIDField(primary_key=True)
    # **غيرُ فريدٍ وغيرُ موثَّق** (MELK-0042 · `identity/0005`): بياناتُ ملف، لا وسيلةُ دخول.
    phone = models.TextField()
    email = models.TextField(null=True)

    given_name = models.TextField()
    father_name = models.TextField()
    grandfather_name = models.TextField()
    family_name = models.TextField()

    account_type = models.TextField(choices=AccountType.choices)

    display_name = models.TextField(editable=False)
    legacy_display_name = models.TextField(null=True, editable=False)

    is_admin = models.BooleanField(default=False)
    is_blocked = models.BooleanField(default=False)

    class Meta:
        managed = False
        db_table = 'identity"."app_user'

    @property
    def name_parts(self) -> list[str]:
        """الأجزاءُ بترتيبها — وهو الترتيبُ الذي تعمل عليه مطابقةُ MELK-0005."""
        return [
            self.given_name,
            self.father_name,
            self.grandfather_name,
            self.family_name,
        ]
