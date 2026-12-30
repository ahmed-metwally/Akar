
"""The Gateway's client-facing views.

The client talks only to this surface and never learns how many services are
behind it: splitting a service later must not reach the app (issue #71).
"""
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.http import HttpResponse
from rest_framework.views import APIView

from _shared.service_client import DownstreamError, DownstreamUnavailable
from api.authentication import SessionTokenAuthentication
from api.serializers import (
    AreaCountPageSerializer,
    AreaShapesSerializer,
    AreaTreeSerializer,
    AccountSerializer,
    ListingContactSerializer,
    ListingDetailSerializer,
    ListingPageSerializer,
    VisitAckSerializer,
    VisitEventRequestSerializer,
    SessionRequestSerializer,
    SessionSerializer,
)
from django.conf import settings

from clients import analytics, catalog_listings, identity, keycloak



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
                            "Sign in again through Keycloak and exchange the "
                            "new code at POST /api/v1/session."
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
        # **الاسمُ والنوعُ من identity، والمعرّفُ من الرمز.** معرّفٌ يرجع من
        # الجارة غيرَ ما في الرمز يعني خطأً هناك، لا حساباً آخر يُعرض هنا.
        try:
            account = identity.account_detail(str(request.user.account_id))
        except DownstreamError as exc:
            return Response({"detail": str(exc.reason)}, status=503)
        payload = AccountSerializer({
            "account_id": request.user.account_id,
            "display_name": account.get("display_name"),
            "name": account.get("name"),
            "account_type": account.get("account_type"),
        })
        return Response(payload.data)


