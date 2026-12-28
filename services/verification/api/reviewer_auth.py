"""مصادقةُ لوحة المراجعة — جلسةٌ قصيرةٌ موقّعة، وعاملان لا واحد.

**والهويةُ هي `identity.app_user.is_reviewer`، لا سجلٌّ هنا.** جدولُ
`verification.reviewer` بياناتُ دخولٍ معلَّقةٌ على تلك الهوية، موسومٌ «بالدوالّ
فقط»: لا صلاحيةَ مباشرةً لدور الخدمة عليه، فالقراءةُ عبر `reviewer_credentials`
وحدَها، وهي تشترط بقاءَ الوسم. وأولُ صياغةٍ جعلت اسمَ الدخول هويةً، فكانت
`app_current_user()` تُضبط على اسمٍ لا `uuid`: `app_is_reviewer()` تُطابق لا
شيء، **فيرجع الطابورُ فارغاً ويُرفض كلُّ قرارٍ بلا خطأٍ ظاهر**.

**ولمَ عاملان إلزاماً.** هذه اللوحة تفتح بطاقاتِ الناس وعقودَ ملكيتهم. وكلمةُ
سرٍّ وحدَها تُسرَّب بتصيُّدٍ واحدٍ أو بإعادة استعمالها في موقعٍ آخر — فيكفي
خطأُ مراجِعٍ واحدٍ لفتح المستندات كلِّها. و MELK-0025 يوجب الثنائيةَ **إلزاماً
لا خياراً**، فلا مسارَ هنا يتخطّاها.

**والجلسةُ في كعكةٍ موقَّعةٍ لا في جدول.** لا جدولَ جلساتٍ يُكتب عليه عند كل
طلب، ولا حالةٌ تُشارَك بين عمليتين. والتوقيعُ يحمل زمنَه، فانتهاؤها يُفحص على
الخادم لا على الجهاز: كعكةٌ منتهيةٌ تُرفض وإن بقيت في المتصفح.

**وطولُها قيمةٌ مضبوطة** (`REVIEW_SESSION_MINUTES`) لا ثابتٌ في الكود
(MELK-0023): شاشةٌ مفتوحةٌ على بطاقاتِ الناس في مكتبٍ فارغ هي الخطرُ الذي يقصده
القرار، فمدّتُها تُعاير بعد أن يُعرف إيقاعُ العمل.

**والهويةُ التي تصل إلى القاعدة تأتي من هنا، لا من ترويسة.** كانت `_actor`
تقرأ `X-App-User` — أي يدّعيها من شاء — وعليها يقوم سجلُّ الوصول إلى المستندات
وسياساتُ RLS. فادّعاؤها كان يُفسد الاثنين بلا خطأٍ ظاهر.
"""
from __future__ import annotations

import os

from django.conf import settings
from django.core import signing
from django.db import connection
from rest_framework.permissions import BasePermission

from .totp import check_password, verify as verify_totp

COOKIE = "melk_review"
_SALT = "melk.review.console"


def _max_age() -> int:
    return int(getattr(settings, "REVIEW_SESSION_MINUTES", 30)) * 60


class ReviewerSession:
    """المراجِعُ كما تحمله الجلسة. `app_user_id` هو ما يُضبط على الاتصال."""

    __slots__ = ("app_user_id", "username")

    def __init__(self, app_user_id, username):
        self.app_user_id = str(app_user_id)
        self.username = username


def _credentials(username: str):
    with connection.cursor() as cur:
        cur.execute(
            "select app_user_id, username, password_hash, totp_secret "
            "from verification.reviewer_credentials(%s)",
            [username],
        )
        return cur.fetchone()


