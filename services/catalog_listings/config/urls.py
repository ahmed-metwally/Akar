"""خريطةُ مسارات وحدة `catalog` + `listings`.

مساراتٌ داخلية وحدها: هذه الوحدةُ لا يراها عميل، والـ Gateway هو السطحُ الوحيد
المواجه (MELK-0014).

**وسطحُ الإدارة تحت `/internal/` كغيره** (#74): لا لوحةَ Django ولا مسارَ
مواجِه. والعلّةُ التي كانت تمنع أيَّ مسارِ إدارة — أن ما يتجاوز طبقةَ الهوية
يعمل بهويةٍ فارغة فتُطابق كلُّ سياسةٍ لا شيء (MELK-0025) — **تُعالَج فيه لا
تُتجاوَز**: `require_identity()` في أوله فيفشل بصوت، ثم `app_is_admin()`.
"""
from django.urls import include, path

# `/healthz` و`/readyz` تُجابان في `_shared.health.HealthMiddleware` قبل طبقة
# الهوية، فلا مسارَ لهما هنا.
urlpatterns = [
    path("internal/", include("catalog_listings.api.urls")),
]
