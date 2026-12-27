"""السطحُ الداخليُّ لخدمة `analytics`.

**لا يراه عميلٌ بحال**: الـ Gateway هو السطحُ الوحيد المواجه (MELK-0014)، وهذه
المسارات تحت `/internal/` لا تُوجَّه من الخارج. فالصلاحيةُ هنا مفتوحةٌ **بقصد
معلن** لا بنسيان: الحدُّ شبكيّ، وDRF يرفض افتراضاً فلا بدّ من إعلانٍ صريح.

**ولا مسارَ قراءةٍ هنا**: دورُ الخدمة لا يملك `select` على ما يكتب أصلاً
(MELK-0025 · `capture.py`). فلوحةُ الإدارة تُقرأ بهويةٍ إدارية، لا من هذا السطح.
"""
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from analytics.api import capture


class VisitEventView(APIView):
    """يستقبل حدثَ تصفُّحٍ واحداً من البوّابة.

    **والعنوانُ لا يُستنتَج هنا**: هذه الوحدةُ خلف البوّابة، فـ`REMOTE_ADDR`
    عندها عنوانُ البوّابة لا عنوانُ الزائر. فتُمرَّر الجغرافيا والعنوانُ من
    البوّابة صراحةً — **وهي وحدَها من يَعرف أيَّ ترويسةٍ يُوثَق بها** في نشرتها.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        try:
            result = capture.record(
                visitor_id=body.get("visitor_id"),
                visit_id=body.get("visit_id"),
                kind=body.get("kind", "page_view"),
                entry_path=body.get("entry_path"),
                referrer_host=body.get("referrer_host"),
                utm_source=body.get("utm_source"),
                utm_medium=body.get("utm_medium"),
                utm_campaign=body.get("utm_campaign"),
                device=body.get("device"),
                locale=body.get("locale"),
                country=body.get("country"),
                admin_area_code=body.get("admin_area_code"),
                city=body.get("city"),
                geo_source=body.get("geo_source"),
                geo_accuracy_m=body.get("geo_accuracy_m"),
                ip=body.get("ip"),
                area_id=body.get("area_id"),
                purpose=body.get("purpose"),
                property_type=body.get("property_type"),
                price_min=body.get("price_min"),
                price_max=body.get("price_max"),
                listing_reference=body.get("listing_reference"),
                detail=body.get("detail"),
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(result, status=201)


class VisitorLinkView(APIView):
    """يَربط زائراً بحسابٍ عند تسجيل الدخول."""

    permission_classes = [AllowAny]

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        try:
            linked = capture.link_account(
                visitor_id=body.get("visitor_id"),
                account_id=body.get("account_id"),
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        # **و«لم يُربط» ليست خطأً**: زائرٌ مربوطٌ من قبلُ حالةٌ صحيحةٌ متوقَّعة،
        # وردُّ ٤٠٩ عليها يجعل الواجهةَ تُعيد المحاولةَ على ما لا يُعاد.
        return Response({"linked": linked}, status=200)
