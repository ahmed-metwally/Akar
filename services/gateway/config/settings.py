"""Settings for the Gateway.

Not a boundary of its own in the nine: the Gateway owns no schema, no tables
and no connection role. MELK-0014 moved the security boundary between services
out of the database and onto this surface, so what it owns is the contract and
the request-level decision about who the caller is and what they may ask for.
"""
import os

from django.core.exceptions import ImproperlyConfigured

from _shared.settings_base import base_settings

globals().update(
    base_settings(
        service="gateway",
        installed_apps=["api"],
        stateless=True,
    )
)

# ── من يُصدر رمزَ الوصول: Keycloak (MELK-0042) ──
#
# **البوّابةُ تتحقّق بمفتاحٍ عامٍّ من JWKS، لا بسرٍّ مشترك** (تذكرة 01). فلا سرَّ
# توقيعٍ هنا أصلاً: المفتاحُ الخاصُّ في Keycloak وحدَه، ومن يقرأ بيئةَ البوّابة لا
# يستطيع صكَّ رمزٍ تقبله.
#
# **وجهةُ الإصدار والجمهورُ يُفحصان كلاهما** — ولم يكونا يُفحصان قبلُ أصلاً: المفتاحُ
# المشترك لا يحمل جهةً ولا جمهوراً. وبغير الجمهور يُقبل هنا رمزٌ صدر لعميلٍ آخر في
# نفس النطاق؛ وبغير الجهة يُقبل رمزُ نطاقٍ آخر على نفس الخادم.
KEYCLOAK_ISSUER = os.environ.get("KEYCLOAK_ISSUER", "").rstrip("/")
KEYCLOAK_AUDIENCE = os.environ.get("KEYCLOAK_AUDIENCE", "")
KEYCLOAK_CLIENT_ID = os.environ.get("KEYCLOAK_CLIENT_ID", "")
# **سرُّ العميل هنا لا في الويب**: البوّابةُ تُبادل رمزَ التفويض (`POST /session`)،
# فالويب لا يحمل سراً ولا يكلّم غيرَ البوّابة (`web/AGENTS.md`).
KEYCLOAK_CLIENT_SECRET = os.environ.get("KEYCLOAK_CLIENT_SECRET", "")
KEYCLOAK_TIMEOUT_SECONDS = float(os.environ.get("KEYCLOAK_TIMEOUT_SECONDS", "3.0"))
# **والعنوانُ الداخليُّ قد يختلف عن جهة الإصدار**: في نشرةٍ يصل فيها المتصفحُ إلى
# Keycloak باسمٍ والبوّابةُ باسمٍ آخر، تبقى `iss` كما يراها المتصفح وتُجلَب المفاتيحُ
# من هنا. وبغير ضبطٍ: من جهة الإصدار نفسها.
KEYCLOAK_INTERNAL_URL = os.environ.get("KEYCLOAK_INTERNAL_URL", KEYCLOAK_ISSUER).rstrip("/")

# **ولا إقلاعَ بلا جهةٍ ولا جمهور**: الفراغُ يعني إما رفضَ كلِّ طلبٍ مُصادَقٍ بخطأٍ
# غيرِ مُعالَج، أو — أسوأ — قبولَ رمزٍ لا يُفحص منه ما يجب. والخللُ يُرى وقتَ النشر.
for _name in ("KEYCLOAK_ISSUER", "KEYCLOAK_AUDIENCE", "KEYCLOAK_CLIENT_ID"):
    if not globals()[_name]:
        raise ImproperlyConfigured(
            f"{_name} must be set: the Gateway verifies Keycloak access tokens with it"
        )
for _name in ("KEYCLOAK_ISSUER", "KEYCLOAK_INTERNAL_URL"):
    if not globals()[_name].startswith(("http://", "https://")):
        raise ImproperlyConfigured(
            f"{_name} must start with http:// or https://, got {globals()[_name]!r}"
        )

# The one dependency this surface has so far, and how long it may wait for it.
# A short timeout on purpose: every authenticated request pays it, and a slow
# neighbour must become a 503 quickly rather than holding a worker open.
IDENTITY_BASE_URL = os.environ.get("IDENTITY_BASE_URL", "http://identity:8000")
IDENTITY_TIMEOUT_SECONDS = float(os.environ.get("IDENTITY_TIMEOUT_SECONDS", "2.0"))

