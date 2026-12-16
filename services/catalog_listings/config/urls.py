"""خريطةُ مسارات وحدة `catalog` + `listings`.

مساراتٌ داخلية وحدها: هذه الوحدةُ لا يراها عميل، والـ Gateway هو السطحُ الوحيد
المواجه (MELK-0014). ولا مسارَ إدارة: أيُّ مسارٍ يتجاوز طبقةَ الهوية يعمل بهويةٍ
فارغة فتُطابق كلُّ سياسةٍ لا شيء (MELK-0025).
"""
from django.urls import include, path

# `/healthz` و`/readyz` تُجابان في `_shared.health.HealthMiddleware` قبل طبقة
# الهوية، فلا مسارَ لهما هنا.
urlpatterns = [
    path("internal/", include("catalog_listings.api.urls")),
]
