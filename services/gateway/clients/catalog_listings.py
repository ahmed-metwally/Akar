"""طريقُ الـ Gateway الوحيد إلى وحدة `catalog` + `listings`.

وحدةُ عميلٍ لكل جارٍ: المهلةُ والخطأُ والجوابُ المشوَّه تُعالَج في موضعٍ واحد
وتُختبر في موضعٍ واحد. ووحدةُ النشر واحدةٌ وإن كان خلفها مخططان — وذلك تفصيلٌ
لا يعبر هذا الحدّ، فلو انفصلا غداً لتغيّر عنوانٌ هنا ولا شيءَ غيرُه (MELK-0022).
"""
from urllib.parse import quote, urlencode

from django.conf import settings

from _shared.service_client import ServiceClient

SERVICE = "catalog_listings"


def _client() -> ServiceClient:
    return ServiceClient(
        service=SERVICE,
        base_url=settings.CATALOG_LISTINGS_BASE_URL,
        timeout=settings.CATALOG_LISTINGS_TIMEOUT_SECONDS,
    )


def listing_feed(**params) -> dict:
    query = urlencode({k: v for k, v in params.items() if v not in (None, "")})
    return _client().get_json("/internal/listings" + (f"?{query}" if query else ""))


def listing_contact(listing_id: str) -> dict:
    """رقمُ واتساب إن أذِن المالك: {"whatsapp": bool, "phone": str|None}."""
    return _client().get_json(f"/internal/listings/{listing_id}/contact")


def listing_photo(listing_id: str, photo_id: str) -> tuple[str, bytes]:
    """بايتاتُ صورةٍ ونوعُها — لا JSON: الوسائطُ تمرّ كما هي."""
    return _client().get_bytes(f"/internal/listings/{listing_id}/photos/{photo_id}")


def listing_detail(listing_id: str) -> dict:
    return _client().get_json(f"/internal/listings/{quote(str(listing_id), safe='')}")


def areas(**params) -> dict:
    query = urlencode({k: v for k, v in params.items() if v not in (None, "")})
    return _client().get_json("/internal/areas" + (f"?{query}" if query else ""))


def areas_with_listings(**params) -> dict:
    query = urlencode({k: v for k, v in params.items() if v not in (None, "")})
    return _client().get_json(
        "/internal/areas/with-listings" + (f"?{query}" if query else "")
    )


def areas_shapes(**params) -> dict:
    """حدودُ الأبناء GeoJSON — للخريطة وحدَها."""
    query = urlencode({k: v for k, v in params.items() if v not in (None, "")})
    return _client().get_json(
        "/internal/areas/shapes" + (f"?{query}" if query else "")
    )
