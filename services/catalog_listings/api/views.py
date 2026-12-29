"""السطحُ الداخليّ لوحدة `catalog` + `listings`.

**لا يراه عميلٌ بحال**: الـ Gateway هو السطحُ الوحيد المواجه (MELK-0014)، وهذه
المسارات تحت `/internal/` لا تُوجَّه من الخارج. فالصلاحيةُ هنا مفتوحةٌ **بقصد
معلن** لا بنسيان: الحدُّ شبكيّ، وDRF يرفض افتراضاً فلا بدّ من إعلانٍ صريح.
"""
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from django.http import HttpResponse

from catalog_listings.api import areas, media, publish, read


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
                min_rooms=request.query_params.get("min_rooms"),
                min_bathrooms=request.query_params.get("min_bathrooms"),
                finishing=request.query_params.get("finishing"),
                area_id=request.query_params.get("area_id"),
                min_area=request.query_params.get("min_area"),
                max_area=request.query_params.get("max_area"),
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


class OwnershipProofView(APIView):
    """يستقبل قرارَ `verification` وينشر ما ينتظره.

    **والخطوةُ الثانية من الـ saga.** القرارُ محفوظٌ هناك قبل أن يصل هنا، فهذه
    الوحدةُ لا تتحقق منه — **ولا تستطيع**: لا صلاحيةَ لها على مخطط
    `verification` أصلاً (MELK-0022). والمعرّفُ محفوظٌ على الإعلان كي يكون
    الادّعاءُ مراجَعاً بعد وقوعه.

    والمسارُ تحت `/internal/`: الحدُّ شبكيّ، ولا يصل من الخارج (MELK-0014).
    """

    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        missing = [k for k in ("lister_id", "property_id", "decision_id")
                   if not data.get(k)]
        if missing:
            return Response(
                {"detail": f"حقولٌ ناقصة: {', '.join(missing)}"}, status=400
            )

        actor = data.get("actor_id") or data["lister_id"]
        try:
            result = publish.apply_ownership_proof(
                admin_id=actor,
                lister_id=data["lister_id"],
                property_id=data["property_id"],
                decision_id=data["decision_id"],
            )
        except Exception as exc:  # noqa: BLE001
            # ونصُّ الخطأ يُمرَّر كما هو: دوالُّ القاعدة تسمّي الشرطَ الذي سقط
            # («لا نشرَ بغير دليل ملكية»، «للعقار إعلانٌ منشورٌ بنفس الغرض»)،
            # وابتلاعُه هنا يجعل الاستدراكَ يُعيد المحاولة على خطأٍ دائم.
            return Response({"detail": str(exc)}, status=409)

        return Response(result)


def _levels(raw):
    """`?level=1,2` أو `?level=3`. والفراغُ يعني الافتراضَ لا «كلَّ شيء»."""
    if not raw:
        return None
    wanted = [int(p) for p in str(raw).replace(" ", "").split(",") if p.isdigit()]
    return wanted or None


class AreaTreeView(APIView):
    """عقدةٌ وأبناؤها — ما تُبنى به فتاتُ الخبز وقوائمُ التصفُّح.

    وبلا عقدةٍ تُرجع المحافظاتِ السبعَ والعشرين، وهي جذرُ الشجرة.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        area_id = request.query_params.get("area_id")
        slugs = [p for p in (request.query_params.get("path") or "").split("/") if p]

        found = None
        if slugs:
            # **المسارُ يُحلّ داخل الأب**: «الرياض» قريةٌ في أكثر من مركز،
            # والـ slug فريدٌ داخل أبيه لا في الشجرة كلِّها.
            found = areas.by_slug(slugs)
            if found is None:
                return Response({"detail": "not found"}, status=404)
            area_id = found["id"]
        elif area_id:
            found = areas.node(area_id)
            if found is None:
                return Response({"detail": "not found"}, status=404)

        return Response({
            "node": found,
            "children": areas.children(area_id, _levels(request.query_params.get("level"))),
        })


class AreasWithListingsView(APIView):
    """العُقَدُ التي تحمل إعلاناً منشوراً، وعددُ ما تحمله.

    **وهذا ما يُولَّد منه الموقعُ ويُفهرَس** (MELK-0031): لا صفحةَ لعقدةٍ فارغة.
    ٥٧١٦ صفحةً تقول «لا إعلاناتِ هنا» هي بعينها ما يَعدّه محرِّكُ البحث محتوىً
    هزيلاً فيُضعِف النطاقَ كلَّه — والصفحةُ تُفتح لمن يزورها، ولا تُفهرَس.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "items": areas.with_listings(
                levels=_levels(request.query_params.get("level")),
                parent_id=request.query_params.get("parent_id"),
                seller_type=("developer"
                             if request.query_params.get("section") == "developments"
                             else "owner"),
            )
        })


class AreaShapesView(APIView):
    """حدودُ الأبناءِ للرسم — GeoJSON جاهز.

    **شاشةُ الدخول خريطة**: مصرُ ← المحافظةُ ← المركزُ ← القرية. وأبناءُ عقدةٍ
    واحدةٍ في كلِّ نداء، لا الطبقةُ كلُّها.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        level = request.query_params.get("level")
        return Response(areas.shapes(
            parent_id=request.query_params.get("parent_id"),
            level=int(level) if level and level.isdigit() else None,
        ))


class ListingPhotoView(APIView):
    """بايتاتُ صورةٍ واحدة. والصلاحيةُ في سياسة القاعدة لا هنا (انظر `media`)."""

    permission_classes = [AllowAny]

    def get(self, request, listing_id, photo_id):
        found = media.photo_bytes(str(listing_id), str(photo_id))
        if found is None:
            return Response({"detail": "not found"}, status=404)
        content_type, body = found
        response = HttpResponse(body, content_type=content_type)
        # **والصورةُ لا تُستبدَل تحت معرّفها**: معرّفُ الصورة يُولَّد مع الصف،
        # فبايتاتُه ثابتةٌ ما دام موجوداً. فالتخزينُ الطويلُ أمينٌ هنا، بخلاف
        # مسارٍ يحمل رقماً ترتيبياً يتغيّر محتواه عند حذف صورةٍ قبله.
        response["Cache-Control"] = "public, max-age=31536000, immutable"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class ListingContactView(APIView):
    """موافقةُ التواصل. بلا رقم — انظر `read.contact`."""

    permission_classes = [AllowAny]

    def get(self, request, listing_id):
        found = read.contact(str(listing_id))
        if found is None:
            return Response({"detail": "not found"}, status=404)
        return Response(found)
