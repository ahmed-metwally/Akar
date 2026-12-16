"""The Gateway's client-facing views.

The client talks only to this surface and never learns how many services are
behind it: splitting a service later must not reach the app (issue #71).
"""
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from _shared.service_client import DownstreamError, DownstreamUnavailable
from api.authentication import SessionTokenAuthentication
from api.serializers import (
    AccountSerializer,
    ListingDetailSerializer,
    ListingPageSerializer,
)
from clients import catalog_listings


class MeView(APIView):
    """The account behind the current session."""

    authentication_classes = [SessionTokenAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = AccountSerializer

    @extend_schema(
        operation_id="getCurrentAccount",
        summary="The account behind the current session",
        responses={
            200: AccountSerializer,
            401: OpenApiResponse(
                description="No token, an altered token, or an expired one. "
                            "A new access token must be obtained before "
                            "retrying; this contract does not yet carry the "
                            "endpoint that issues one."
            ),
            403: OpenApiResponse(
                description="The account is blocked. Signing in again does "
                            "not change this."
            ),
            503: OpenApiResponse(
                description="A service behind the Gateway could not be "
                            "reached, so the request could not be authorised. "
                            "Nobody is let through."
            ),
        },
    )
    def get(self, request):
        payload = AccountSerializer({"account_id": request.user.account_id})
        return Response(payload.data)


# المرشِّحاتُ الأربعة. §ت-11 أجّل الأخيرَين، **ونقض مالكُ المنتج التأجيل**
# (15 ديسمبر 2026) مع اعتماد تصميم الواجهة — والنقضُ مسجَّلٌ في تذكرة 04.
SEARCH_PARAMS = frozenset({
    "q", "purpose", "markaz", "property_type", "min_price", "max_price",
    "sort", "page", "page_size",
})

_DOWNSTREAM = OpenApiResponse(
    description="الوحدةُ خلف الـ Gateway لم تُجب، فلا نتائجَ تُعرض. "
                "ولا يُعرض بدلاً منها شيءٌ مصنوع."
)


def _from_unit(call, *args, **kwargs):
    """ينادي الجار، ويحوّل عطبَه إلى 503 معلنةٍ في العقد لا إلى 500 غيرِ معلنة."""
    try:
        return call(*args, **kwargs), None
    except DownstreamError as exc:
        return None, Response({"detail": str(exc.reason)}, status=503)


class ListingFeedView(APIView):
    """القائمةُ المنشورة.

    **عامّةٌ بلا مصادقة بقصد**: MELK-0029 يبني حجّته على أن الصفحة تُعرض من
    الخادم وتُفهرَس، وصفحةٌ خلف تسجيلِ دخولٍ لا تُفهرَس ولا تُشارَك برابط —
    وهو قناةُ الاكتساب كلُّها.
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = ListingPageSerializer

    @extend_schema(
        operation_id="listPublishedListings",
        summary="الإعلاناتُ المنشورة، بالأحدث نشراً",
        description="الافتراضُ إعلاناتُ الملّاك. وقسمُ المشاريع فهرسٌ ثانٍ "
                    "صريح يُطلب بـ `section=developments` — ولا يختلطان في "
                    "قائمةٍ واحدة (MELK-0012).",
        parameters=[
            OpenApiParameter("section", str, description="`developments` لقسم المشاريع."),
            OpenApiParameter("purpose", str, description="`sale` أو `rent`."),
            OpenApiParameter("markaz", str, description="مركزُ المحافظة."),
            OpenApiParameter("page", int, description="رقمُ الصفحة، يبدأ من واحد."),
            OpenApiParameter("page_size", int, description="عددُ العناصر في الصفحة."),
        ],
        responses={200: ListingPageSerializer, 503: _DOWNSTREAM},
    )
    def get(self, request):
        payload, failure = _from_unit(
            catalog_listings.listing_feed,
            section=request.query_params.get("section"),
            purpose=request.query_params.get("purpose"),
            markaz=request.query_params.get("markaz"),
            page=request.query_params.get("page"),
            page_size=request.query_params.get("page_size"),
        )
        return failure or Response(ListingPageSerializer(payload).data)


class ListingSearchView(APIView):
    """بحثٌ بالغرض والمركز **وحدهما**.

    ونوعُ العقار ونطاقُ السعر **عادا** بقرار مالك المنتج (15 ديسمبر 2026) بعد
    أن أجّلهما §ت-11، والنقضُ مسجَّلٌ في تذكرة 04 ونصُّها يوجب دعمَهما هنا.
    فالمرشِّحاتُ أربعة، ولا خامسَ لها بالانجراف.

    **والمرشِّحُ غيرُ المعروف يُرَدّ بـ400 لا يُتجاهَل بصمت**: تجاهلُه يجعل
    `?type=شقة` يبدو عاملاً ويرجع كلَّ شيء، فيبني عليه من يكتب الواجهةَ وهو
    يظنّه مُطبَّقاً — وذلك أسوأ من رفضٍ صريح.
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = ListingPageSerializer

    @extend_schema(
        operation_id="searchListings",
        summary="بحثٌ بالغرض والمركز والنوع ونطاق السعر",
        parameters=[
            OpenApiParameter("q", str,
                             description="رقمُ إعلانٍ من ستِّ خانات، أو اسمُ مركز."),
            OpenApiParameter("purpose", str, description="`sale` أو `rent`."),
            OpenApiParameter("markaz", str, description="مركزُ المحافظة."),
            OpenApiParameter("sort", str,
                             description="`newest` (الافتراض) · `price_asc` · "
                                         "`price_desc`. ولا ترتيبَ بالمساحة: "
                                         "صفةُ عقارٍ خلف الحدّ."),
            OpenApiParameter("property_type", str,
                             description="من معجم `catalog`: apartment · house · "
                                         "villa · building_land · farm_land · shop."),
            OpenApiParameter("min_price", str, description="أدنى سعرٍ مقبول."),
            OpenApiParameter("max_price", str, description="أقصى سعرٍ مقبول."),
            OpenApiParameter("page", int, description="رقمُ الصفحة، يبدأ من واحد."),
            OpenApiParameter("page_size", int, description="عددُ العناصر في الصفحة."),
        ],
        responses={
            200: ListingPageSerializer,
            400: OpenApiResponse(description="مرشِّحٌ لا تدعمه هذه الطبقة."),
            503: _DOWNSTREAM,
        },
    )
    def get(self, request):
        unknown = sorted(set(request.query_params) - SEARCH_PARAMS)
        if unknown:
            return Response(
                {"detail": "مرشِّحٌ لا تدعمه هذه الطبقة: " + "، ".join(unknown)},
                status=400,
            )
        payload, failure = _from_unit(
            catalog_listings.listing_feed,
            q=request.query_params.get("q"),
            purpose=request.query_params.get("purpose"),
            markaz=request.query_params.get("markaz"),
            property_type=request.query_params.get("property_type"),
            min_price=request.query_params.get("min_price"),
            max_price=request.query_params.get("max_price"),
            sort=request.query_params.get("sort"),
            page=request.query_params.get("page"),
            page_size=request.query_params.get("page_size"),
        )
        return failure or Response(ListingPageSerializer(payload).data)


class ListingDetailView(APIView):
    """إعلانٌ واحد، بهوية عقاره وتاريخِ سعره المُلاحَظ."""

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = ListingDetailSerializer

    @extend_schema(
        operation_id="getListing",
        summary="إعلانٌ منشورٌ واحد",
        responses={
            200: ListingDetailSerializer,
            404: OpenApiResponse(
                description="لا إعلانَ منشورٌ بهذا المعرّف. وغيرُ المنشور لا "
                            "يُفرَّق عن غير الموجود: الفرقُ نفسُه معلومة."
            ),
            503: _DOWNSTREAM,
        },
    )
    def get(self, request, listing_id):
        try:
            payload = catalog_listings.listing_detail(str(listing_id))
        except DownstreamUnavailable as exc:
            if exc.status == 404:
                return Response({"detail": "not found"}, status=404)
            return Response({"detail": str(exc.reason)}, status=503)
        except DownstreamError as exc:
            return Response({"detail": str(exc.reason)}, status=503)
        return Response(ListingDetailSerializer(payload).data)
