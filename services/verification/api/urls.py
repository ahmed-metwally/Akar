"""مساراتُ `verification`.

    POST /internal/evidence                 -> تقديمُ إثباتٍ لزوج (مُعلِن، عقار)
    POST /internal/documents                -> رفعُ مستندٍ لمالكٍ صادقت عليه البوّابة
    GET  /review/queue                      -> الطابور بأقدم تقديم، وطولُه
    GET  /review/rule-notes                 -> القاعداتُ المكتوبة سابقاً
    GET  /review/evidence/<uuid>            -> الشاشةُ الواحدة
    POST /review/evidence/<uuid>/decide     -> قبول · رفض · تحويل

    GET/POST /console/login                 -> دخولُ المراجِع (عاملان)
    POST     /console/logout                -> خروج
    GET      /console/queue                 -> الصفُّ، صفحةً صفحة
    GET/POST /console/evidence/<uuid>       -> الشاشةُ الواحدة والقرار
    GET      /console/document/<uuid>       -> ورقةٌ واحدة، بإذنٍ لمرةٍ وسجلِّ وصول

**واللوحةُ تُصيَّر هنا لا في تطبيق الويب** (MELK-0025 · تذكرة 11/04): المستنداتُ
ومفاتيحُها مملوكةٌ لهذه الخدمة، وخدمةُ واجهةٍ ثانية تحتاج منفذاً ثانياً إلى
المخزن السرّي.

**ونقاطُ `/review/` لم تعد مفتوحة.** كانت `AllowAny` كلُّها، والهويةُ تُقرأ من
ترويسةٍ يدّعيها من شاء. وصارت تَلزم جلسةَ لوحةٍ صالحةً أو رمزَ خدمةٍ داخلياً.

**و`/review/` نطاقٌ مستقلٌّ لا مسارٌ على البوّابة العامة** (MELK-0025): يُنشر
على مدخلٍ شبكيٍّ آخر بمصادقةٍ خاصة، فلا تصير ثغرةٌ في واجهةٍ عامة ثغرةً في
مستندات آلاف المصريين.
"""
from django.urls import path

from verification.api import console_views
from verification.api.document_upload import DocumentUploadView
from verification.api.views import (
    EvidenceSubmitView,
    ReviewDecideView,
    ReviewDetailView,
    ReviewQueueView,
    ReviewRuleNotesView,
)

urlpatterns = [
    path("console/login", console_views.login, name="console-login"),
    path("console/logout", console_views.logout, name="console-logout"),
    path("console/queue", console_views.queue, name="console-queue"),
    path("console/evidence/<uuid:evidence_id>", console_views.evidence,
         name="console-evidence"),
    path("console/document/<uuid:document_id>", console_views.document,
         name="console-document"),

    path("internal/evidence", EvidenceSubmitView.as_view(), name="evidence-submit"),
    path("internal/documents", DocumentUploadView.as_view(), name="document-upload"),
    path("review/queue", ReviewQueueView.as_view(), name="review-queue"),
    path("review/rule-notes", ReviewRuleNotesView.as_view(), name="review-rule-notes"),
    path("review/evidence/<uuid:evidence_id>", ReviewDetailView.as_view(),
         name="review-detail"),
    path("review/evidence/<uuid:evidence_id>/decide", ReviewDecideView.as_view(),
         name="review-decide"),
]
