"""Settings for the `identity` service.

Deploy unit of its own (MELK-0014). Owns app_user, device_binding,
phone_challenge and push_token, and nothing else. No geometry, so no GIS.
"""
import os

from django.core.exceptions import ImproperlyConfigured

from _shared.settings_base import base_settings

globals().update(
    base_settings(
        service="identity",
        installed_apps=["identity.api"],
    )
)

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# يوقّع رمزَ الوصول. **هذا السطحُ يُصدره والبوابةُ تتحقّق منه** — فهو سرٌّ بين
# اثنين لا ثالثَ لهما، ولذلك يُقرأ هنا لا في المصنع المشترك: مصنعٌ تدمجه كلُّ
# خدمةٍ يُسلّم المفتاحَ إلى `catalog` و`listings` و`payments` وسائرِها، فأيُّ
# واحدةٍ منها حملت بيئتُها المتغيّرَ صكّت رمزاً تقبله البوابة.
#
# وغيطُ البوابة يذكر #65 مُصدِراً: هذا هو الطرفُ الآخرُ من ذلك السطر.
SESSION_TOKEN_KEY = os.environ.get("SESSION_TOKEN_KEY", "")

# ومفتاحٌ فارغٌ يجعل كلَّ رمزٍ مزوَّرٍ يتحقّق، فالسطحُ يمتنع عن الإقلاع بدل أن
# يُقلع ثم يردَّ كلَّ تسجيلٍ بخطأٍ غيرِ مُعالَج. والخللُ يُرى وقتَ النشر لا
# خمسَ مئةٍ لكل طلبٍ بعده.
if not SESSION_TOKEN_KEY:
    raise ImproperlyConfigured(
        "SESSION_TOKEN_KEY must be set: `identity` issues access tokens with it"
    )
