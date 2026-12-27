"""Settings for the `analytics` service.

وحدةُ نشرٍ قائمةٌ بذاتها (MELK-0014). تملك `visitor` و`visit` و`visit_event`
ولا شيءَ غيرَها، **ولا صلاحيةَ لها على مخططٍ آخر** (MELK-0022) — فربطُ الزائر
بالحساب عمودٌ يُكتب إليها، لا انضمامٌ تقرؤه منها.

ولا هندسةَ هنا: الموضعُ يُحفظ رمزاً إدارياً ومدينةً ونصَّ بلد، لا مضلَّعاً —
**فالتقريرُ التسويقيُّ يُجمَّع بالرمز، والخريطةُ ليست من عمل هذه الوحدة**.
"""
from _shared.settings_base import base_settings

globals().update(
    base_settings(
        service="analytics",
        installed_apps=["analytics.api"],
    )
)

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