# A base URL with no scheme (identity.svc for http://identity.svc) otherwise
# passes start-up, answers /readyz with 200, and turns every authenticated
# request into a 500 the contract never declares — because urllib raises
# ValueError inside Request(), before any transport exists. One typo in one
# environment variable, invisible until the first signed-in user. Caught here.
if not IDENTITY_BASE_URL.startswith(("http://", "https://")):
    raise ImproperlyConfigured(
        "IDENTITY_BASE_URL must start with http:// or https://, "
        f"got {IDENTITY_BASE_URL!r}"
    )

# وحدةُ `catalog` + `listings`: مصدرُ مسار القراءة كلِّه. ومهلتُها أطولُ من
# مهلة `identity` قليلاً: تلك تُدفع على كل طلبٍ مُصادَق، وهذه على طلبِ قراءةٍ
# يحتمل انتظاراً أطول قبل أن يصير 503.
CATALOG_LISTINGS_BASE_URL = os.environ.get(
    "CATALOG_LISTINGS_BASE_URL", "http://catalog-listings:8000"
)
CATALOG_LISTINGS_TIMEOUT_SECONDS = float(
    os.environ.get("CATALOG_LISTINGS_TIMEOUT_SECONDS", "3.0")
)

# نفسُ علّة `IDENTITY_BASE_URL`: عنوانٌ بلا مخطَّطٍ يمرّ البدءَ ويُجيب `/readyz`
# بـ200، ثم يصير كلُّ طلبِ قراءةٍ خطأَ 500 لا يعلنه العقد.
if not CATALOG_LISTINGS_BASE_URL.startswith(("http://", "https://")):
    raise ImproperlyConfigured(
        "CATALOG_LISTINGS_BASE_URL must start with http:// or https://, "
        f"got {CATALOG_LISTINGS_BASE_URL!r}"
    )

# خدمةُ القياس (MELK-0051). **ومهلتُها الأقصر**: حدثُ تصفُّحٍ لا يَبني صفحةً
# ولا يَحجز شيئاً، فجارٌ بطيءٌ هنا يجب أن يصير فشلاً سريعاً لا انتظاراً يدفعه
# الزائر. والفشلُ نفسُه لا يُعرَض له: القياسُ يسقط ولا تسقط الصفحة.
ANALYTICS_BASE_URL = os.environ.get("ANALYTICS_BASE_URL", "http://analytics:8000")
ANALYTICS_TIMEOUT_SECONDS = float(os.environ.get("ANALYTICS_TIMEOUT_SECONDS", "1.0"))

# نفسُ علّة `IDENTITY_BASE_URL`: عنوانٌ بلا مخطَّطٍ يمرّ البدءَ ويُجيب `/readyz`
# بـ200، ثم يسقط داخل `Request()` قبل وجود أيِّ نقل.
if not ANALYTICS_BASE_URL.startswith(("http://", "https://")):
    raise ImproperlyConfigured(
        "ANALYTICS_BASE_URL must start with http:// or https://, "
        f"got {ANALYTICS_BASE_URL!r}"
    )

# **ترويسةُ عنوانِ الزائر لا تُفترض.** خلف وكيلٍ عكسيٍّ يكون `REMOTE_ADDR` عنوانَ
# الوكيل، فيُقرأ العنوانُ من ترويسة. **لكنّ ترويسةً يُوثَق بها بلا شرطٍ هي ترويسةٌ
# يكتبها الزائرُ بنفسه** — فيزوّر جغرافيته بسطرٍ واحد في `curl`، ويُبنى تقريرُ
# الحملة على ما لفّقه. فلا تُقرأ ترويسةٌ إلا إن سُمّيت هنا صراحةً في النشرة التي
# يُعرف فيها أن الوكيل يكتبها ويَمسح ما جاء من الخارج. وبغير ضبطٍ: `REMOTE_ADDR`
# وحدَه — وهو خطأٌ آمنٌ لأنه يُفقد دقةً ولا يَقبل تزويراً.
TRUSTED_CLIENT_IP_HEADER = os.environ.get("TRUSTED_CLIENT_IP_HEADER", "")

