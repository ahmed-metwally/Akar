"""URL map for the `identity` service.

Only the service's own routes live here. There is no admin route: any path that
bypasses the identity middleware runs with an empty identity and every RLS
policy matches nothing (MELK-0025).
"""
from django.urls import include, path

# /healthz and /readyz are answered by _shared.health.HealthMiddleware, ahead of
# the identity layer, and so have no route here.
urlpatterns = [
    # تحت `internal/` كبقية الخدمات، وكما ينادي عميلُ البوّابة فعلاً
    # (`gateway/clients/identity.py`). وكان `api/v1/` هنا ولا شيءَ خلفه،
    # فكان #65 سيصطدم بعدم تطابقٍ لا يظهر إلا وقت النداء.
    path("internal/", include("identity.api.urls")),
]
