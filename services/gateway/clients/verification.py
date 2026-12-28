"""طريقُ البوّابة الوحيد إلى `verification`.

وحدةٌ لكل جارة (تذكرة #71): فالمهلةُ والخطأُ والردُّ المشوَّه في موضعٍ واحد.

**ونقاطُ `verification` داخليةٌ لا تُفتح للشبكة العامة** (MELK-0014 · MELK-0025):
الخدمةُ تملك مستنداتِ الملكية ومفاتيحَها، والبوّابةُ تناديها **برمزٍ سرّي** بعد أن
تُصادق المالكَ وتُمرِّر هويتَه. فالمصادقةُ عند البوّابة، والملكيةُ عند الخدمة.

**والرمزُ إن لم يُضبط فالنداءُ يُرفض بـ403 من الجارة** — وهو أظهرُ من قبولٍ صامت.
"""
from django.conf import settings

from _shared.service_client import ServiceClient

SERVICE = "verification"


def _client() -> ServiceClient:
    token = getattr(settings, "VERIFICATION_INTERNAL_TOKEN", "")
    return ServiceClient(
        service=SERVICE,
        base_url=settings.VERIFICATION_BASE_URL,
        timeout=settings.VERIFICATION_TIMEOUT_SECONDS,
        extra_headers={"X-Internal-Token": token} if token else {},
    )


def upload_document(owner_id: str, kind: str, content_type: str, content_b64: str) -> dict:
    """يرفع مستنداً واحداً لمالكٍ صادقت عليه البوّابة.

        POST /internal/documents -> {"document_id", "kind", "byte_size", ...}
    """
    return _client().post_json(
        "/internal/documents",
        {
            "owner_id": owner_id,
            "kind": kind,
            "content_type": content_type,
            "content_b64": content_b64,
        },
    )
