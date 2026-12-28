"""رمزُ وصول Keycloak، يُتحقَّق منه بمفتاحٍ عامٍّ من JWKS — تذكرة 01 (MELK-0042).

**ما يُفحص:** التوقيعُ (RS256 وحدَها) · جهةُ الإصدار · الجمهور · مدةُ الصلاحية ·
ونوعُ الرمز. **وما لا يُفحص هنا:** الحظر — يُسأل عنه `identity` كلَّ طلبٍ في
`authentication.py`، لأن رمزاً صحيحاً ادّعاءٌ عن الهوية لا عن الإذن.

═══ ثلاثُ حالاتٍ للمفاتيح، لا اثنتان ═══

| الحال | السلوك |
|---|---|
| المفتاحُ في الذاكرة | التحقُّقُ محلياً يكمل، **ولو كان Keycloak ساقطاً** |
| المخزنُ باردٌ أو المفتاحُ مجهولٌ، وKeycloak متعذِّر | **503 — يفشل مغلقاً** |
| المفتاحُ مجهولٌ وKeycloak يُجيب بغيره | 401: الرمزُ لم يوقّعه نطاقُنا |

**والمفتاحُ المجهولُ لا يُطلب في كل طلب**: رمزٌ مزوَّرٌ بـ`kid` عشوائيٍّ كان سيجعل
كلَّ طلبٍ نداءً إلى Keycloak. فالجلبُ بسببه لا يتكرّر قبل `REFETCH_SECONDS`.

═══ والرمزُ المُعاد ترميزه يسقط بالتوقيع، والشكلُ فحصٌ مبكّر ═══

الصيغةُ القديمة وقّعت **الحمولةَ بعد فكّها**، و`urlsafe_b64decode` يُسقط بصمتٍ كلَّ
حرفٍ خارج أبجديته — فكان رمزٌ أُدخل فيه `*` يتحقّق وهو نصٌّ آخر. **أمّا JWS فيوقّع
النصَّ المرمَّز نفسَه** (RFC 7515 §5.1)، فأيُّ حرفٍ يُضاف يُسقط التوقيع. جُرِّب: بإزالة
فحص الشكل أدناه يبقى القسمُ 8d من `test_gateway` أخضر — **فالحارسُ هو التوقيع**،
والشكلُ يردّ ما ليس رمزاً قبل أن يُطلب له مفتاحٌ من Keycloak.
"""
from __future__ import annotations

import json
import re
import threading
import time
import urllib.error
import urllib.request
import uuid

import jwt
from django.conf import settings

