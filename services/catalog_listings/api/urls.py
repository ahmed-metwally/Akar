"""مساراتٌ داخلية. العقدُ الذي يعتمد عليه الـ Gateway:

    GET /internal/listings            -> صفحةٌ من الإعلانات المنشورة
    GET /internal/listings/<uuid>     -> إعلانٌ واحد بهوية عقاره وتاريخ سعره
    POST /internal/ownership-proof    -> قرارُ `verification` يصل، فيُنشر ما ينتظره
    GET /internal/areas               -> عقدةٌ وأبناؤها من شجرة مصر الإدارية
    GET /internal/areas/with-listings -> ما يحمل إعلاناً منشوراً، وعددُه
    GET /internal/areas/shapes        -> حدودُ الأبناء GeoJSON للخريطة
"""
from django.urls import path

from catalog_listings.api.views import (
    AreaShapesView,
    AreasWithListingsView,
    AreaTreeView,
    ListingDetailView,
    ListingFeedView,
    OwnershipProofView,
)

urlpatterns = [
    path("listings", ListingFeedView.as_view(), name="internal-listing-feed"),
    path("listings/<uuid:listing_id>", ListingDetailView.as_view(),
         name="internal-listing-detail"),
    path("ownership-proof", OwnershipProofView.as_view(),
         name="internal-ownership-proof"),
    path("areas", AreaTreeView.as_view(), name="internal-areas"),
    path("areas/with-listings", AreasWithListingsView.as_view(),
         name="internal-areas-with-listings"),
    path("areas/shapes", AreaShapesView.as_view(), name="internal-areas-shapes"),
]
