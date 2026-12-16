"""مساراتٌ داخلية. العقدُ الذي يعتمد عليه الـ Gateway:

    GET /internal/listings            -> صفحةٌ من الإعلانات المنشورة
    GET /internal/listings/<uuid>     -> إعلانٌ واحد بهوية عقاره وتاريخ سعره
"""
from django.urls import path

from catalog_listings.api.views import ListingDetailView, ListingFeedView

urlpatterns = [
    path("listings", ListingFeedView.as_view(), name="internal-listing-feed"),
    path("listings/<uuid:listing_id>", ListingDetailView.as_view(),
         name="internal-listing-detail"),
]
