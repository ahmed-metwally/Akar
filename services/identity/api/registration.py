"""مسارُ التسجيل: رقمٌ ← رمزٌ لمرة واحدة ← حساب — #65.

**ويفكّ حجزاً عن الواجهة**: `.scratch/FRONTEND.md` §٢ يقول إن شاشات `10/01`
تنتظر هذا، لأن «الجداولَ وحدَها لا تُسجِّل أحداً».

═══ وما يُختبر هنا هو الصمتُ لا النجاح ═══

**مزوّدُ OTP إن تعطّل: لا تسجيلَ جديدٍ إطلاقاً** (`ARCHITECTURE` §8). والخطأُ
الذي يسهل الوقوعُ فيه أن يُنشأ التحدّي ثم يُرسَل الرمز: فإن فشل الإرسالُ بقي
تحدٍّ حيٌّ بلا رسالةٍ تصل، **واستُهلك حدُّ معدّل المستخدم على رسالةٍ لم تُرسَل**.
فالترتيبُ هنا: **يُرسَل أولاً، ويُكتب التحدي بعد نجاح الإرسال**.

**والرمزُ لا يُقبل مرتين**: `update … where consumed_at is null` ويُقرأ
`rowcount` — لا `select` ثم `update`، فمساران متزامنان يقرآن `null` فيقبلان
نفسَ الرمز.

**ولا يُخزَّن الرمزُ نصّاً**: `code_hash` فقط. وقاعدةٌ مسروقةٌ لا تُعطي سارقَها
رموزاً حيّة.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets

from django.conf import settings
from django.db import connections, transaction
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from _shared.db_identity import db_identity
from _shared.otp_provider import OtpProvider, OtpUnavailable, Sent
from _shared.session_token import issue_access_token
from _shared.settings_store import setting
from identity.api.models import AccountType

PHONE_MIN, PHONE_MAX = 10, 20


def _hash(value: str) -> str:
    """بصمةٌ ثابتةٌ للرمز. والملحُ من البيئة، فبصمةُ رمزٍ لا تُقارَن عبر نشرين."""
    salt = os.environ.get("DJANGO_SECRET_KEY", "")
    return hmac.new(salt.encode(), value.encode(), hashlib.sha256).hexdigest()


def _limit(key: str) -> int:
    return int(setting("identity", key))


class RateLimited(Exception):
    def __init__(self, scope: str, limit: int):
        self.scope, self.limit = scope, limit
        super().__init__(scope)


def _check_rate(cur, phone: str, device_hash: str) -> None:
    """**لكلِّ رقمٍ ولكلِّ جهاز، لا أحدِهما.**

    حدٌّ على الرقم وحدَه يُلتفُّ عليه بأرقامٍ كثيرةٍ من جهازٍ واحد — وهي الصورةُ
    التي تُنفق الرصيد. وحدٌّ على الجهاز وحدَه يمنع بيتاً فيه هاتفٌ واحدٌ يسجّل
    منه اثنان.
    """
    cur.execute(
        "select count(*) from identity.phone_challenge"
        " where phone = %s and created_at > now() - interval '1 hour'",
        [phone],
    )
    per_phone = _limit("otp_sends_per_phone_per_hour")
    if cur.fetchone()[0] >= per_phone:
        raise RateLimited("phone", per_phone)

    cur.execute(
        "select count(*) from identity.phone_challenge"
        " where device_hash = %s and created_at > now() - interval '1 hour'",
        [device_hash],
    )
    per_device = _limit("otp_sends_per_device_per_hour")
    if cur.fetchone()[0] >= per_device:
        raise RateLimited("device", per_device)


class _NotConfigured:
    """لا مزوّدَ مضبوطاً. **فهو تعطُّلُ مزوّدٍ لا عطبُ خادم** (§8): 503 بسببٍ
    مسمّى، لا 500 من `None.send`."""

    def send(self, phone: str, code: str) -> Sent:
        raise OtpUnavailable("not_configured", "OTP_BASE_URL و OTP_API_KEY غيرُ مضبوطين")


class _DevConsoleProvider:
    """**للتطوير المحليّ وحدَه**: الرمزُ في سجلّ الخدمة بدل رسالة.

    ولا يعمل إلا بشرطين معاً: `OTP_DEV_CONSOLE=1` و`DEBUG` — فمتغيّرٌ نُسي في
    بيئة إنتاجٍ لا يكتب رموزَ الناس في سجلّ.
    """

    def send(self, phone: str, code: str) -> Sent:
        print(f"[OTP تطوير] {phone}: {code}", flush=True)
        return Sent(provider_ref="dev-console")


def _configured_provider():
    base_url = os.environ.get("OTP_BASE_URL", "")
    api_key = os.environ.get("OTP_API_KEY", "")
    if base_url and api_key:
        return OtpProvider(base_url, api_key)
    if os.environ.get("OTP_DEV_CONSOLE") == "1" and settings.DEBUG:
        return _DevConsoleProvider()
    return _NotConfigured()


class RegistrationStartView(APIView):
    """`POST /internal/registration/start` — رقمٌ ← تحدٍّ مُرسَل."""

    permission_classes = [AllowAny]
    provider = None  # يُحقَن في الاختبار؛ السيمُ واحدٌ (ADR-0005 قرار 7).

    def post(self, request):
        phone = str(request.data.get("phone") or "").strip()
        device_hash = str(request.data.get("device_hash") or "").strip()

        if not (PHONE_MIN <= len(phone) <= PHONE_MAX) or not phone.lstrip("+").isdigit():
            return Response({"detail": "رقمُ الموبايل غيرُ صالح"}, status=400)
        if not device_hash:
            return Response({"detail": "بصمةُ الجهاز مطلوبة"}, status=400)

        code = f"{secrets.randbelow(10**6):06d}"

        # **الطلبُ هنا مجهولٌ بحقّ**، فتُضبط الهويةُ إلى فراغٍ صريح: اتصالٌ بلا
        # ضبطٍ يحمل هويةَ الطلب السابق على نفس الاتصال (MELK-0025).
        with db_identity(user_id=None, service="auth"):
            with connections["default"].cursor() as cur:
                try:
                    _check_rate(cur, phone, device_hash)
                except RateLimited as e:
                    return Response(
                        {"detail": f"تجاوزتَ الحدَّ المسموح ({e.limit} في الساعة). "
                                   "جرّب بعد قليل.", "scope": e.scope},
                        status=429,
                    )

            # **يُرسَل أولاً، ويُكتب التحدي بعد نجاح الإرسال.** فإن فشل المزوّدُ
            # لم يبقَ تحدٍّ حيٌّ بلا رسالة، ولم يُستهلك حدُّ معدّلٍ على رسالةٍ
            # لم تُرسَل.
            try:
                (self.provider or _configured_provider()).send(phone, code)
            except OtpUnavailable as e:
                # **رسالةٌ واضحةٌ لا خطأٌ عامّ** (§8): المستخدمُ يعرف أن العطبَ
                # ليس عنده، فلا يُعيد المحاولةَ عشراً.
                return Response(
                    {"detail": "تعذّر إرسالُ رمز التحقق الآن. لا يمكن إنشاءُ "
                               "حسابٍ جديدٍ حتى يعود مزوّدُ الرسائل.",
                     "reason": e.reason},
                    status=503,
                )

            ttl = _limit("otp_ttl_seconds")
            with connections["default"].cursor() as cur:
                # **والسابقُ يُبطَل قبل كتابةِ الجديد.** `phone_challenge_open_idx`
                # يفرض تحدّياً مفتوحاً واحداً للرقم (`0003_schema_gaps`)، فإعادةُ
                # الإرسال بغير إبطالٍ تسقط على قيد التفرُّد بخمسِ مئةٍ — والمستخدمُ
                # الذي لم تصله الرسالةُ يطلبها ثانيةً، وهذا هو الطريقُ لا الشاذّ.
                #
                # **ولا يُفلت من حدِّ المعدّل**: الحدُّ يَعُدّ بـ`created_at`، فالصفُّ
                # المُبطَلُ محسوبٌ كما كُتب. والإبطالُ يُضيّق لا يُوسّع: الرمزُ
                # الأولُ يموت لحظةَ إرسال الثاني، فلا رمزان حيّان لرقمٍ واحد.
                cur.execute(
                    "update identity.phone_challenge set consumed_at = now()"
                    " where phone = %s and consumed_at is null",
                    [phone],
                )
                cur.execute(
                    "insert into identity.phone_challenge"
                    " (phone, code_hash, device_hash, expires_at)"
                    " values (%s, %s, %s, now() + make_interval(secs => %s))"
                    " returning id",
                    [phone, _hash(code), device_hash, ttl],
                )
                challenge_id = cur.fetchone()[0]

        return Response({"challenge_id": str(challenge_id), "expires_in": ttl}, status=201)


class RegistrationVerifyView(APIView):
    """`POST /internal/registration/verify` — رمزٌ وأجزاءُ اسمٍ ← حساب."""

    permission_classes = [AllowAny]

    def post(self, request):
        d = request.data
        challenge_id = str(d.get("challenge_id") or "").strip()
        code = str(d.get("code") or "").strip()
        parts = [str(d.get(k) or "").strip() for k in
                 ("given_name", "father_name", "grandfather_name", "family_name")]
        account_type = str(d.get("account_type") or "").strip()

        if not challenge_id or not code:
            return Response({"detail": "التحدّي والرمزُ مطلوبان"}, status=400)

        # **الحسابُ لا يُنشأ بغير الأجزاء الأربعة ونوع الحساب.** والقاعدةُ
        # تمنعه أيضاً (`identity/0003`)، وهذا يقول للمستخدم أيَّ جزءٍ نقص.
        missing = [n for n, v in zip(("الاسم", "اسم الأب", "اسم الجد", "اسم العائلة"), parts)
                   if not v]
        if missing:
            return Response({"detail": f"ناقص: {'، '.join(missing)}"}, status=400)
        if account_type not in AccountType.values:
            return Response(
                {"detail": "نوعُ الحساب: مالك أو مطوّر",
                 "allowed": list(AccountType.values)},
                status=400,
            )

        with db_identity(user_id=None, service="auth"):
            with transaction.atomic():
                with connections["default"].cursor() as cur:
                    # **إبطالٌ ذرّيٌّ**: الشرطُ والتحديثُ في عبارةٍ واحدة، فلا
                    # يقبل مساران متزامنان نفسَ الرمز.
                    cur.execute(
                        "update identity.phone_challenge"
                        "   set consumed_at = now(), attempts = attempts + 1"
                        " where id = %s and consumed_at is null"
                        "   and expires_at > now() and code_hash = %s"
                        " returning phone, device_hash",
                        [challenge_id, _hash(code)],
                    )
                    row = cur.fetchone()
                    if row is None:
                        # **ولا يُقال أيُّهما**: رمزٌ خاطئ أم منتهٍ أم مُستهلَك.
                        # التمييزُ يُعطي مَن يخمّن خريطةَ ما بقي.
                        cur.execute(
                            "update identity.phone_challenge set attempts = attempts + 1"
                            " where id = %s and consumed_at is null",
                            [challenge_id],
                        )
                        return Response({"detail": "رمزٌ غيرُ صالح أو منتهٍ"}, status=400)

                    phone, device_hash = row

                    cur.execute("select id from identity.app_user where phone = %s", [phone])
                    existing = cur.fetchone()
                    if existing:
                        # **حسابٌ واحدٌ لكل رقم**: لا يُنشأ ثانٍ، ولا يُعدَّل
                        # اسمُ القائم من مسار تسجيل.
                        account_id = existing[0]
                    else:
                        cur.execute(
                            "insert into identity.app_user"
                            " (phone, given_name, father_name, grandfather_name,"
                            "  family_name, account_type)"
                            " values (%s,%s,%s,%s,%s,%s) returning id",
                            [phone, *parts, account_type],
                        )
                        account_id = cur.fetchone()[0]

                    cur.execute(
                        "insert into identity.device_binding (user_id, device_hash)"
                        " values (%s, %s) on conflict do nothing",
                        [account_id, device_hash],
                    )

        return Response(
            {"account_id": str(account_id),
             "access_token": issue_access_token(str(account_id)),
             "created": existing is None},
            status=201 if existing is None else 200,
        )