ALGORITHMS = ["RS256"]
REFETCH_SECONDS = 30.0
LEEWAY_SECONDS = 10
_SHAPE = re.compile(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
_MAX_JWKS_BYTES = 256 * 1024


class InvalidToken(Exception):
    """لم يوقّعه نطاقُنا، أو عُدِّل، أو ليس لهذه البوّابة."""


class ExpiredToken(Exception):
    """رمزُنا وقد انتهى — منفصلٌ ليُقال للعميل: ادخل ثانيةً، لا «مزوَّر»."""


class KeysUnavailable(Exception):
    """لا يُعرف المفتاحُ وKeycloak لا يُجيب — فلا يُعدَّى أحد (503)."""


def jwks_url() -> str:
    return f"{settings.KEYCLOAK_INTERNAL_URL}/protocol/openid-connect/certs"


class _KeyCache:
    def __init__(self):
        self._lock = threading.Lock()
        self._keys: dict[str, object] = {}
        self._last_attempt = 0.0
        self._last_ok = False

    def clear(self) -> None:
        """للاختبار: مخزنٌ بارد كما بعد إقلاعٍ جديد."""
        with self._lock:
            self._keys = {}
            self._last_attempt = 0.0
            self._last_ok = False

    def _fetch(self) -> dict[str, object]:
        request = urllib.request.Request(jwks_url(), headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=settings.KEYCLOAK_TIMEOUT_SECONDS) as r:
            raw = r.read(_MAX_JWKS_BYTES + 1)
        if len(raw) > _MAX_JWKS_BYTES:
            raise ValueError("JWKS answer is larger than any key set should be")
        document = json.loads(raw.decode("utf-8"))
        keys = {}
        for entry in document.get("keys", []):
            # مفاتيحُ التوقيع بخوارزميتنا وحدَها: مفتاحُ تشفيرٍ في نفس المجموعة لا
            # يصير مفتاحَ تحقُّق.
            if entry.get("use", "sig") != "sig" or entry.get("alg", "RS256") not in ALGORITHMS:
                continue
            if entry.get("kty") != "RSA" or not entry.get("kid"):
                continue
            keys[entry["kid"]] = jwt.PyJWK(entry, algorithm="RS256").key
        return keys

    def key_for(self, kid: str):
        with self._lock:
            if kid in self._keys:
                return self._keys[kid]
            recently = time.monotonic() - self._last_attempt < REFETCH_SECONDS
            if recently and self._last_ok:
                # Keycloak أجاب للتوّ ولم يكن المفتاحُ فيه: ليس مفتاحَنا.
                raise InvalidToken("unknown signing key")
            if not recently:
                self._last_attempt = time.monotonic()
                try:
                    fetched = self._fetch()
                except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
                    self._last_ok = False
                    raise KeysUnavailable(f"keycloak could not be reached ({exc})") from exc
                self._last_ok = True
                # **يُضاف ولا يُستبدَل**: مفتاحٌ قديمٌ ما زالت رموزُه حيّةً بعد التدوير
                # يبقى صالحاً حتى تنتهي — وKeycloak يُبقيه في JWKS طوالَ ذلك أصلاً.
                self._keys.update(fetched)
                if kid in self._keys:
                    return self._keys[kid]
                raise InvalidToken("unknown signing key")
            raise KeysUnavailable("keycloak could not be reached recently")


keys = _KeyCache()


def verify_access_token(raw: str) -> dict:
    """يُرجع ادّعاءاتِ رمزٍ صحيح، أو يرمي InvalidToken / ExpiredToken / KeysUnavailable."""
    if not _SHAPE.fullmatch(raw):
        raise InvalidToken("not a compact JWS")
    try:
        header = jwt.get_unverified_header(raw)
    except jwt.PyJWTError as exc:
        raise InvalidToken("unreadable header") from exc
    # **الخوارزميةُ من قائمتنا لا من الرأس**: `none` أو HS256 بالمفتاح العامّ سرّاً
    # هما الثغرتان المعروفتان في JWT، وكلتاهما تبدأ بتصديق `alg` في الرأس.
    if header.get("alg") not in ALGORITHMS:
        raise InvalidToken("algorithm not accepted")
    kid = header.get("kid")
    if not isinstance(kid, str) or not kid:
        raise InvalidToken("no key id")

    key = keys.key_for(kid)
    try:
        claims = jwt.decode(
            raw,
            key=key,
            algorithms=ALGORITHMS,
            audience=settings.KEYCLOAK_AUDIENCE,
            issuer=settings.KEYCLOAK_ISSUER,
            leeway=LEEWAY_SECONDS,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise ExpiredToken("expired") from exc
    except jwt.PyJWTError as exc:
        raise InvalidToken(type(exc).__name__) from exc

    # **والأزمنةُ أعدادٌ لا نصوص**: PyJWT يحوّل `"exp": "9999999999"` إلى عددٍ بنفسه
    # فيقبله. وRFC 7519 §2 يجعلها NumericDate — ونصٌّ هنا يعني مُصدِراً لا نعرفه.
    for name in ("exp", "iat"):
        if type(claims.get(name)) is not int:
            raise InvalidToken(f"{name} is not a NumericDate")

    # **رمزُ وصولٍ لا رمزُ هوية**: رمزُ الهوية (`typ: ID`) يُعطى للويب ليعرف من دخل،
    # وقبولُه هنا يجعل ما يُحفظ للعرض مفتاحاً للسطح.
    if claims.get("typ") != "Bearer":
        raise InvalidToken("not an access token")
    sub = claims.get("sub")
    try:
        if not isinstance(sub, str) or str(uuid.UUID(sub)) != sub.lower():
            raise ValueError
    except ValueError:
        raise InvalidToken("subject is not a UUID") from None
    return claims
