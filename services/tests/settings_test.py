"""إعدادات تشغيل اختبارات الطبقة الوسيطة على القاعدة المحلية."""
import os

SECRET_KEY = "test-only"
DEBUG = True
ALLOWED_HOSTS = ["*"]
USE_TZ = True

# اسم الخدمة يُضبط في app.service، وسياسة phone_challenge تقرأه
APP_SERVICE_NAME = os.environ.get("APP_SERVICE_NAME", "auth")

INSTALLED_APPS = ["django.contrib.contenttypes", "django.contrib.auth"]
MIDDLEWARE = ["_shared.db_identity.DbIdentityMiddleware"]
ROOT_URLCONF = "urls_test"

_NAME = os.environ.get("DB_NAME", "akar")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": _NAME,
        # دور التطبيق، لا المالك: شرط أن يكون RLS نافذاً (ADR-0005 قرار 3)
        "USER": os.environ.get("APP_DB_USER", "akar_app"),
        "PASSWORD": os.environ.get("APP_DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5433"),
        # مطفأ بقصد: الطبقة الوسيطة تملك المعاملة.
        # معاملة Django تلتف حول العرض لا حول الطبقات، فـ SET LOCAL فيها يسقط قبل العرض.
        "ATOMIC_REQUESTS": False,
        "TEST": {"NAME": _NAME},
    }
}
