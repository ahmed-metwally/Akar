"""لوحةُ المراجعة: المصادقةُ الثنائية، وحدُّ النطاق.

**وما يُفحص هنا وعدٌ لا تنسيق.** هذه اللوحة تفتح بطاقاتِ الناس وعقودَ ملكيتهم،
وMELK-0025 يوجب لها نطاقاً مستقلاً ومصادقةً ثنائيةً إلزامية. فكلُّ فحصٍ أدناه
يحرس بنداً من ذلك القرار، ويمنع عودةَ ثغرةٍ أُغلقت.

وفحوصُ الرمز الزمنيِّ تقع على متّجهات RFC 4226 المرجعية لا على نتيجةِ تنفيذنا
نفسِه: تطبيقٌ خاطئٌ يوافق نفسَه دائماً.
"""
import base64
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "services" / "verification"))

from api import totp  # noqa: E402

VIEWS = (ROOT / "services/verification/api/views.py").read_text(encoding="utf-8")
URLS = (ROOT / "services/verification/api/urls.py").read_text(encoding="utf-8")
AUTH = (ROOT / "services/verification/api/reviewer_auth.py").read_text(encoding="utf-8")
MIGRATION = (
    ROOT / "db/verification/migrations/0004_reviewer.sql"
).read_text(encoding="utf-8")
CONSOLE = (
    ROOT / "services/verification/api/console_views.py"
).read_text(encoding="utf-8")
GATEWAY = (ROOT / "services/gateway/api/urls.py").read_text(encoding="utf-8")
BASE_TPL = (
    ROOT / "services/verification/api/templates/console/base.html"
).read_text(encoding="utf-8")


# ═══════════ ١ · الرمزُ الزمني ═══════════

RFC_SECRET = base64.b32encode(b"12345678901234567890").decode().rstrip("=")
RFC_CODES = [
    "755224", "287082", "359152", "969429", "338314",
    "254676", "287922", "162583", "399871", "520489",
]


@pytest.mark.parametrize("counter,expected", list(enumerate(RFC_CODES)))
def test_totp_matches_rfc4226_vectors(counter, expected):
    assert totp._code(RFC_SECRET, counter) == expected


