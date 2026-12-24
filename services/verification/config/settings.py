"""Settings for the `verification` service.

**هي التي تُقرِّر، ولا تَنشر.** قرارُ المراجِع يقع هنا، ثم يُنقل إسقاطاً محلياً
إلى `listings` بنداءٍ بين الخدمتين — لا بانضمامٍ عبر الحدّ (MELK-0014 ·
MELK-0022). فهذه الخدمةُ لا صلاحيةَ لها على مخطط `listings` أصلاً.

**ولوحةُ المراجعة نطاقٌ مستقلٌّ على هذه الخدمة نفسِها** (MELK-0025): لا خدمةَ
واجهةٍ ثانية، لأن المستنداتِ ومفاتيحَها مملوكةٌ لهذه الخدمة بحدِّ ثقةٍ مسجَّل —
وخدمةٌ ثانية تحتاج أن تصل إليها، أي تُنشئ **منفذاً ثانياً إلى نفس المخزن
السرّي**. فالفصلُ بالنطاق والمصادقة والشبكة، لا بعدد العمليات.
"""
import os

from _shared.settings_base import base_settings, database_config

globals().update(
    base_settings(
        service="verification",
        installed_apps=["verification.api"],
    )
)

DATABASES = database_config("verification")
APP_SCHEMAS = {"default": "verification"}

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# عنوانُ وحدة `catalog_listings` لنقل القرار إسقاطاً. **والنداءُ بين الخدمتين
# هو الـ saga**: القرارُ يقع هنا أولاً ويُحفظ، ثم يُنقل — فسقوطُ النقل لا يُضيّع
# القرار، وحلقةُ الاستدراك (`project_decisions`) تعيد المحاولة.
CATALOG_LISTINGS_BASE_URL = os.environ.get("CATALOG_LISTINGS_BASE_URL", "")
if CATALOG_LISTINGS_BASE_URL and not CATALOG_LISTINGS_BASE_URL.startswith(
    ("http://", "https://")
):
    raise ValueError(
        "CATALOG_LISTINGS_BASE_URL بلا مخطط (http/https): "
        f"{CATALOG_LISTINGS_BASE_URL!r}"
    )

# **جلساتُ اللوحة قصيرة** (MELK-0025). وقيمةٌ مضبوطة لا ثابتٌ في الكود
# (MELK-0023): شاشةٌ مفتوحةٌ على بطاقاتِ الناس في مكتبٍ فارغ هي الخطرُ الذي
# يقصده القرار.
REVIEW_SESSION_MINUTES = int(os.environ.get("REVIEW_SESSION_MINUTES", "30"))
REVIEW_QUEUE_PAGE_SIZE = int(os.environ.get("REVIEW_QUEUE_PAGE_SIZE", "25"))


# ═══════════ لوحةُ المراجعة ═══════════
# **قوالبُ هذه الخدمة وحدَها.** اللوحةُ تُصيَّر هنا لا في تطبيق الويب
# (MELK-0025): المستنداتُ ومفاتيحُها مملوكةٌ لهذه الخدمة، وخدمةُ واجهةٍ ثانية
# تحتاج منفذاً ثانياً إلى المخزن السرّي.
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "DIRS": [],
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.csrf",
            ]
        },
    }
]

# **حارسُ CSRF للوحة وحدَها.** نقاطُ DRF معفاةٌ بطبيعتها (لا مصادقةَ جلسةٍ
# فيها)، واللوحةُ نماذجُ HTML حقيقيةٌ تُرسل قرارَ قبولٍ أو رفض — فموقعٌ آخر
# يستطيع إرسالَ ذلك القرار نيابةً عن مراجِعٍ مفتوحةٍ جلستُه ما لم يُحرَس.
MIDDLEWARE = [*MIDDLEWARE, "django.middleware.csrf.CsrfViewMiddleware"]  # noqa: F405
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
