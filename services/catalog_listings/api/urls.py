"""مساراتٌ داخلية. العقدُ الذي يعتمد عليه الـ Gateway:

    GET /internal/listings            -> صفحةٌ من الإعلانات المنشورة
    GET /internal/listings/<uuid>     -> إعلانٌ واحد بهوية عقاره وتاريخ سعره

وسطحٌ إداريٌّ لصنفي الشغل اللذين لا مسارَ HTTP طبيعياً لهما (#74 · §ت-5):

    POST /internal/admin/jobs/<name>        -> مهمةٌ دورية
    POST /internal/admin/events/<contract>  -> مستهلكُ حدثٍ يقبل الحِمل

**ولا سيمَ ثالث**: التسجيلُ في `JOBS` و`CONSUMERS` لا بفتح مسار.
"""
from django.urls import path

from catalog_listings.api.admin_surface import EventView, JobView
from catalog_listings.api.views import ListingDetailView, ListingFeedView

urlpatterns = [
    path("listings", ListingFeedView.as_view(), name="internal-listing-feed"),
    path("listings/<uuid:listing_id>", ListingDetailView.as_view(),
         name="internal-listing-detail"),
    path("admin/jobs/<str:name>", JobView.as_view(), name="internal-admin-job"),
    path("admin/events/<str:name>", EventView.as_view(), name="internal-admin-event"),
]
