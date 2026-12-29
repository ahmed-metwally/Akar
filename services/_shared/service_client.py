"""The one module every call out of a service goes through.

Why a module and not a bare `urlopen` at each call site: a neighbour can fail
in ways that have nothing to do with the caller's intent — it can hang, refuse,
answer 500, or answer 200 with a body that is not what the contract promised.
Left to each call site, each of those becomes whatever exception the transport
happened to raise, and the caller turns it into a generic 500. Routed through
here, every one of them arrives as a DownstreamError that names the service and
the reason, and the caller decides what the client sees.

The transport is the standard library on purpose: a timeout, a status code and
a JSON body are all this needs, and every added dependency is one more thing to
vet and to keep current.
"""
import json
import time
import urllib.error
import urllib.request


# A status answer is a few dozen bytes. A megabyte is already absurd, and an
# unbounded read lets a neighbour decide how much memory this process uses.
MAX_BODY_BYTES = 1 << 20

# Reading in chunks is what makes the deadline below checkable at all: one
# read() of the whole body would block inside the socket layer with nothing to
# interrupt it.
CHUNK_BYTES = 8192


class DownstreamError(Exception):
    """A call out of this service did not produce a usable answer."""

    def __init__(
        self,
        service: str,
        reason: str,
        detail: str = "",
        status: int | None = None,
        payload: dict | None = None,
    ):
        self.service = service
        self.reason = reason
        self.detail = detail
        self.status = status
        # **جسمُ الجارة حين تردّ بحالةٍ دالّة.** كان يُغلَق قبل قراءته، فيصل
        # الرمزُ بلا سببه: حدُّ معدّلٍ بلا `scope` يقول أرقمٌ هو أم جهاز،
        # وتعطُّلُ مزوّدٍ بلا `reason`. **فالبوّابةُ كانت تُعيد صياغةَ ما لا
        # تعرفه**، وتُصبح رسالتُها أعمَّ من رسالة من يعرف (تذكرة #252).
        #
        # **ولا يُقرأ لكل حالة**: `None` حيث لا جسمَ أو لا يُفهَم، فمن يقرؤه
        # يفحص وجودَه ولا يفترضه.
        self.payload = payload
        super().__init__(f"{service}: {reason}" + (f" — {detail}" if detail else ""))


class DownstreamUnavailable(DownstreamError):
    """The neighbour did not answer, or could not serve the request."""


class DownstreamMalformed(DownstreamError):
    """The neighbour answered, but not with what the contract promised."""


