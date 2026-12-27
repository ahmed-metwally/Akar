"""سطحُ `verification`: تقديمُ الإثبات، وطابورُ المراجعة وقرارُه.

**والقرارُ ثم النقل، بهذا الترتيب.** الحفظُ يقع في القاعدة أولاً، ثم يُنقل
إسقاطاً إلى `listings`. ولو انعكسا لنُشر إعلانٌ عن قرارٍ لا أثرَ له — وبهذا
الترتيب أسوأُ ما يقع تأخُّرُ نشرٍ يستدركه `project_decisions`.
"""

import logging

from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import APIView

from _shared.db_identity import db_identity

from . import decisions, review
from .reviewer_auth import IsReviewerOrInternal
from .models import OwnershipEvidence

log = logging.getLogger(__name__)

# **ولا معجمَ صلاتٍ ولا أنواعَ عدّادات**: حُذفت مع العدّاد في `0006`.
DOC_KINDS = set(review.DOC_LABEL)


def _actor(request):
    """هويةُ الطلب. والطبقةُ الوسطى تضبطها على الاتصال، ثم تُقرأ في القاعدة.

    **والمراجِعُ المُصادَقُ يغلب الترويسة.** كانت الهويةُ تُقرأ من `X-App-User`
    وحدَها — أي يدّعيها من شاء — وعليها يقوم سجلُّ الوصول إلى المستندات
    وسياساتُ RLS. فادّعاؤها كان يُفسد الاثنين بلا خطأٍ ظاهر. والترويسةُ تبقى
    لنداءات الخدمات الداخلية، وهي الآن خلف رمزٍ سرّي لا مفتوحةٌ للجميع.
    """
    reviewer = getattr(request, "reviewer", None)
    if reviewer is not None:
        return reviewer.app_user_id
    data = request.data if isinstance(request.data, dict) else {}
    return request.headers.get("X-App-User") or data.get("actor_id")


class EvidenceSubmitView(APIView):
    """تقديمُ إثباتٍ لزوج (مُعلِن، عقار)، وتشغيلُ المطابقة الآلية عليه.

    **والمطابقةُ تقع عند التقديم لا عند الفتح**: المراجِعُ يفتح الحالةَ ومعها
    نتيجتُها وسببُها، فلا ينتظر حساباً ولا يُعيد عملَ الآلة بعينه (قصة 75).
    """

    permission_classes = [IsReviewerOrInternal]

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        actor = _actor(request)

        required = ["lister_id", "property_id", "primary_doc_kind"]
        missing = [k for k in required if not data.get(k)]
        if missing:
            return Response({"detail": f"حقولٌ ناقصة: {', '.join(missing)}"}, status=400)

        kind = data["primary_doc_kind"]
        if kind not in DOC_KINDS:
            # **والتوكيلُ العام ليس في المعجم بقصد** (MELK-0005): يسمّي شخصاً
            # بلا عقار، فقبولُه بوابةٌ مفتوحة. والرسالةُ تقول ما يُقبل.
            return Response(
                {"detail": f"مستندٌ أساسيٌّ غيرُ مقبول: {kind}. "
                           f"والمقبول: {'، '.join(sorted(DOC_KINDS))}."},
                status=400,
            )

        # **ولا بياناتِ عدّادٍ تُقبل ولا تُطلَب** (`0006`): المستندُ الأساسي
        # وحدَه هو ما يُقدَّم هنا. **وما بقي من شروط الاعتماد**: نوعُ المستند ·
        # وتحقُّقُ الهوية · ومطابقةُ اسم المستند باسم البطاقة · وانتفاءُ
        # التعارض والاشتباه (MELK-0043). **وحقلٌ زائدٌ في أثقل استمارةٍ في
        # المنتج خصمٌ من المؤشر الحاكم** (MELK-0016).
        row = OwnershipEvidence(
            lister_id=data["lister_id"],
            property_id=data["property_id"],
            primary_doc_kind=kind,
        )

        with db_identity(data["lister_id"], "verification"):
            row.save(force_insert=True)

        return Response(
            {
                "evidence_id": str(row.id),
                "status": row.status,
            },
            status=201,
        )


class ReviewQueueView(APIView):
    permission_classes = [IsReviewerOrInternal]

    def get(self, request):
        with db_identity(_actor(request), "verification"):
            return Response(
                review.queue(
                    page=request.query_params.get("page", 1),
                    size=request.query_params.get("page_size")
                    and int(request.query_params["page_size"]),
                )
            )


class ReviewRuleNotesView(APIView):
    permission_classes = [IsReviewerOrInternal]

    def get(self, request):
        with db_identity(_actor(request), "verification"):
            return Response(
                {
                    "items": review.rule_notes(
                        doc_kind=request.query_params.get("primary_doc_kind"),
                    )
                }
            )


class ReviewDetailView(APIView):
    permission_classes = [IsReviewerOrInternal]

    def get(self, request, evidence_id):
        with db_identity(_actor(request), "verification"):
            view = review.detail(evidence_id)
        if view is None:
            return Response({"detail": "not found"}, status=404)
        return Response(view)


class ReviewDecideView(APIView):
    """القرار، ثم نقلُه.

    **ونجاحُ القرار لا يتوقف على نجاح النقل.** لو سقط النداءُ على `listings`،
    رجع الردُّ ومعه `projected: false` — القرارُ محفوظٌ والمراجِعُ انتهى، وحلقةُ
    الاستدراك تنشر. وابتلاعُ ذلك صمتاً يجعل المراجِعَ يظنّ أن إعلاناً نُشر ولم
    يُنشر.
    """

    permission_classes = [IsReviewerOrInternal]

    def post(self, request, evidence_id):
        data = request.data if isinstance(request.data, dict) else {}
        try:
            row, projected, published, detail = decisions.apply(
                evidence_id,
                data.get("decision"),
                data.get("rule_note"),
                data.get("rejection_note"),
                _actor(request),
            )
        except Exception as exc:  # noqa: BLE001
            # دالّةُ القاعدة تسمّي الشرطَ الذي سقط — غيرُ المراجِع، قاعدةٌ
            # فارغة، إثباتٌ محكومٌ فيه. ونصُّها هو الرسالة.
            return Response({"detail": str(exc)}, status=400)

        answer = {
            "evidence_id": str(row["id"]),
            "status": row["status"],
            "projected": projected,
            "published": published,
        }
        if detail:
            answer["detail"] = detail
        return Response(answer)
