"""سطحُ `verification`: تقديمُ الإثبات، وطابورُ المراجعة وقرارُه.

**والقرارُ ثم النقل، بهذا الترتيب.** الحفظُ يقع في القاعدة أولاً، ثم يُنقل
إسقاطاً إلى `listings`. ولو انعكسا لنُشر إعلانٌ عن قرارٍ لا أثرَ له — وبهذا
الترتيب أسوأُ ما يقع تأخُّرُ نشرٍ يستدركه `project_decisions`.
"""

import logging

from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from _shared.db_identity import db_identity
from _shared.service_client import DownstreamError

from . import name_match, review
from .listings_client import record_ownership_proof
from .models import OwnershipEvidence

log = logging.getLogger(__name__)

RELATIONS = {"self", "father", "mother", "brother", "son", "principal"}
DOC_KINDS = set(review.DOC_LABEL)
METER_KINDS = set(review.METER_LABEL)


def _actor(request):
    """هويةُ الطلب. والطبقةُ الوسطى تضبطها على الاتصال، وهذه قراءتُها."""
    return request.headers.get("X-App-User") or request.data.get("actor_id")


class EvidenceSubmitView(APIView):
    """تقديمُ إثباتٍ لزوج (مُعلِن، عقار)، وتشغيلُ المطابقة الآلية عليه.

    **والمطابقةُ تقع عند التقديم لا عند الفتح**: المراجِعُ يفتح الحالةَ ومعها
    نتيجتُها وسببُها، فلا ينتظر حساباً ولا يُعيد عملَ الآلة بعينه (قصة 75).
    """

    permission_classes = [AllowAny]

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

        exempt = bool(data.get("meter_exempt"))
        row = OwnershipEvidence(
            lister_id=data["lister_id"],
            property_id=data["property_id"],
            primary_doc_kind=kind,
            meter_exempt=exempt,
        )

        if exempt:
            reason = (data.get("meter_exempt_reason") or "").strip()
            if not reason:
                return Response(
                    {"detail": "الإعفاءُ من العداد بسببٍ مكتوب: الفراغُ يُقرأ "
                               "نسياناً، والسببُ يُقرأ قراراً."},
                    status=400,
                )
            row.meter_exempt_reason = reason
        else:
            meter_kind = data.get("meter_kind")
            holder = (data.get("meter_holder_name") or "").strip()
            relation = data.get("meter_relation")
            if meter_kind not in METER_KINDS or not holder or relation not in RELATIONS:
                return Response(
                    {"detail": "بياناتُ العداد ناقصةٌ أو غيرُ معروفة: النوعُ "
                               "والاسمُ والصلة، أو إعفاءٌ بسبب."},
                    status=400,
                )
            row.meter_kind = meter_kind
            row.meter_holder_name = holder
            row.meter_relation = relation
            result, basis = name_match.match(
                data.get("lister_name"), holder, relation
            )
            row.name_match_result = result
            row.name_match_basis = basis

        with db_identity(data["lister_id"], "verification"):
            row.save(force_insert=True)

        return Response(
            {
                "evidence_id": str(row.id),
                "status": row.status,
                "name_match_result": row.name_match_result,
                "name_match_basis": row.name_match_basis,
            },
            status=201,
        )


class ReviewQueueView(APIView):
    permission_classes = [AllowAny]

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
    permission_classes = [AllowAny]

    def get(self, request):
        with db_identity(_actor(request), "verification"):
            return Response(
                {
                    "items": review.rule_notes(
                        doc_kind=request.query_params.get("primary_doc_kind"),
                        relation=request.query_params.get("meter_relation"),
                    )
                }
            )


class ReviewDetailView(APIView):
    permission_classes = [AllowAny]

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

    permission_classes = [AllowAny]

    def post(self, request, evidence_id):
        data = request.data if isinstance(request.data, dict) else {}
        actor = _actor(request)
        decision = data.get("decision")
        rule_note = data.get("rule_note")

        try:
            with db_identity(actor, "verification"):
                row = review.decide(
                    evidence_id, decision, rule_note, data.get("rejection_note")
                )
        except Exception as exc:  # noqa: BLE001
            # دالّةُ القاعدة تسمّي الشرطَ الذي سقط — غيرُ المراجِع، قاعدةٌ
            # فارغة، إثباتٌ محكومٌ فيه. ونصُّها هو الرسالة.
            return Response({"detail": str(exc)}, status=400)

        answer = {
            "evidence_id": str(row["id"]),
            "status": row["status"],
            "projected": None,
            "published": [],
        }

        if row["status"] != "approved":
            return Response(answer)

        try:
            result = record_ownership_proof(
                row["lister_id"], row["property_id"], row["id"]
            )
        except DownstreamError as exc:
            log.warning("نقلُ القرار %s لم يصل: %s", row["id"], exc)
            answer["projected"] = False
            answer["detail"] = (
                "القرارُ محفوظ، ونقلُه إلى الإعلانات لم يصل بعد. "
                "تُعيد حلقةُ الاستدراك المحاولة."
            )
            return Response(answer)

        with db_identity(actor, "verification"):
            review.mark_projected(row["id"])
        answer["projected"] = True
        answer["published"] = result.get("published", [])
        return Response(answer)
