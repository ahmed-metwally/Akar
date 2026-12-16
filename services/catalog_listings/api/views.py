"""السطحُ الداخليّ لوحدة `catalog` + `listings`.

**لا يراه عميلٌ بحال**: الـ Gateway هو السطحُ الوحيد المواجه (MELK-0014)، وهذه
المسارات تحت `/internal/` لا تُوجَّه من الخارج. فالصلاحيةُ هنا مفتوحةٌ **بقصد
معلن** لا بنسيان: الحدُّ شبكيّ، وDRF يرفض افتراضاً فلا بدّ من إعلانٍ صريح.
"""
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog_listings.api import read


class ListingFeedView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        section = request.query_params.get("section")
        return Response(
            read.feed(
                q=request.query_params.get("q"),
                sort=request.query_params.get("sort"),
                purpose=request.query_params.get("purpose"),
                markaz=request.query_params.get("markaz"),
                property_type=request.query_params.get("property_type"),
                min_price=request.query_params.get("min_price"),
                max_price=request.query_params.get("max_price"),
                # قسمُ المشاريع يُطلب باسمه، وما عداه ملّاك — والافتراضُ لا يُشتقّ
                # من مدخلٍ حرّ: قيمةٌ غيرُ معروفة تعني الملّاك، لا «كلَّ شيء».
                seller_type="developer" if section == "developments" else "owner",
                page=request.query_params.get("page", 1),
                page_size=request.query_params.get("page_size"),
            )
        )


class ListingDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, listing_id):
        view = read.detail(listing_id)
        if view is None:
            return Response({"detail": "not found"}, status=404)
        return Response(view)
