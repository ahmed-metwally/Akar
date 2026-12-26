"""طريقُ الـ Gateway الوحيد إلى خدمة `analytics`.

وحدةُ عميلٍ لكل جارٍ: المهلةُ والخطأُ والجوابُ المشوَّه تُعالَج في موضعٍ واحد
وتُختبر في موضعٍ واحد (MELK-0022).

**ولا دالّةَ قراءةٍ هنا**: الخدمةُ لا تملك `select` على ما تكتب أصلاً
(MELK-0025 · MELK-0051)، فلوحةُ الإدارة تُقرأ بهويةٍ إدارية لا من هذا الطريق.

**و`link_visitor` ليست نقطةً عامّة**: تُنادى من مسار تسجيل الدخول داخل الـ
Gateway حين يُصدِر الجلسة، لأن نقطةً عامّةً تربط زائراً بحسابٍ تسمح لأيٍّ كان
بأن يَنسب تصفُّحَه إلى حسابِ غيره — وهو تلويثٌ للقياس من الخارج بلا مصادقة.
"""
from django.conf import settings

from _shared.service_client import ServiceClient

SERVICE = "analytics"


def _client() -> ServiceClient:
    return ServiceClient(
        service=SERVICE,
        base_url=settings.ANALYTICS_BASE_URL,
        timeout=settings.ANALYTICS_TIMEOUT_SECONDS,
    )


def record_visit_event(payload: dict) -> dict:
    return _client().post_json("/internal/visit-events", payload)


def link_visitor(*, visitor_id: str, account_id: str) -> dict:
    return _client().post_json(
        "/internal/visitor-link",
        {"visitor_id": visitor_id, "account_id": account_id},
    )
