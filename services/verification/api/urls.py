"""مساراتُ `verification`.

    POST /internal/evidence                 -> تقديمُ إثباتٍ لزوج (مُعلِن، عقار)
    GET  /review/queue                      -> الطابور بأقدم تقديم، وطولُه
    GET  /review/rule-notes                 -> القاعداتُ المكتوبة سابقاً
    GET  /review/evidence/<uuid>            -> الشاشةُ الواحدة
    POST /review/evidence/<uuid>/decide     -> قبول · رفض · تحويل

**و`/review/` نطاقٌ مستقلٌّ لا مسارٌ على البوّابة العامة** (MELK-0025): يُنشر
على مدخلٍ شبكيٍّ آخر بمصادقةٍ خاصة، فلا تصير ثغرةٌ في واجهةٍ عامة ثغرةً في
مستندات آلاف المصريين.
"""
from django.urls import path

from verification.api.views import (
    EvidenceSubmitView,
    ReviewDecideView,
    ReviewDetailView,
    ReviewQueueView,
    ReviewRuleNotesView,
)

urlpatterns = [
    path("internal/evidence", EvidenceSubmitView.as_view(), name="evidence-submit"),
    path("review/queue", ReviewQueueView.as_view(), name="review-queue"),
    path("review/rule-notes", ReviewRuleNotesView.as_view(), name="review-rule-notes"),
    path("review/evidence/<uuid:evidence_id>", ReviewDetailView.as_view(),
         name="review-detail"),
    path("review/evidence/<uuid:evidence_id>/decide", ReviewDecideView.as_view(),
         name="review-decide"),
]