def authenticate(username: str, password: str, code: str) -> ReviewerSession | None:
    """**الفشلُ واحدٌ لا ثلاثة.** لا يُقال أيُّ العوامل سقط: من عرف أن الاسم
    صحيحٌ والكلمةَ خطأ ضيّق البحثَ إلى عاملٍ واحد."""
    row = _credentials((username or "").strip().lower())
    if row is None:
        # نُنفق زمنَ هاشٍ وهمياً: ردٌّ أسرعُ على اسمٍ غير موجود يكشف
        # الأسماءَ الصحيحةَ بالتوقيت وحدَه.
        check_password(password or "", "scrypt$16384$8$1$AAAA$AAAA")
        return None
    app_user_id, uname, password_hash, totp_secret = row
    if not check_password(password or "", password_hash):
        return None
    if not verify_totp(totp_secret, code or ""):
        return None
    return ReviewerSession(app_user_id, uname)


def start(response, reviewer: ReviewerSession) -> None:
    response.set_cookie(
        COOKIE,
        signing.dumps(
            {"uid": str(reviewer.app_user_id), "u": reviewer.username}, salt=_SALT
        ),
        max_age=_max_age(),
        httponly=True,
        samesite="Lax",
        # **آمنةٌ إلا على المضيف المحلي**: اللوحةُ على نطاقٍ مستقلٍّ خلف TLS،
        # وبيئةُ التطوير وحدَها تعمل بلا شهادة.
        secure=not settings.DEBUG,
    )


def end(response) -> None:
    response.delete_cookie(COOKIE, samesite="Lax")


def current(request) -> ReviewerSession | None:
    raw = request.COOKIES.get(COOKIE)
    if not raw:
        return None
    try:
        data = signing.loads(raw, salt=_SALT, max_age=_max_age())
    except signing.BadSignature:
        return None
    # **ويُعاد الفحصُ على القاعدة في كل طلب، لا على الكعكة وحدَها**: نزعُ
    # `is_reviewer` يجب أن يُغلق الجلسةَ القائمة فوراً، لا عند انتهائها.
    row = _credentials(data.get("u") or "")
    if row is None or str(row[0]) != str(data.get("uid")):
        return None
    return ReviewerSession(row[0], row[1])


def touch(reviewer: ReviewerSession) -> None:
    with connection.cursor() as cur:
        cur.execute(
            "select verification.reviewer_touch(%s)", [reviewer.app_user_id]
        )


def internal_token_ok(request) -> bool:
    """منفذُ الخدمات لا البشر: البذرُ وحلقةُ الاستدراك ينادون هذه النقاط.

    **ولا منفذَ بلا سرّ**: إن لم يُضبط المتغيّر لم يُفتح المسارُ أصلاً، فغيابُ
    الإعداد لا يصير باباً مفتوحاً.
    """
    want = os.environ.get("VERIFICATION_INTERNAL_TOKEN", "")
    got = request.headers.get("X-Internal-Token", "")
    if not want or not got:
        return False
    import hmac

    return hmac.compare_digest(want, got)


class IsReviewerOrInternal(BasePermission):
    """جلسةُ لوحةٍ صالحة، أو رمزُ خدمةٍ داخلي. ولا ثالثَ لهما."""

    message = "تحتاج جلسةَ مراجعةٍ صالحة."

    def has_permission(self, request, view):
        reviewer = current(request)
        if reviewer is not None:
            request.reviewer = reviewer
            return True
        return internal_token_ok(request)


class IsInternal(BasePermission):
    """رمزُ الخدمة الداخليِّ وحدَه — **ولا جلسةُ لوحةٍ تُغني عنه**.

    نقطةُ رفعِ المستند تُنادى من البوّابة لا من متصفّحٍ، والبوّابةُ هي التي
    تُصادق المالك. وقبولُ جلسةِ لوحةٍ هنا يجعل المراجِعَ قادراً على رفع مستندٍ
    **باسم مالكٍ آخر** — وهو ما يُفسد الأثرَ الذي وُجدت المراجعةُ لتحميه.
    """

    def has_permission(self, request, view):
        return internal_token_ok(request)