class ServiceClient:
    """Calls one neighbouring service. One instance per dependency."""

    def __init__(self, service: str, base_url: str, timeout: float):
        self.service = service
        # No rstrip("/"): urllib normalises "host//path" to "/path" before it
        # reaches the wire, so a trailing slash here is already harmless. Test
        # 7 in test_service_client.py pins that.
        self.base_url = base_url
        self.timeout = timeout

    def _read_within(self, response, deadline: float) -> bytes:
        """Read the body under a wall-clock deadline and a size cap.

        The timeout urllib takes applies to each socket operation, not to the
        call: a neighbour that trickles one byte at a time stays inside it
        indefinitely. Measured, a 0.5s timeout held a call 20.4s that way. Every
        authenticated request at the Gateway pays this call, so an unbounded one
        pins the worker pool until even liveness stops answering — the cascade
        _shared/health.py exists to prevent.
        """
        chunks: list[bytes] = []
        size = 0
        # read1, not read: read(n) blocks until it has n bytes or the body
        # ends, so against a trickling neighbour one call swallows the whole
        # delay and the deadline below is never reached to be checked. read1
        # returns with whatever has arrived.
        read = getattr(response, "read1", None) or response.read
        while True:
            if time.monotonic() > deadline:
                raise DownstreamUnavailable(
                    self.service, "timeout", "the body was not delivered in time"
                )
            chunk = read(CHUNK_BYTES)
            if not chunk:
                return b"".join(chunks)
            size += len(chunk)
            if size > MAX_BODY_BYTES:
                raise DownstreamMalformed(
                    self.service, "too-large",
                    f"the body passed {MAX_BODY_BYTES} bytes",
                )
            chunks.append(chunk)

    def get_json(self, path: str) -> dict:
        return self._json(path, "GET", None)

    def post_json(self, path: str, payload: dict) -> dict:
        """Same handling as get_json, for a call that changes something.

        Routed through the same method on purpose: a POST fails in exactly the
        ways a GET does, and a second copy of this error handling is a second
        place for a neighbour's timeout to arrive as a bare transport
        exception. The caller is the saga step that carries a review decision
        across the service boundary, and it must be able to tell "did not
        happen" from "cannot tell" — which is what DownstreamError names.
        """
        return self._json(path, "POST", payload)

    def get_bytes(self, path: str) -> tuple[str, bytes]:
        """الجسمُ كما هو، ونوعُ محتواه. للوسائط: صورةٌ لا تُحلَّل JSON.

        **ونقلٌ واحدٌ للمسارين.** سلسلةُ الأخطاء أعلاه (مهلة · عنوانٌ معطوب ·
        جارٌ لا يردّ · خطأُ حالةٍ يُقرأ جسمُه قبل الإغلاق) صارت في `_fetch`،
        فلا تُكتب مرتين — ونسخةٌ ثانيةٌ منها تُصلَح في أحدهما وتبقى في الآخر.
        """
        return self._fetch(path, "GET", None)

    def _fetch(self, path: str, method: str, payload: dict | None) -> tuple[str, bytes]:
        deadline = time.monotonic() + self.timeout
        body_bytes = None
        headers = {}
        if payload is not None:
            body_bytes = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        try:
            request = urllib.request.Request(
                self.base_url + path, method=method, data=body_bytes, headers=headers
            )
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                content_type = response.headers.get("Content-Type", "")
                body = self._read_within(response, deadline)
        except urllib.error.HTTPError as exc:
            # **ويُقرأ الجسمُ قبل الإغلاق**: `exc` هو الردُّ نفسُه، وإغلاقُه
            # يُفقد ما فيه. والقراءةُ محدودةٌ بنفس المهلة والسقف، فجارةٌ
            # تُرسل خطأً لا ينتهي لا تُعلِّق هذا الطرف.
            payload = None
            try:
                raw = self._read_within(exc, deadline)
                if raw:
                    parsed = json.loads(raw.decode("utf-8"))
                    if isinstance(parsed, dict):
                        payload = parsed
            except Exception:  # noqa: BLE001
                # جسمُ خطأٍ مشوَّهٌ لا يُحوِّل حالةً معروفةً إلى عطبٍ آخر.
                payload = None
            # HTTPError *is* the response object, and `from exc` keeps it
            # alive on __cause__, so closing it here is what frees the socket.
            exc.close()
            raise DownstreamUnavailable(
                self.service,
                "status",
                exc.reason or "",
                status=exc.code,
                payload=payload,
            ) from exc
        except TimeoutError as exc:
            raise DownstreamUnavailable(self.service, "timeout", str(exc)) from exc
        except ValueError as exc:
            # urllib raises ValueError (not URLError) for a base URL with no
            # scheme, and it raises it inside Request(), before any transport
            # exists. Left uncaught it leaves this module as an error the
            # caller does not handle, and reaches the client as a generic 500.
            raise DownstreamUnavailable(
                self.service, "unreachable", f"bad base URL: {exc}"
            ) from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise DownstreamUnavailable(
                    self.service, "timeout", str(exc.reason)
                ) from exc
            raise DownstreamUnavailable(
                self.service, "unreachable", str(exc.reason)
            ) from exc
        return content_type, body

    def _json(self, path: str, method: str, payload: dict | None) -> dict:
        _content_type, body = self._fetch(path, method, payload)
        try:
            parsed = json.loads(body)
        except ValueError as exc:
            raise DownstreamMalformed(
                self.service, "malformed", "body is not JSON"
            ) from exc
        if not isinstance(parsed, dict):
            raise DownstreamMalformed(
                self.service, "malformed", f"body is {type(parsed).__name__}, not an object"
            )
        return parsed
