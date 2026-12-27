"""سطحُ الالتقاط: يكتب الزيارةَ ولا يقرؤها (MELK-0051).

**وهذه ليست صياغةً بل خاصيةُ أمانٍ مقصودة.** سياساتُ `analytics` تعطي `select`
لـ`app_is_admin()` وحدَه (MELK-0025)، فدورُ الخدمة **لا يرى صفاً واحداً مما
كتب**. ولذلك كُتب كلُّ ما هنا بلا قراءةٍ ولا `returning`:

- `insert … on conflict (id) do nothing` — لا `do update`، لأن الثانيةَ تُطبّق
  سياسةَ `select` على الصفِّ المتعارِض فتسقط.
- `update … where id = …` — سياسةُ `for update using (true)` تكفيه بلا سياسةِ
  قراءة.

**فلو انكشفت نقطةُ الالتقاط لم يتسرّب شيء**: من يملكها يكتب ولا يستخرج. وهذا
الذي جعل المعرّفَين يأتيان من العميل بدل أن يُبحَث عنهما هنا — لا تيسيراً.

**ومعرّفُ الزائر والجلسة من كعكةٍ عند العميل**، وعمرُ كعكةِ الجلسة هو
`visit_session_gap_minutes` نفسُه — يُرجَع في كل جواب، فيبقى المصدرُ واحداً:
قيمةٌ في مخطط الخدمة (MELK-0023)، لا رقمٌ مكرَّرٌ في الواجهة ينجرف عنها.
"""
import hashlib
import json
import os
import uuid

from django.core.exceptions import ImproperlyConfigured
from django.db import connection

from _shared.db_identity import db_identity
from _shared.settings_store import SettingMissing, setting

SCHEMA = "analytics"
SESSION_GAP_KEY = "visit_session_gap_minutes"
DEFAULT_SESSION_GAP_MINUTES = 30

KINDS = frozenset({
    "page_view", "search", "listing_view", "save_search",
    "contact_click", "signup", "publish_start",
})
GEO_SOURCES = frozenset({"ip", "granted"})


def _salt() -> bytes:
    """الملحُ شرطٌ لا تحسين.

    **بصمةٌ بلا ملحٍ ليست بصمة**: مدى IPv4 كلُّه أربعةُ مليارات، فجدولُ كلِّ
    التجزئات يُبنى في دقائق على عتادٍ عاديّ — فيُستخرج العنوانُ من «البصمة»
    استخراجاً تامّاً. فالعمودُ حينها عنوانٌ خامٌ باسمٍ آخر، وهو ما يُلغي سببَ
    وجوده أصلاً (MELK-0051 §3).
    """
    raw = os.environ.get("ANALYTICS_IP_SALT", "")
    if len(raw) < 16:
        raise ImproperlyConfigured(
            "ANALYTICS_IP_SALT غيرُ مضبوطٍ أو أقصرُ من ١٦ محرفاً: بصمةُ عنوانٍ "
            "بلا ملحٍ تُعكَس بجدولٍ يُبنى في دقائق، فتصير عنواناً خاماً باسمٍ آخر."
        )
    return raw.encode("utf-8")


def ip_fingerprint(ip: str | None) -> bytes | None:
    """بصمةٌ تُميّز العائدَ ولا تُرجِع العنوان."""
    if not ip:
        return None
    return hashlib.sha256(_salt() + ip.encode("utf-8")).digest()


def session_gap_minutes() -> int:
    """طولُ الجلسة من مخطط الخدمة، وافتراضٌ إن لم تُبذَر بعد."""
    try:
        return int(setting(SCHEMA, SESSION_GAP_KEY))
    except (SettingMissing, ValueError):
        return DEFAULT_SESSION_GAP_MINUTES


def _uuid_or_new(value) -> tuple[str, bool]:
    """معرّفٌ من العميل إن صحّ شكلُه، وإلا معرّفٌ جديد.

    **ولا يُوثَق بشكله فقط لأنه من العميل**: معرّفٌ مشوَّه يسقط على القاعدة،
    وقيمةٌ مُنتحَلةٌ لا تُفيد منتحِلَها شيئاً — لا قراءةَ هنا تُستخرج بها.
    """
    try:
        return str(uuid.UUID(str(value))), False
    except (TypeError, ValueError, AttributeError):
        return str(uuid.uuid4()), True