def test_totp_accepts_one_window_of_drift_and_no_more():
    """نافذةٌ قبل وبعد لفرق ساعة الجهاز — **ولا أوسع**: كلُّ نافذةٍ زائدةٍ
    تمديدٌ لعمر رمزٍ مسروق."""
    now = 1_700_000_000
    step = totp.STEP
    assert totp.verify(RFC_SECRET, totp._code(RFC_SECRET, now // step), now=now)
    assert totp.verify(RFC_SECRET, totp._code(RFC_SECRET, now // step - 1), now=now)
    assert totp.verify(RFC_SECRET, totp._code(RFC_SECRET, now // step + 1), now=now)
    assert not totp.verify(RFC_SECRET, totp._code(RFC_SECRET, now // step - 2), now=now)
    assert not totp.verify(RFC_SECRET, totp._code(RFC_SECRET, now // step + 2), now=now)


@pytest.mark.parametrize("bad", ["", "   ", "12345", "1234567", "abcdef", None])
def test_totp_rejects_malformed_codes(bad):
    assert not totp.verify(RFC_SECRET, bad)


# ═══════════ ٢ · كلمةُ السرّ ═══════════

def test_password_round_trip_and_rejection():
    h = totp.hash_password("كلمةٌ طويلةٌ بما يكفي")
    assert h.startswith("scrypt$")
    assert totp.check_password("كلمةٌ طويلةٌ بما يكفي", h)
    assert not totp.check_password("كلمةٌ أخرى", h)


def test_password_salt_is_per_hash():
    """هاشان لنفس الكلمة لا يتطابقان: ملحٌ ثابتٌ يجعل جدولَ أقواسِ قزحٍ
    واحداً يكسر كلَّ الحسابات."""
    a = totp.hash_password("نفسُ الكلمة")
    b = totp.hash_password("نفسُ الكلمة")
    assert a != b


def test_corrupt_hash_is_a_mismatch_not_a_crash():
    for junk in ["", "scrypt$", "md5$x$y", "scrypt$a$b$c$d$e"]:
        assert not totp.check_password("x", junk)


# ═══════════ ٣ · حدُّ النطاق ═══════════

def test_gateway_exposes_no_console_or_review_path():
    """**لا مسارَ للوحة على البوّابة العامة** (MELK-0025). ثغرةٌ في واجهةٍ
    عامةٍ لا تصل إلى مستندات آلاف المصريين."""
    assert "console" not in GATEWAY
    assert "review" not in GATEWAY


def test_no_review_endpoint_is_open():
    """كانت الخمسُ `AllowAny`، والهويةُ تُقرأ من ترويسةٍ يدّعيها من شاء."""
    assert "AllowAny" not in VIEWS
    assert VIEWS.count("IsReviewerOrInternal") >= 5


def test_actor_prefers_the_authenticated_reviewer_over_the_header():
    """سجلُّ الوصول إلى المستندات وسياساتُ RLS يقومان على هذه الهوية."""
    body = VIEWS.split("def _actor(")[1].split("\nclass ")[0]
    i_session = body.index('getattr(request, "reviewer"')
    i_header = body.index('request.headers.get("X-App-User")')
    assert i_session < i_header, "الترويسةُ تُقرأ قبل الجلسة"


# ═══════════ ٣ · الهوية ═══════════
#
# **هذا ما لم يرصده فحصٌ، فوقع.** أولُ صياغةٍ جعلت اسمَ الدخول هويةً مستقلة،
# فكانت `app_current_user()` تُضبط على اسمٍ لا `uuid`: `app_is_reviewer()`
# تُطابق لا شيء، فيرجع الطابورُ فارغاً ويُرفض كلُّ قرار — بلا خطأٍ ظاهر.


def test_reviewer_row_is_keyed_to_the_platform_identity():
    """الهويةُ `identity.app_user.is_reviewer` (هجرةُ المنصة 0009)، وعليها تقوم
    سياساتُ RLS كلُّها هنا. فجدولُ الدخول يُعلَّق عليها، ولا يكون هويةً ثانية."""
    assert "app_user_id    uuid        primary key references identity.app_user(id)" in MIGRATION
    assert "username       text" in MIGRATION
    # لا مفتاحَ خاصٌّ بهذا الجدول يُنافس الهوية
    assert "id             uuid primary key default gen_random_uuid()" not in MIGRATION


def test_the_connection_identity_is_the_uuid_not_the_login_name():
    """ضبطُ اسمٍ مكان `uuid` يجعل الطابورَ يرجع فارغاً بلا خطأ."""
    assert 'db_identity(reviewer.username' not in CONSOLE
    assert CONSOLE.count('db_identity(reviewer.app_user_id, "verification")') >= 2
    assert "return reviewer.app_user_id" in VIEWS


def test_credentials_table_is_functions_only_with_rls():
    """فاحصُ الحدود (`0006` بند ج) يُسقط أيَّ جدولٍ بلا RLS مُفعَّل — وهجرةٌ
    بلا هذا السطر تُفشل `db/apply.sh` كلَّه. وفيه هاشُ كلمةِ السرِّ وسرُّ
    التطبيق، فلا صلاحيةَ مباشرةً عليه لأحد."""
    assert "alter table verification.reviewer enable row level security;" in MIGRATION
    assert "ACCESS: functions only" in MIGRATION
    assert "revoke all on verification.reviewer from" in MIGRATION
    assert "grant select, insert, update on verification.reviewer" not in MIGRATION
    # والوصولُ عبر الدوالّ وحدَها
    assert "security definer" in MIGRATION
    assert "reviewer_credentials" in AUTH
    assert "Reviewer.objects" not in AUTH


def test_losing_the_reviewer_flag_closes_an_open_session():
    """نزعُ الوسم يجب أن يُغلق الجلسةَ القائمة فوراً، لا عند انتهائها."""
    body = AUTH.split("def current(")[1].split("\ndef ")[0]
    assert "_credentials(" in body, "الجلسةُ تُصدَّق على الكعكة وحدَها"
    # والدالّةُ نفسُها تشترط الوسم
    assert "u.is_reviewer" in MIGRATION


def test_credentials_are_never_attached_to_a_non_reviewer():
    """والاشتراطُ في القاعدة لا في الطبقة الوسطى: تمريرُ مُعرِّفٍ صراحةً
    لا يتخطّاه."""
    cmd = (
        ROOT
        / "services/verification/api/management/commands/create_reviewer.py"
    ).read_text(encoding="utf-8")
    assert "reviewer_upsert" in cmd
    assert "is_reviewer" in cmd
    upsert = MIGRATION.split("function verification.reviewer_upsert")[1]
    assert "raise exception" in upsert


def test_console_requires_both_factors():
    """لا مسارَ يتخطّى الثنائية: الكلمةُ والرمزُ كلاهما يُفحص في `authenticate`."""
    body = AUTH.split("def authenticate(")[1].split("\ndef ")[0]
    assert "check_password" in body and "verify_totp" in body
    assert body.count("return None") >= 3


def test_internal_token_is_closed_when_unset():
    """غيابُ الإعداد لا يصير باباً مفتوحاً."""
    body = AUTH.split("def internal_token_ok(")[1].split("\nclass ")[0]
    assert "if not want or not got:" in body
    assert "compare_digest" in body


def test_session_expiry_is_checked_on_the_server():
    """كعكةٌ منتهيةٌ تُرفض وإن بقيت في المتصفح."""
    body = AUTH.split("def current(")[1].split("\ndef ")[0]
    assert "max_age=_max_age()" in body


def test_session_length_is_a_tunable_not_a_constant():
    """MELK-0023: القيمةُ تُعاير بعد أن يُعرف إيقاعُ العمل."""
    settings = (ROOT / "services/verification/config/settings.py").read_text(
        encoding="utf-8"
    )
    assert "REVIEW_SESSION_MINUTES" in settings
    assert 'os.environ.get("REVIEW_SESSION_MINUTES"' in settings


def test_console_is_not_indexable_and_loads_nothing_remote():
    """شاشةٌ تفتح مستنداتِ الناس لا تُحمِّل من نطاقٍ ثالثٍ شيئاً، ولا تُسرّب
    إليه مُحيلاً يكشف أنها فُتحت."""
    assert "noindex" in BASE_TPL
    assert 'name="referrer" content="no-referrer"' in BASE_TPL
    assert not re.search(r'(src|href)=["\']https?://', BASE_TPL)


def test_console_forms_carry_csrf():
    for name in ("login.html", "evidence.html", "base.html"):
        tpl = (
            ROOT / "services/verification/api/templates/console" / name
        ).read_text(encoding="utf-8")
        if "<form" in tpl:
            assert "{% csrf_token %}" in tpl, name


def test_decision_and_projection_live_in_one_place():
    """**نسختان من هذا الترتيب تنحرفان.** واللوحةُ كانت نسخةً ثانيةً تَختم
    `mark_projected` بلا نداءٍ على `listings` أصلاً: قبولٌ لا يُنشر إعلاناً،
    وختمٌ يقول إنه نُشر. فلا يبقى للنقل إلا نداءٌ واحدٌ في الخدمة كلِّها."""
    api = ROOT / "services/verification/api"
    callers = sorted(
        f.name
        for f in api.glob("*.py")
        if "record_ownership_proof(" in f.read_text(encoding="utf-8")
        and "def record_ownership_proof(" not in f.read_text(encoding="utf-8")
    )
    assert callers == ["decisions.py"], callers
    console = (api / "console_views.py").read_text(encoding="utf-8")
    assert "decisions.apply(" in console
    assert "mark_projected" not in console


def test_console_reports_a_failed_projection():
    """ابتلاعُه صمتاً يجعل المراجِعَ يظنّ أن إعلاناً نُشر ولم يُنشر."""
    tpl = (
        ROOT / "services/verification/api/templates/console/evidence.html"
    ).read_text(encoding="utf-8")
    assert "projected is False" in tpl
    assert "projected_detail" in tpl


def test_no_multiline_hash_comments_in_templates():
    """**جانغو لا يدعم `{# #}` على أكثر من سطر**: يُطبع النصُّ كما هو في
    الصفحة. وقع هذا في ثلاثة قوالبٍ هنا، فظهرت تعليقاتُ الكود للمراجِع. ما
    تجاوز سطراً يُكتب `{% comment %}`."""
    import re as _re

    for f in (ROOT / "services/verification/api/templates/console").glob("*.html"):
        for m in _re.finditer(r"\{#(.*?)#\}", f.read_text(encoding="utf-8"), _re.S):
            assert "\n" not in m.group(1), f"{f.name}: {m.group(1)[:50]}"


def test_no_meter_data_reaches_the_reviewer():
    """العدّادُ أُزيل بالكامل (`0006`)، **فلا يُعرض منه شيءٌ على اللوحة**.

    ولا يكفي حذفُ الأعمدة: حقلٌ باقٍ في قالبٍ يُقرأ «—» إلى الأبد، **ويُفهَم
    نقصَ بياناتٍ لا قراراً بإزالتها**.
    """
    review_py = (ROOT / "services/verification/api/review.py").read_text(
        encoding="utf-8"
    )
    for token in ("METER_LABEL", "RELATION_LABEL", "NAME_MATCH_LABEL",
                  "meter_relation", "name_match_result"):
        assert token not in review_py, token
    for name in ("queue.html", "evidence.html"):
        tpl = (
            ROOT / "services/verification/api/templates/console" / name
        ).read_text(encoding="utf-8")
        for token in ("meter", "name_match"):
            assert token not in tpl, f"{name}: {token}"


def test_no_django_admin_anywhere_in_verification():
    """MELK-0025: ولا أيُّ مسارٍ يتجاوز الطبقة الوسطى."""
    settings = (ROOT / "services/verification/config/settings.py").read_text(
        encoding="utf-8"
    )
    assert "django.contrib.admin" not in settings
    assert "admin" not in URLS