# The contract generator. Only this surface generates one: with MELK-0014 the
# contract is the Gateway's, not any single service's (§ت-6).
INSTALLED_APPS = [*INSTALLED_APPS, "drf_spectacular"]
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Akar API",
    "DESCRIPTION": (
        "The one surface the client talks to. The number of services behind "
        "it, and where their boundaries fall, is not part of this contract: "
        "splitting one later must not reach the app."
    ),
    "VERSION": "0.1.0",
    # The schema is a file in the repository, not an endpoint: it is generated,
    # reviewed and deposited, and serving it live would invite a client to
    # build against an unreviewed one.
    "SERVE_INCLUDE_SCHEMA": False,
    "SORT_OPERATIONS": True,
    "COMPONENT_SPLIT_REQUEST": True,
    # **تثبيتُ أسماء الأنواع المُعدَّدة.** المولّدُ يسمّيها باسم الحقل، فحقلُ
    # `kind` في سطحين يجعله يُعيد تسميةَ القديم (`KindEnum` ← `VisitEventRequestKindEnum`)
    # — **فرقٌ في العقد يمسّ نقطةً لم تتغيّر**، ويكسر عميلاً مولّداً بلا سببٍ في
    # سلوكها. فيُثبَّت لكلٍّ اسمُه هنا.
    "ENUM_NAME_OVERRIDES": {
        "KindEnum": "api.serializers.VISIT_EVENT_KINDS",
        "DocumentKindEnum": "api.serializers.DOCUMENT_KINDS",
    },
}

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

# خدمةُ التحقق: نقاطُها **داخليةٌ** لا تمرّ بها قراءةٌ عامة (MELK-0014 · MELK-0025).
# **ومهلتُها الأطول**: رفعُ مستندٍ يحمل بايتاتٍ ويكتب في القاعدة ثلاثَ مرات
# (موافقة · سجلُّ تحقّق · قيدُ المستند)، فمهلةُ قراءةٍ تجعل رفعاً ناجحاً يبدو
# ساقطاً — والمالكُ يُعيد الرفع فيُخلِّف ملفاً يتيماً في كل مرة.
VERIFICATION_BASE_URL = os.environ.get(
    "VERIFICATION_BASE_URL", "http://verification:8000"
)
VERIFICATION_TIMEOUT_SECONDS = float(
    os.environ.get("VERIFICATION_TIMEOUT_SECONDS", "10.0")
)

# نفسُ علّة `IDENTITY_BASE_URL`: عنوانٌ بلا مخطَّطٍ يمرّ البدءَ ويسقط وقتَ النداء.
if not VERIFICATION_BASE_URL.startswith(("http://", "https://")):
    raise ImproperlyConfigured(
        "VERIFICATION_BASE_URL must start with http:// or https://, "
        f"got {VERIFICATION_BASE_URL!r}"
    )

# **والرمزُ لا قيمةَ افتراضيةَ له.** قيمةٌ افتراضيةٌ في الكود تصير سرَّ الإنتاج
# في أولِ نشرٍ ينسى ضبطَها — ويُقبل بها كلُّ نداءٍ من الشبكة. وغيابُه يجعل
# البوّابةَ تنادي بلا ترويسة، فتردّ الخدمةُ 403: عطبٌ ظاهرٌ لا صامت.
VERIFICATION_INTERNAL_TOKEN = os.environ.get("VERIFICATION_INTERNAL_TOKEN", "")

# سقفُ ما تقبله البوّابةُ من المتصفح، **ويُفحص قبل القراءة لا بعدها**: قراءةُ
# ملفٍّ لتقيسه هي بعينها ما يُغرق الذاكرة. والسقفُ هنا والسقفُ في `verification`
# قيمتان مستقلّتان بقصد (MELK-0023)، والأضيقُ يحكم.
GATEWAY_DOCUMENT_MAX_BYTES = int(
    os.environ.get("GATEWAY_DOCUMENT_MAX_BYTES", 8 * 1024 * 1024)
)