# المرشِّحاتُ الأربعة. §ت-11 أجّل الأخيرَين، **ونقض مالكُ المنتج التأجيل**
# (15 ديسمبر 2026) مع اعتماد تصميم الواجهة — والنقضُ مسجَّلٌ في تذكرة 04.
SEARCH_PARAMS = frozenset({
    "q", "purpose", "markaz", "property_type", "min_price", "max_price",
    "min_rooms", "min_bathrooms", "finishing", "min_area", "max_area",
    "section", "area_id",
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
            OpenApiParameter("area_id", str,
                             description="عقدةُ شجرة مصر الإدارية — العقدةُ وما تحتها."),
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
                                         "`price_desc` · `area_asc` · `area_desc`."),
            OpenApiParameter("area_id", str,
                             description="عقدةُ شجرة مصر الإدارية — تُرشِّح "
                                         "العقدةَ وما تحتها (MELK-0031)."),
            OpenApiParameter("section", str,
                             description="`developments` لقسم المطوّرين. وما "
                                         "عداه خلاصةُ الملّاك (MELK-0012)."),
            OpenApiParameter("min_rooms", int,
                             description="أقلُّ عددِ غرف — «‎+3‎» تعني ثلاثاً فأكثر."),
            OpenApiParameter("min_bathrooms", int, description="أقلُّ عددِ حمّامات."),
            OpenApiParameter("finishing", str, description="حالةُ التشطيب."),
            OpenApiParameter("min_area", str, description="أقلُّ مساحة."),
            OpenApiParameter("max_area", str, description="أكبرُ مساحة."),
            OpenApiParameter("property_type", str,
                             description="قسمٌ من معجم `catalog` (MELK-0057): "
                                         "apartment · house · villa · building · "
                                         "building_land · farm_land · shop · pharmacy · "
                                         "office · studio · room · kiosk · rest_house · "
                                         "warehouse · compound · workshop · farm · "
                                         "factory · station · tower."),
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
            min_rooms=request.query_params.get("min_rooms"),
            min_bathrooms=request.query_params.get("min_bathrooms"),
            finishing=request.query_params.get("finishing"),
            min_area=request.query_params.get("min_area"),
            max_area=request.query_params.get("max_area"),
            area_id=request.query_params.get("area_id"),
            sort=request.query_params.get("sort"),
            # قسمُ المشاريع فهرسٌ ثانٍ لا مرشِّحٌ على الخلاصة (MELK-0012):
            # وحداتُ المطوّرين لا تُخلَط بإعلانات الملّاك، فلكلٍّ سطحُه.
            section=request.query_params.get("section"),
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


class ListingPhotoView(APIView):
    """صورةُ إعلانٍ واحدة — عامّةٌ كالفهرس الذي تظهر فيه.

    **وتمريرٌ لا إعادةُ تشكيل**: البوّابةُ لا تقرأ الصورةَ ولا تُحوِّلها، وتقصر
    النوعَ على قائمةٍ مغلقة — فجارٌ يردّ `text/html` بعطبٍ أو بحقنٍ لا يصير
    صفحةً تعمل في أصل الموقع.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    # القائمةُ هي قائمةُ الخدمة نفسُها. ولو افترقتا لصار نوعٌ تقبله الخدمةُ
    # وترفضه البوّابة — وهو عطبٌ يظهر صورةً مكسورةً بلا رسالة.
    TYPES = ("image/jpeg", "image/png", "image/webp")

    @extend_schema(
        operation_id="getListingPhoto",
        summary="بايتاتُ صورةِ إعلان",
        responses={
            200: OpenApiResponse(description="بايتاتُ الصورة بنوعها."),
            404: OpenApiResponse(
                description="لا صورةَ بهذا المعرّف على إعلانٍ منشور. وغيرُ "
                            "المنشور لا يُفرَّق عن غير الموجود."
            ),
            503: _DOWNSTREAM,
        },
    )
    def get(self, request, listing_id, photo_id):
        try:
            content_type, body = catalog_listings.listing_photo(
                str(listing_id), str(photo_id)
            )
        except DownstreamUnavailable as exc:
            if exc.status == 404:
                return Response({"detail": "not found"}, status=404)
            return Response({"detail": str(exc.reason)}, status=503)
        except DownstreamError as exc:
            return Response({"detail": str(exc.reason)}, status=503)
        if content_type.split(";")[0].strip() not in self.TYPES:
            return Response({"detail": "not found"}, status=404)
        response = HttpResponse(body, content_type=content_type)
        response["Cache-Control"] = "public, max-age=31536000, immutable"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class ListingContactView(APIView):
    """رقمُ واتساب للإعلان — **خلف المصادقة** (قرارُ مالك المنتج، ٢٩ ديسمبر).

    MELK-0008 يسمح بواتساب صراحةً ويشترط شيئاً واحداً: **«أن لا يُعرض الرقمُ
    افتراضياً — فالآليةُ رضاً لا حَجر»**. فالموافقةُ على الإعلان، والكشفُ هنا.

    **ولمَ مسجَّلٌ وحدَه**: القرارُ يحفظ «أن لا يتصل بالمالك ستون غريباً في
    منتصف الليل». ومسارٌ عامٌّ يُفرغ الفهرسَ أرقاماً في طلباتٍ متتابعة، فيعيد
    الخيارَ المرفوض من بابٍ آخر.

    **ولا يُفرَّق من لم يأذن عن غير الموجود**: 404 للاثنين — والفرقُ نفسُه
    معلومةٌ عن المالك.
    """

    authentication_classes = [SessionTokenAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = ListingContactSerializer

    @extend_schema(
        operation_id="getListingContact",
        summary="رقمُ واتساب للإعلان، لمسجَّلٍ وحدَه",
        responses={
            200: ListingContactSerializer,
            401: OpenApiResponse(description="الكشفُ للمسجَّلين — رضاً لا حَجر."),
            404: OpenApiResponse(
                description="لا إعلانَ منشورٌ بهذا المعرّف، أو لم يأذن مالكُه "
                            "بواتساب. ولا يُفرَّق الحالان."
            ),
            503: _DOWNSTREAM,
        },
    )
    def get(self, request, listing_id):
        try:
            payload = catalog_listings.listing_contact(str(listing_id))
        except DownstreamUnavailable as exc:
            if exc.status == 404:
                return Response({"detail": "not found"}, status=404)
            return Response({"detail": str(exc.reason)}, status=503)
        except DownstreamError as exc:
            return Response({"detail": str(exc.reason)}, status=503)
        if not payload.get("whatsapp") or not payload.get("phone"):
            return Response({"detail": "not found"}, status=404)
        return Response(ListingContactSerializer({"phone": payload["phone"]}).data)


class AreaTreeView(APIView):
    """شجرةُ مصر الإدارية: عقدةٌ وأبناؤها.

    **عامّةٌ بلا مصادقة** كخلاصة الإعلانات: هي ما يُبنى منه التصفُّحُ وفتاتُ
    الخبز، وصفحةٌ خلف تسجيلِ دخولٍ لا تُفهرَس (MELK-0029).
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = AreaTreeSerializer

    @extend_schema(
        operation_id="areaTree",
        summary="عقدةٌ في شجرة مصر الإدارية وأبناؤها",
        parameters=[
            OpenApiParameter("area_id", str, description="معرّفُ العقدة، مثل EG13."),
            OpenApiParameter("path", str,
                             description="مسارُ الـ slugs مفصولاً بشرطة مائلة، "
                                         "مثل sharkia/abu-kabir. ويُحلّ داخل "
                                         "الأب لا في الشجرة كلِّها."),
            OpenApiParameter("level", str,
                             description="مستوياتُ الأبناء المطلوبة، مثل `1,2`. "
                                         "والافتراضُ المحافظةُ والمركز — والقرى "
                                         "في الشجرة ولا صفحاتِ لها بعد."),
        ],
        responses={200: AreaTreeSerializer, 404: _DOWNSTREAM, 503: _DOWNSTREAM},
    )
    def get(self, request):
        payload, failure = _from_unit(
            catalog_listings.areas,
            area_id=request.query_params.get("area_id"),
            path=request.query_params.get("path"),
            level=request.query_params.get("level"),
        )
        return failure or Response(payload)


class AreasWithListingsView(APIView):
    """العُقَدُ التي تحمل إعلاناً منشوراً، وعددُ ما تحمله.

    **وهذا ما يُولَّد منه الموقع**: لا صفحةَ ولا فهرسةَ لعقدةٍ فارغة
    (MELK-0031). والعدُّ مُجمَّعٌ صعوداً، فإعلانٌ على قريةٍ يظهر في عدّ مركزها
    ومحافظته — وبغير ذلك كانت المراكزُ الثلاثُمئة والخمسةُ والستون فارغةً
    والقرى مملوءةً، والقرى لا صفحاتِ لها اليوم.
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = AreaCountPageSerializer

    @extend_schema(
        operation_id="areasWithListings",
        summary="العُقَدُ التي تحمل إعلاناتٍ منشورة وعددُها",
        parameters=[
            OpenApiParameter("level", str,
                             description="مستوياتٌ مطلوبة، مثل `1,2`. والافتراضُ "
                                         "المحافظةُ والمركز."),
            OpenApiParameter("parent_id", str, description="أبناءُ هذه العقدة وحدَهم."),
            OpenApiParameter("section", str,
                             description="`developments` لعدّ وحدات المطوّرين. "
                                         "والافتراضُ الملّاك، كالخلاصة (MELK-0012)."),
        ],
        responses={200: AreaCountPageSerializer, 503: _DOWNSTREAM},
    )
    def get(self, request):
        payload, failure = _from_unit(
            catalog_listings.areas_with_listings,
            level=request.query_params.get("level"),
            parent_id=request.query_params.get("parent_id"),
            section=request.query_params.get("section"),
        )
        return failure or Response(payload)


class AreaShapesView(APIView):
    """حدودُ الأبناءِ للرسم على الخريطة — GeoJSON.

    **شاشةُ الدخول خريطةٌ لا قائمة** (قرارُ مالك المنتج، ٢١ ديسمبر ٢٠٢٦): يذهب
    المستخدمُ إلى محافظته ثم مركزه ثم قريته على خريطة مصر. وهذا ما يُغذّيها.

    وأبناءُ عقدةٍ واحدةٍ في كلِّ نداء: محافظاتُ مصر ١٨٣ كيلوبايت، ومراكزُ
    محافظةٍ واحدةٍ بين ٤٥ و٩٢ — ومراكزُ مصر كلُّها دفعةً واحدةً ١٫٤ ميجابايت.
    **فالتدرُّجُ هو ما يجعلها محتمَلةً على شبكةٍ مصرية.**

    وتُرجع مجموعةً فارغةً ما لم يُشغَّل `db/reference/load_boundaries.py`:
    المضلّعاتُ ليست في الهجرات (٧٫٢ مليون نقطة)، والواجهةُ ترجع عندها إلى
    القائمة المنسدلة.
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = AreaShapesSerializer

    @extend_schema(
        operation_id="areaShapes",
        summary="حدودُ الأبناء GeoJSON للخريطة",
        parameters=[
            OpenApiParameter("parent_id", str,
                             description="أبناءُ هذه العقدة. وبلا قيمةٍ تُرجع "
                                         "المحافظاتِ السبعَ والعشرين."),
            OpenApiParameter("level", int,
                             description="حصرُ المُرجَع في مستوىً واحد."),
        ],
        responses={200: AreaShapesSerializer, 503: _DOWNSTREAM},
    )
    def get(self, request):
        payload, failure = _from_unit(
            catalog_listings.areas_shapes,
            parent_id=request.query_params.get("parent_id"),
            level=request.query_params.get("level"),
        )
        return failure or Response(payload)


def _client_ip(request) -> str | None:
    """عنوانُ الزائر — من ترويسةٍ مُسمّاةٍ صراحةً، وإلا `REMOTE_ADDR`.

    **وترويسةٌ يُوثَق بها بلا شرطٍ هي ترويسةٌ يكتبها الزائرُ بنفسه**: سطرٌ واحدٌ
    في `curl` يجعل جغرافيتَه ما شاء، ويُبنى تقريرُ الحملة على ما لفّقه. فلا تُقرأ
    إلا إن سُمّيت في `TRUSTED_CLIENT_IP_HEADER` — أي في نشرةٍ يُعرف فيها أن الوكيل
    يكتبها **ويَمسح ما جاء من الخارج**. وبغير ضبطٍ يبقى `REMOTE_ADDR`، وهو خطأٌ
    آمن: يُفقد دقةً ولا يَقبل تزويراً.
    """
    header = getattr(settings, "TRUSTED_CLIENT_IP_HEADER", "")
    if header:
        raw = request.META.get(header, "")
        if raw:
            # الأيسرُ هو الزائر حين يُلحِق الوكيلُ نفسَه — وهذا شرطُ الثقة أعلاه.
            return raw.split(",")[0].strip() or None
    return request.META.get("REMOTE_ADDR") or None


class VisitEventView(APIView):
    """يستقبل حدثَ تصفُّحٍ واحداً — للمشترك ولغير المشترك (MELK-0051).

    **عامّةٌ بلا مصادقة بقصد**: أكثرُ ما يُقاس زيارةُ من لم يسجّل، وهي قناةُ
    الاكتساب كلُّها (MELK-0029). والمعرّفُ مستعارٌ لا هوية.

    **ولا يُربط زائرٌ بحسابٍ من هنا**: الربطُ يقع في مسار تسجيل الدخول حين
    تُصدَر الجلسة، لأن نقطةً عامّةً تربط زائراً بحسابٍ تجعل أيَّ أحدٍ ينسب
    تصفُّحَه إلى حسابِ غيره — تلويثُ القياس من الخارج بلا مصادقة.
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = VisitAckSerializer

    @extend_schema(
        operation_id="recordVisitEvent",
        summary="يُسجّل حدثَ تصفُّحٍ ويُرجع معرّفَي الزائر والجلسة",
        request=VisitEventRequestSerializer,
        responses={201: VisitAckSerializer, 400: _DOWNSTREAM, 503: _DOWNSTREAM},
    )
    def post(self, request):
        form = VisitEventRequestSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        body = dict(form.validated_data)
        for key in ("visitor_id", "visit_id"):
            if body.get(key) is not None:
                body[key] = str(body[key])
        for key in ("price_min", "price_max"):
            if body.get(key) is not None:
                body[key] = str(body[key])
        # **والعنوانُ يُضاف هنا لا يُقبل من الجسم**: لو قُبل منه لأعلن كلُّ زائرٍ
        # جغرافيةً ليست له. والجغرافيا المشتقّةُ منه ليست بعد: مزوّدُ الاشتقاق
        # بندٌ مفتوحٌ في MELK-0051، وحتى يُحسم تبقى البصمةُ وحدَها — وهي تُميّز
        # العائدَ وهو أكثرُ ما يفيد القياسَ من العنوان أصلاً.
        body["ip"] = _client_ip(request)
        payload, failure = _from_unit(analytics.record_visit_event, body)
        return failure or Response(payload, status=201)


class SessionView(APIView):
    """رمزُ التفويض من Keycloak ← رمزُ وصول (MELK-0042).

    **غيرُ مُصادَقٍ بقصد**: هو الطريقُ إلى الرمز، فلا رمزَ يُطلب فيه. ولا يُنشئ
    حساباً: الصفُّ يُنشأ عند أول طلبٍ مُصادَق (`authentication.py`)، فمسارٌ واحدٌ
    يُنشئه لا اثنان.

    **ولا يُفصَّل الرفض**: رمزٌ خاطئٌ أو مُستعمَلٌ أو منتهٍ كلُّها 400 واحدة —
    التفريقُ يقول للمحاوِل أيَّ طرفٍ أصاب، والمستخدمُ لا يفعل بالفرق شيئاً.
    """

    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = SessionSerializer

    @extend_schema(
        operation_id="createSession",
        summary="يُبادل رمزَ تفويضٍ من Keycloak برمز وصول",
        request=SessionRequestSerializer,
        responses={
            201: SessionSerializer,
            400: OpenApiResponse(description="رمزُ التفويض لم يُقبل: خاطئٌ أو "
                                             "مُستعمَلٌ أو منتهٍ. يُبدأ الدخولُ من جديد."),
            503: OpenApiResponse(description="Keycloak لم يُجب، فلا جلسة."),
        },
    )
    def post(self, request):
        form = SessionRequestSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            answer = keycloak.exchange_code(**form.validated_data)
        except keycloak.GrantRejected:
            return Response({"detail": "رمزُ الدخول لم يُقبل. ابدأ الدخولَ من جديد."},
                            status=400)
        except DownstreamUnavailable as exc:
            return Response({"detail": f"{exc.service} could not be reached"}, status=503)
        body = {
            "access_token": answer["access_token"],
            "expires_in": int(answer.get("expires_in") or 0),
        }
        if answer.get("id_token"):
            body["id_token"] = answer["id_token"]
        # **ورمزُ التجديد لا يُعاد** إلى الويب في هذه الخطوة: الجلسةُ تنتهي بانتهاء
        # رمز الوصول، وKeycloak يُدخِل صاحبَ جلسته ثانيةً بلا كلمة مرور. والتجديدُ
        # عملٌ يُقرَّر مع تذكرة 09، لا سرٌّ يُحفظ في المتصفح بلا من يستعمله.
        return Response(SessionSerializer(body).data, status=201)
