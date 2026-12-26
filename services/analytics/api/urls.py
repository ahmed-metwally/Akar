"""مساراتٌ داخلية. العقدُ الذي يعتمد عليه الـ Gateway:

    POST /internal/visit-events   -> يُسجّل حدثَ تصفُّح، ويُرجع معرّفَي الزائر والجلسة
    POST /internal/visitor-link   -> يَربط زائراً بحسابٍ عند تسجيل الدخول

**ولا `GET` واحد**: دورُ الخدمة لا يملك `select` على ما يكتب (MELK-0025).
"""
from django.urls import path

from analytics.api.views import VisitEventView, VisitorLinkView

urlpatterns = [
    path("visit-events", VisitEventView.as_view(), name="internal-visit-events"),
    path("visitor-link", VisitorLinkView.as_view(), name="internal-visitor-link"),
]
