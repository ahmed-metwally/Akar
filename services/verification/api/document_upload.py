"""نقطةُ رفعِ مستندٍ داخليةٌ — تُنادى من البوّابة وحدَها.

تذكرة #244. وحتى هذه النقطة كان المستندُ يدخل **من البذرة لا من المتصفح**
(#240)، فالمسارُ يجري ولا يجري لمالكٍ حقيقي.

**وثلاثُ خطواتٍ بترتيبها**: موافقةٌ على نسخة السياسة السارية ← سجلُّ تحقّقٍ
مفتوحٌ بأولِ مستند ← تخزينٌ وقيدٌ في القاعدة. **والموافقةُ أولاً بقصد**:
`store_verification_document` ترفع استثناءً بلا موافقةٍ سارية، فمنحُها بعد
التخزين يترك ملفاً على القرص بلا صفٍّ يُشير إليه.

**وهذه النقطةُ داخليةٌ لا عامّة** (MELK-0014): الخدمةُ تملك المستنداتِ ومفاتيحَها،
ولا تُفتح للشبكة العامة. والبوّابةُ وحدَها تناديها برمزٍ سرّي، وهي التي تُصادق
المالكَ وتُمرِّر هويتَه.
"""
import base64
import binascii
import logging
import sys
from pathlib import Path

from django.conf import settings
from django.db import connection
from rest_framework.response import Response
from rest_framework.views import APIView

from _shared.db_identity import db_identity

from . import review
from .reviewer_auth import IsInternal

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from _shared import dev_document_store  # noqa: E402

log = logging.getLogger(__name__)

KINDS = set(review.DOC_LABEL) | {
    "national_id_front",
    "national_id_back",
    "ownership_proof",
    "liveness_frame",
}

SUFFIX = {
    "image/svg+xml": ".svg",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}


class DocumentUploadView(APIView):
    """يستقبل مستنداً واحداً لمالكٍ صادقت عليه البوّابة."""

    permission_classes = [IsInternal]

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        owner_id = data.get("owner_id")
        kind = data.get("kind")
        content_type = data.get("content_type")
        payload = data.get("content_b64")

        missing = [
            k
            for k, v in (
                ("owner_id", owner_id),
                ("kind", kind),
                ("content_type", content_type),
                ("content_b64", payload),
            )
            if not v
        ]
        if missing:
            return Response({"detail": f"حقولٌ ناقصة: {', '.join(missing)}"}, status=400)

        if kind not in KINDS:
            return Response({"detail": f"نوعُ مستندٍ غيرُ معروف: {kind}"}, status=400)
        if content_type not in settings.DOCUMENT_CONTENT_TYPES:
            # **ويُسمّى المسموحُ لا المرفوضُ وحدَه**: «نوعٌ غير مسموح» لا يقول
            # للمالك ماذا يرفع.
            return Response(
                {
                    "detail": "نوعُ الملف غيرُ مقبول. المقبول: "
                    + "، ".join(settings.DOCUMENT_CONTENT_TYPES)
                },
                status=415,
            )

        try:
            blob = base64.b64decode(payload, validate=True)
        except (binascii.Error, ValueError):
            return Response({"detail": "ترميزُ المحتوى ليس base64 سليماً"}, status=400)

        # السقفُ على البايتات بعد الفكّ: base64 يزيد الثلث.
        if len(blob) == 0:
            return Response({"detail": "ملفٌّ فارغ"}, status=400)
        if len(blob) > settings.DOCUMENT_MAX_BYTES:
            return Response(
                {
                    "detail": "الملفُّ أكبرُ من الحدّ "
                    f"({settings.DOCUMENT_MAX_BYTES} بايت)"
                },
                status=413,
            )

        meta = dev_document_store.put(blob, suffix=SUFFIX.get(content_type, ".bin"))

        try:
            with db_identity(owner_id, "verification"):
                with connection.cursor() as cur:
                    cur.execute(
                        "select verification.grant_document_retention_consent()"
                    )
                    consent_id = cur.fetchone()[0]
                    cur.execute(
                        "select verification.open_identity_verification(%s)",
                        [meta["content_hash"]],
                    )
                    verification_id = cur.fetchone()[0]
                    # **`public.` صريحة**: الاتصالُ بـ`search_path=pg_catalog`
                    # بقصد (`_shared/settings_base.py`)، فـ`::document_kind`
                    # وحدَها لا تُوجد — وكان كلُّ رفعٍ يسقط هنا.
                    cur.execute(
                        "select verification.store_verification_document("
                        "%s, %s::public.document_kind, %s, %s, %s, %s, %s)",
                        [
                            str(verification_id),
                            kind,
                            meta["storage_path"],
                            meta["content_hash"],
                            meta["wrapped_key"],
                            meta["key_ref"],
                            meta["byte_size"],
                        ],
                    )
                    document_id = cur.fetchone()[0]
        except Exception as exc:  # noqa: BLE001
            # **ولا يُبتلع**: نصُّ دالّة القاعدة يسمّي الشرطَ الذي سقط، و«تعذّر
            # الرفع» لا يقول للمالك ماذا يُصلح. والملفُّ يبقى على القرص يتيماً —
            # وهو أهونُ من صفٍّ يُشير إلى ملفٍّ غير موجود.
            log.warning("رفعُ مستندٍ لـ%s سقط: %s", owner_id, exc)
            return Response({"detail": str(exc)}, status=400)

        return Response(
            {
                "document_id": str(document_id),
                "consent_id": str(consent_id),
                "verification_id": str(verification_id),
                "kind": kind,
                "byte_size": meta["byte_size"],
            },
            status=201,
        )
