"""طريقُ `verification` الوحيد إلى وحدة `catalog` + `listings`.

**وهو الخطوةُ الثانية من الـ saga.** القرارُ يقع ويُحفظ في `verification`
أولاً، ثم يُنقل من هنا إسقاطاً محلياً — ولا يقرأ أحدُ الطرفين جداولَ الآخر
(MELK-0014 · MELK-0022).

والترتيبُ مقصود: لو نُقل أولاً ثم سقط الحفظ، نُشر إعلانٌ عن قرارٍ لا وجودَ له.
وبهذا الترتيب أسوأُ ما يقع تأخُّرُ نشرٍ تستدركه حلقةُ `project_decisions`.
"""

from django.conf import settings

from _shared.service_client import ServiceClient

SERVICE = "catalog_listings"


def _client() -> ServiceClient:
    return ServiceClient(
        service=SERVICE,
        base_url=settings.CATALOG_LISTINGS_BASE_URL,
        timeout=float(__import__("os").environ.get("CATALOG_LISTINGS_TIMEOUT_SECONDS", "5")),
    )


def record_ownership_proof(lister_id, property_id, decision_id) -> dict:
    """ينقل القرارَ ويطلب النشر.

    **ولا يُرسل معرّفَ إعلان**: الإثباتُ لزوج (مُعلِن، عقار)، وقد يكون للعقار
    إعلانُ بيعٍ وإعلانُ إيجار — وكلاهما يَنشر بنفس الإثبات، فحزمةُ الأدلة
    واحدةٌ للغرضين (MELK-0005). فالطرفُ الآخر هو الذي يعرف إعلاناتِه.
    """
    return _client().post_json(
        "/internal/ownership-proof",
        {
            "lister_id": str(lister_id),
            "property_id": str(property_id),
            "decision_id": str(decision_id),
        },
    )