def record(
    *,
    visitor_id=None,
    visit_id=None,
    kind="page_view",
    entry_path=None,
    referrer_host=None,
    utm_source=None,
    utm_medium=None,
    utm_campaign=None,
    device=None,
    locale=None,
    country=None,
    admin_area_code=None,
    city=None,
    geo_source=None,
    geo_accuracy_m=None,
    ip=None,
    area_id=None,
    purpose=None,
    property_type=None,
    price_min=None,
    price_max=None,
    listing_reference=None,
    detail=None,
) -> dict:
    """يُسجّل حدثاً واحداً، ويُنشئ الزائرَ والجلسةَ إن لم يكونا.

    **ولا يرفض حدثاً لنقصِ جغرافيا**: زيارةٌ بلا موضعٍ خيرٌ من موضعٍ مخترَع
    (`0002_visit.sql`). وما يُرفض هو النوعُ المجهول وحدَه، لأن عموداً من نوعٍ
    مُعدَّدٍ يسقط على القاعدة فيضيع الحدثُ كلُّه بدل أن يُسجَّل منقوصاً.
    """
    if kind not in KINDS:
        raise ValueError(f"نوعُ حدثٍ غيرُ معروف: {kind!r}")
    if geo_source is not None and geo_source not in GEO_SOURCES:
        raise ValueError(f"مصدرُ موضعٍ غيرُ معروف: {geo_source!r}")

    visitor, visitor_is_new = _uuid_or_new(visitor_id)
    visit, visit_is_new = _uuid_or_new(visit_id)
    fingerprint = ip_fingerprint(ip)

    with db_identity(service=SCHEMA):
        with connection.cursor() as cur:
            cur.execute(
                "insert into analytics.visitor (id) values (%s)"
                " on conflict (id) do nothing", [visitor])
            cur.execute(
                "update analytics.visitor set last_seen_at = now() where id = %s",
                [visitor])
            cur.execute(
                "insert into analytics.visit (id, visitor_id, entry_path,"
                " referrer_host, utm_source, utm_medium, utm_campaign, device,"
                " locale, country, admin_area_code, city, geo_source,"
                " geo_accuracy_m, ip_hash)"
                " values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,"
                " %s::analytics.geo_source, %s, %s)"
                " on conflict (id) do nothing",
                [visit, visitor, entry_path, referrer_host, utm_source,
                 utm_medium, utm_campaign, device, locale, country,
                 admin_area_code, city, geo_source, geo_accuracy_m, fingerprint])
            cur.execute(
                "update analytics.visit set last_event_at = now() where id = %s",
                [visit])
            cur.execute(
                "insert into analytics.visit_event (visit_id, kind, area_id,"
                " purpose, property_type, price_min, price_max,"
                " listing_reference, detail)"
                " values (%s, %s::analytics.visit_kind, %s, %s, %s, %s, %s, %s,"
                " %s::jsonb)",
                [visit, kind, area_id, purpose, property_type, price_min,
                 price_max, listing_reference,
                 json.dumps(detail or {}, ensure_ascii=False)])

    return {
        "visitor_id": visitor,
        "visit_id": visit,
        "visitor_is_new": visitor_is_new,
        "visit_is_new": visit_is_new,
        "session_gap_minutes": session_gap_minutes(),
    }


def link_account(*, visitor_id, account_id) -> bool:
    """يَصل تصفُّحَ ما قبل الاشتراك بما بعده — عند تسجيل الدخول.

    **ومرةً واحدةً لا مرّات**: `where account_id is null` يمنع أن يُعاد ربطُ
    زائرٍ بحسابٍ آخر — فجهازٌ يتشاركه اثنان لا يُحوِّل تاريخَ أحدهما إلى الآخر.
    """
    visitor, made_up = _uuid_or_new(visitor_id)
    if made_up:
        return False
    account, bad = _uuid_or_new(account_id)
    if bad:
        raise ValueError("معرّفُ حسابٍ غيرُ صالح")
    with db_identity(service=SCHEMA):
        with connection.cursor() as cur:
            cur.execute(
                "update analytics.visitor set account_id = %s, linked_at = now()"
                " where id = %s and account_id is null", [account, visitor])
            return cur.rowcount == 1
