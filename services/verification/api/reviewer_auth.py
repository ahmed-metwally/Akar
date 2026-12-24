"""مصادقةُ لوحة المراجعة — جلسةٌ قصيرةٌ موقّعة، وعاملان لا واحد.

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
from django.utils import timezone
from rest_framework.permissions import BasePermission

from .models import Reviewer
from .totp import check_password, verify as verify_totp

COOKIE = "melk_review"
_SALT = "melk.review.console"


def _max_age() -> int:
    return int(getattr(settings, "REVIEW_SESSION_MINUTES", 30)) * 60


def authenticate(username: str, password: str, code: str) -> Reviewer | None:
    """**الفشلُ واحدٌ لا ثلاثة.** لا يُقال أيُّ العوامل سقط: من عرف أن الاسم
    صحيحٌ والكلمةَ خطأ ضيّق البحثَ إلى عاملٍ واحد."""
    row = Reviewer.objects.filter(
        username=(username or "").strip().lower(), is_active=True
    ).first()
    if row is None:
        # نُنفق زمنَ هاشٍ وهمياً: ردٌّ أسرعُ على اسمٍ غير موجود يكشف
        # الأسماءَ الصحيحةَ بالتوقيت وحدَه.
        check_password(password or "", "scrypt$16384$8$1$AAAA$AAAA")
        return None
    if not check_password(password or "", row.password_hash):
        return None
    if not verify_totp(row.totp_secret, code or ""):
        return None
    return row


def start(response, reviewer: Reviewer) -> None:
    response.set_cookie(
        COOKIE,
        signing.dumps({"id": str(reviewer.id), "u": reviewer.username}, salt=_SALT),
        max_age=_max_age(),
        httponly=True,
        samesite="Lax",
        # **آمنةٌ إلا على المضيف المحلي**: اللوحةُ على نطاقٍ مستقلٍّ خلف TLS،
        # وبيئةُ التطوير وحدَها تعمل بلا شهادة.
        secure=not settings.DEBUG,
    )


def end(response) -> None:
    response.delete_cookie(COOKIE, samesite="Lax")


def current(request) -> Reviewer | None:
    raw = request.COOKIES.get(COOKIE)
    if not raw:
        return None
    try:
        data = signing.loads(raw, salt=_SALT, max_age=_max_age())
    except signing.BadSignature:
        return None
    return Reviewer.objects.filter(id=data.get("id"), is_active=True).first()


def touch(reviewer: Reviewer) -> None:
    Reviewer.objects.filter(id=reviewer.id).update(last_login_at=timezone.now())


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
