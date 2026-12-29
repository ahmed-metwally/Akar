"""مساراتٌ داخلية. العقدُ الذي يعتمد عليه الـ Gateway:

    GET /internal/listings            -> صفحةٌ من الإعلانات المنشورة
    GET /internal/listings/<uuid>     -> إعلانٌ واحد بهوية عقاره وتاريخ سعره
    GET /internal/listings/<uuid>/photos/<uuid> -> بايتاتُ صورةٍ واحدة
    GET /internal/listings/<uuid>/contact -> أذِن المالكُ بواتساب؟ (بلا رقم)
    POST /internal/ownership-proof    -> قرارُ `verification` يصل، فيُنشر ما ينتظره
    GET /internal/areas               -> عقدةٌ وأبناؤها من شجرة مصر الإدارية
    GET /internal/areas/with-listings -> ما يحمل إعلاناً منشوراً، وعددُه
    GET /internal/areas/shapes        -> حدودُ الأبناء GeoJSON للخريطة

وسطحٌ إداريٌّ لصنفي الشغل اللذين لا مسارَ HTTP طبيعياً لهما (#74 · §ت-5):

    POST /internal/admin/jobs/<name>        -> مهمةٌ دورية
    POST /internal/admin/events/<contract>  -> مستهلكُ حدثٍ يقبل الحِمل

**ولا سيمَ ثالث**: التسجيلُ في `JOBS` و`CONSUMERS` لا بفتح مسار.
"""
from django.urls import path

from catalog_listings.api.admin_surface import EventView, JobView
from catalog_listings.api.views import (
    AreaShapesView,
    AreasWithListingsView,
    AreaTreeView,
    ListingContactView,
    ListingDetailView,
    ListingFeedView,
    ListingPhotoView,
    OwnershipProofView,
)

urlpatterns = [
    path("listings", ListingFeedView.as_view(), name="internal-listing-feed"),
    # قبل مسار المعرّف المفرد: ذاك `<uuid:listing_id>` وحدَه فلا يبتلع ما بعده،
    # والترتيبُ مكتوبٌ كي لا يعتمد الأمرُ على تفصيلٍ في المحوّل.
    path("listings/<uuid:listing_id>/photos/<uuid:photo_id>",
         ListingPhotoView.as_view(), name="internal-listing-photo"),
    path("listings/<uuid:listing_id>/contact",
         ListingContactView.as_view(), name="internal-listing-contact"),
    path("listings/<uuid:listing_id>", ListingDetailView.as_view(),
         name="internal-listing-detail"),
    path("ownership-proof", OwnershipProofView.as_view(),
         name="internal-ownership-proof"),
    path("areas", AreaTreeView.as_view(), name="internal-areas"),
    path("areas/with-listings", AreasWithListingsView.as_view(),
         name="internal-areas-with-listings"),
    path("areas/shapes", AreaShapesView.as_view(), name="internal-areas-shapes"),
    path("admin/jobs/<str:name>", JobView.as_view(), name="internal-admin-job"),
    path("admin/events/<str:name>", EventView.as_view(), name="internal-admin-event"),
]
