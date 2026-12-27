from django.urls import include, path

urlpatterns = [path("", include("verification.api.urls"))]
