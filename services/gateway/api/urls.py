from django.urls import path

from api.views import ListingDetailView, ListingFeedView, ListingSearchView, MeView

urlpatterns = [
    path("me", MeView.as_view(), name="me"),
    # `search` قبل المعرّف: محوّلُ `uuid` لا يطابق الكلمة أصلاً، والترتيبُ
    # مكتوبٌ كي لا يصير الأمرُ معتمداً على تفصيلٍ في المحوّل.
    path("listings", ListingFeedView.as_view(), name="listing-feed"),
    path("listings/search", ListingSearchView.as_view(), name="listing-search"),
    path("listings/<uuid:listing_id>", ListingDetailView.as_view(), name="listing-detail"),
]
