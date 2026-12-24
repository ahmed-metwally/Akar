"""رمزُ الوقت (TOTP · RFC 6238) من المكتبة القياسية وحدَها.

**ولا مكتبةَ خارجية لثلاثين سطراً.** الخوارزميةُ محدَّدةٌ في معيارٍ مفتوح،
وتطبيقُها قصيرٌ ومُختبَرٌ هنا على متّجهات RFC 4226 المرجعية. وإضافةُ اعتمادٍ
جديدٍ إلى خدمةٍ تفتح مستنداتِ الناس ثمنُها أغلى من ثلاثين سطراً نقرؤها.

والنافذةُ ثلاثون ثانية، ويُقبل ما قبلها وما بعدها (`±1`) لفرق ساعة الجهاز —
ولا أوسعُ من ذلك: كلُّ نافذةٍ زائدةٍ تمديدٌ لعمر رمزٍ مسروق.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import struct
import time
import urllib.parse

STEP = 30
DIGITS = 6
#: نوافذُ السماح قبل وبعد. **واحدةٌ لا أكثر** — انظر رأس الملف.
DRIFT = 1


def new_secret(length: int = 20) -> str:
    """سرٌّ عشوائيٌّ بترميز base32 بلا حشو — ما تقبله تطبيقاتُ المصادقة."""
    return base64.b32encode(secrets.token_bytes(length)).decode().rstrip("=")


def _code(secret: str, counter: int) -> str:
    pad = "=" * (-len(secret) % 8)
    key = base64.b32decode(secret.upper() + pad, casefold=True)
    mac = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F
    code = struct.unpack(">I", mac[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code % (10**DIGITS)).zfill(DIGITS)


def verify(secret: str, code: str, now: float | None = None) -> bool:
    """**مقارنةٌ ثابتةُ الزمن**: المقارنةُ العادية تُسرّب طولَ البادئة
    الصحيحة عبر زمن التنفيذ، وستُّ خاناتٍ تُخمَّن بذلك أسرعَ بكثير."""
    code = (code or "").strip().replace(" ", "")
    if not code.isdigit() or len(code) != DIGITS:
        return False
    counter = int((now if now is not None else time.time()) // STEP)
    return any(
        hmac.compare_digest(_code(secret, counter + d), code)
        for d in range(-DRIFT, DRIFT + 1)
    )


def provisioning_uri(secret: str, username: str, issuer: str = "MELK Review") -> str:
    """ما يُقرأ برمز QR في تطبيق المصادقة."""
    label = urllib.parse.quote(f"{issuer}:{username}")
    query = urllib.parse.urlencode(
        {"secret": secret, "issuer": issuer, "digits": DIGITS, "period": STEP}
    )
    return f"otpauth://totp/{label}?{query}"


# ═══════════ كلمةُ السرّ ═══════════
# scrypt من `hashlib`: مُقاوِمٌ للعتاد المخصَّص بخلاف PBKDF2، وفي المكتبة
# القياسية بخلاف argon2. والمعاملاتُ مكتوبةٌ في الهاش نفسِه فتُرفع لاحقاً
# بلا أن تبطل الكلماتُ القديمة.
_N, _R, _P = 2**14, 8, 1


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return "scrypt${}${}${}${}${}".format(
        _N, _R, _P, base64.b64encode(salt).decode(), base64.b64encode(dk).decode()
    )


def check_password(password: str, stored: str) -> bool:
    try:
        tag, n, r, p, salt_b64, dk_b64 = stored.split("$")
        if tag != "scrypt":
            return False
        dk = hashlib.scrypt(
            password.encode(),
            salt=base64.b64decode(salt_b64),
            n=int(n), r=int(r), p=int(p),
            dklen=len(base64.b64decode(dk_b64)),
        )
    except Exception:  # noqa: BLE001 — هاشٌ تالفٌ يُعامَل كعدم تطابق
        return False
    return hmac.compare_digest(dk, base64.b64decode(dk_b64))
