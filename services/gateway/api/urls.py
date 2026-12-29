from django.urls import path

from api.views import (
    AreaShapesView,
    AreasWithListingsView,
    AreaTreeView,
    ListingContactView,
    ListingDetailView,
    ListingFeedView,
    ListingPhotoView,
    ListingSearchView,
    MeView,
    VisitEventView,
    RegistrationStartView,
    RegistrationVerifyView,
)

urlpatterns = [
    path("me", MeView.as_view(), name="me"),
    # `search` قبل المعرّف: محوّلُ `uuid` لا يطابق الكلمة أصلاً، والترتيبُ
    # مكتوبٌ كي لا يصير الأمرُ معتمداً على تفصيلٍ في المحوّل.
    path("listings", ListingFeedView.as_view(), name="listing-feed"),
    path("listings/search", ListingSearchView.as_view(), name="listing-search"),
    path("listings/<uuid:listing_id>/photos/<uuid:photo_id>",
         ListingPhotoView.as_view(), name="listing-photo"),
    path("listings/<uuid:listing_id>/contact",
         ListingContactView.as_view(), name="listing-contact"),
    path("listings/<uuid:listing_id>", ListingDetailView.as_view(), name="listing-detail"),
    # شجرةُ المناطق: `with-listings` قبل العام كي لا يبتلعها مسارٌ أوسع.
    path("areas", AreaTreeView.as_view(), name="area-tree"),
    path("areas/with-listings", AreasWithListingsView.as_view(),
         name="areas-with-listings"),
    path("areas/shapes", AreaShapesView.as_view(), name="area-shapes"),
    # قياسُ الزيارة (MELK-0051). عامّةٌ لأن أكثرَ ما يُقاس زيارةُ من لم يسجّل.
    path("visits", VisitEventView.as_view(), name="visit-event"),

    # **التسجيل: النقطتان العامّتان الوحيدتان مع القياس** (#252 · #65).
    path("registration/start", RegistrationStartView.as_view(),
         name="registration-start"),
    path("registration/verify", RegistrationVerifyView.as_view(),
         name="registration-verify"),
]
