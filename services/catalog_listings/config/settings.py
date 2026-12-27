"""Settings for the `catalog` + `listings` deploy unit.

**وحدةُ نشرٍ واحدة بمخططين منفصلين** (MELK-0022). والسببُ مكتوبٌ في القرار:
`listings` ملزمةٌ بحفظ ثابتٍ يشير إلى العقار وهي لا تملكه، والمخرجان الآخران
كلاهما سيّئ — نسخةٌ محلية من الهوية (الأصلُ في خدمتين باتساقٍ مؤجَّل) أو نداءٌ
متزامن في المسار الحرج.

**ومخططان في وحدةٍ واحدة ليسا قاعدةً مشتركة**: اتصالان بدورين، لكلِّ دورٍ مخططُه
وحدَه. فالحدُّ محفوظٌ بصلاحيات قاعدة البيانات لا بالاتفاق، **والقراءةُ عبر الحدّ
إسقاطٌ محلي لا انضمامٌ مباشر** — وهو ما يجعل الفصلَ لاحقاً تغييرَ عنوانٍ لا
إعادةَ كتابة.
"""
import os

from django.core.exceptions import ImproperlyConfigured

from _shared.settings_base import base_settings, database_config

globals().update(
    base_settings(
        service="catalog",
        installed_apps=["catalog_listings.api"],
        gis=True,
    )
)

# الاسمُ الذي تُعرَف به الوحدةُ في السجلّ، وهو غيرُ اسم مخططها الأول.
APP_SERVICE_NAME = "catalog_listings"

DATABASES = {
    "default": database_config("catalog", gis=True)["default"],
    "listings": database_config("listings", gis=True)["default"],
}

# أيُّ مخططٍ خلف أيِّ اتصال. تقرؤه الجاهزيةُ في `_shared/health.py`، ويقرؤه
# الموجِّه أدناه.
APP_SCHEMAS = {"default": "catalog", "listings": "listings"}

# **والدوران يجب أن يختلفا.** `database_config` يقرأ `SERVICE_DB_USER` فيغلب به
# اسمَ الدور المشتقّ من الخدمة — وهو تيسيرٌ لخدمةٍ ذاتِ مخططٍ واحد. وهنا يجعل
# الاتصالين دوراً واحداً يرى المخططين، **فينهار الحدُّ كلُّه بمتغيّرِ بيئةٍ واحد
# ولا يفشل شيء**: الاختباراتُ تمرّ، والتطبيقُ يعمل، ولا حدَّ أمان. فيُرفض هنا.
if DATABASES["default"]["USER"] == DATABASES["listings"]["USER"]:
    raise ImproperlyConfigured(
        "دورا catalog و listings واحدٌ ("
        f"{DATABASES['default']['USER']!r}): الحدُّ بينهما بالصلاحيات، "
        "فدورٌ واحدٌ يُلغيه. اضبط CATALOG_DB_USER و LISTINGS_DB_USER بدل "
        "SERVICE_DB_USER، أو اترك الاثنين بلا ضبطٍ ليُشتقّا من اسم المخطط."
    )

DATABASE_ROUTERS = ["catalog_listings.config.routers.SchemaRouter"]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# نصفُ قطر دائرة العرض: قيمةٌ مضبوطة لا ثابتٌ في الكود (MELK-0023). وكان 500
# مكتوباً في أمر الإدخال بينما تقول الهجرةُ إنه «قيمةٌ مضبوطة» — توثيقٌ يُكذّبه
# سطرٌ واحد، وهو أسوأ من لا توثيق.
PROPERTY_APPROX_RADIUS_M = int(os.environ.get("PROPERTY_APPROX_RADIUS_M", "500"))

# حدُّ الصفحة قيمةٌ مضبوطة لا ثابتٌ في الكود (MELK-0023).
LISTING_PAGE_SIZE = int(os.environ.get("LISTING_PAGE_SIZE", "20"))
LISTING_PAGE_SIZE_MAX = int(os.environ.get("LISTING_PAGE_SIZE_MAX", "50"))
