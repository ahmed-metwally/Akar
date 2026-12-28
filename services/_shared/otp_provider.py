"""عميلُ مزوّد الرمز لمرة واحدة — سيمٌ واحدٌ لا أكثر (ADR-0005 قرار 7).

**ولماذا وحدةٌ واحدة.** القرارُ السابع ينصّ أن لكل تكاملٍ خارجيٍّ **سيماً واحداً**
فيُختبر تعطّلُه. ومزوّدُ الرسائل يفشل بثلاثِ صورٍ مختلفة، وكلُّ واحدةٍ تُنتج عطباً
مختلفاً إن لم تُمسك:

| الصورة | العطبُ إن لم تُمسك |
|---|---|
| **انتهاءُ المهلة** | الطلبُ يتعلّق، والمستخدمُ يُعيد فيُستهلك حدُّ معدّله |
| **خطأٌ من المزوّد** | يُقرأ نجاحاً فيُنشأ تحدٍّ بلا رسالةٍ تصل |
| **استجابةٌ مشوَّهة** | `KeyError` يُقرأ خطأً عامّاً، والرسالةُ للمستخدم لا تقول شيئاً |

**والثلاثةُ تُرجع نفسَ الصنف** `OtpUnavailable`، لأن §8 يجعل تصرُّفَ المنصة واحداً:
**«عند تعطّل مزوّد OTP: لا تسجيل جديد إطلاقاً»**. والتمييزُ بينها للسجلّ لا للمسار.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass


class OtpUnavailable(Exception):
    """المزوّدُ لم يُرسل. **ولا تسجيلَ جديدٍ إطلاقاً** (§8)."""

    def __init__(self, reason: str, detail: str = ""):
        self.reason = reason
        self.detail = detail
        super().__init__(f"{reason}: {detail}" if detail else reason)


@dataclass(frozen=True)
class Sent:
    provider_ref: str


class OtpProvider:
    """السيمُ الوحيد. ويُستبدَل في الاختبار بكائنٍ له نفسُ `send`."""

    def __init__(self, base_url: str, api_key: str, timeout: float = 5.0):
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout = timeout

    def send(self, phone: str, code: str) -> Sent:
        body = json.dumps({"to": phone, "text": code}).encode()
        req = urllib.request.Request(
            f"{self._base_url}/messages",
            data=body,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self._api_key}"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                raw = resp.read()
        except TimeoutError as e:
            raise OtpUnavailable("timeout", str(e)) from e
        except urllib.error.HTTPError as e:
            raise OtpUnavailable("provider_error", f"HTTP {e.code}") from e
        except urllib.error.URLError as e:
            # `URLError` يلفّ انتهاءَ المهلة أيضاً في بعض الإصدارات.
            if isinstance(e.reason, TimeoutError):
                raise OtpUnavailable("timeout", str(e.reason)) from e
            raise OtpUnavailable("unreachable", str(e.reason)) from e

        try:
            parsed = json.loads(raw)
            ref = parsed["id"]
        except (ValueError, KeyError, TypeError) as e:
            # **استجابةٌ مشوَّهة**: لا تُقرأ نجاحاً ولا خطأً عامّاً.
            raise OtpUnavailable("malformed_response", raw[:200].decode(errors="replace")) from e

        if not ref:
            raise OtpUnavailable("malformed_response", "معرّفٌ فارغ")
        return Sent(provider_ref=str(ref))
