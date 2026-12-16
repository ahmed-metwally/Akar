"""Tests for the inter-service client: how a call out of a service fails.

No database and no Django here. The subject is the one module every call to
another service goes through, and the three ways a neighbour disappoints it:
it never answers, it answers with an error, or it answers with something that
is not what the contract promised.

A real HTTP server on an ephemeral port serves those three cases, because a
mocked transport would prove only that the mock was configured, not that the
timeout is actually passed down to the socket.
"""
import json
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from _shared.service_client import (
    DownstreamMalformed,
    DownstreamUnavailable,
    ServiceClient,
)

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def raised(fn):
    """Run fn and return the exception it raised, or None."""
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - the point is to inspect it
        return exc
    return None


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802 - BaseHTTPRequestHandler's own spelling
        if self.path == "/slow":
            time.sleep(2)
            self._body(200, b'{"status": "ready"}')
        elif self.path == "/boom":
            self._body(500, b'{"detail": "boom"}')
        elif self.path == "/garbage":
            self._body(200, b"<html>not json</html>")
        elif self.path == "/list":
            self._body(200, b"[1, 2]")
        elif self.path == "/huge":
            # Valid JSON, just far more of it than a status answer could be.
            padding = b"x" * (2 * 1024 * 1024)
            self._body(200, b'{"status": "ready", "padding": "' + padding + b'"}')
        elif self.path == "/trickle":
            # Answers at once, then sends the body one byte at a time. Every
            # single read lands inside the socket timeout, so a timeout applied
            # per read never fires however long the whole call takes.
            payload = b'{"status": "ready", "padding": "' + b"x" * 18 + b'"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            for byte in payload:
                try:
                    self.wfile.write(bytes([byte]))
                    self.wfile.flush()
                except Exception:  # noqa: BLE001 - the client gave up, as asked
                    return
                time.sleep(0.4)
        elif self.path == "/readyz":
            self._body(200, b'{"status": "ready", "service": "identity"}')
        else:
            self._body(404, b'{"detail": "no such path", "asked": "%s"}'
                       % self.path.encode())

    def _body(self, status, payload):
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except ConnectionError:  # the caller gave up first, as the test asked
            return

    def log_message(self, *args):
        pass  # keep the suite's output readable


class _QuietServer(ThreadingHTTPServer):
    """A client that gives up mid-answer is the point of several tests here.

    The stand-in then writes to a socket the caller has already closed. On
    Windows that raises ConnectionAbortedError (WinError 10053) and
    socketserver prints a full traceback — into a run where every single check
    passed. The traceback is not a failure, and a green run that prints one
    teaches its reader to ignore tracebacks, which is how a real one gets
    missed. Any other error still prints.
    """

    def handle_error(self, request, client_address):
        if issubclass(sys.exc_info()[0] or Exception, ConnectionError):
            return
        super().handle_error(request, client_address)


server = _QuietServer(("127.0.0.1", 0), _Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
base_url = f"http://127.0.0.1:{server.server_address[1]}"

print("\n=== 1. a neighbour that never answers ===")
client = ServiceClient(service="identity", base_url=base_url, timeout=0.3)
started = time.monotonic()
error = raised(lambda: client.get_json("/slow"))
elapsed = time.monotonic() - started
check("a timeout raises DownstreamUnavailable, not the transport's own error",
      isinstance(error, DownstreamUnavailable), f"got {error!r}")
check("the timeout is passed down to the socket, not waited out",
      elapsed < 1.5, f"waited {elapsed:.2f}s")
check("the error names the service that did not answer",
      getattr(error, "service", None) == "identity", f"got {error!r}")
check("the error names the timeout as the reason",
      getattr(error, "reason", None) == "timeout", f"got {error!r}")

print("\n=== 2. a neighbour that answers with an error ===")
error = raised(lambda: client.get_json("/boom"))
check("a 500 raises DownstreamUnavailable, not the transport's HTTPError",
      isinstance(error, DownstreamUnavailable), f"got {error!r}")
check("the error carries the status the neighbour returned",
      getattr(error, "status", None) == 500, f"got {error!r}")
check("the error distinguishes a bad status from a timeout",
      getattr(error, "reason", None) == "status", f"got {error!r}")

print("\n=== 3. a neighbour that answers with something else ===")
error = raised(lambda: client.get_json("/garbage"))
check("a body that is not JSON raises DownstreamMalformed",
      isinstance(error, DownstreamMalformed), f"got {error!r}")
check("a contract breach is not reported as an outage",
      not isinstance(error, DownstreamUnavailable), f"got {error!r}")
check("the error names the service whose answer was unusable",
      getattr(error, "service", None) == "identity", f"got {error!r}")

print("\n=== 4. a neighbour that answers ===")
check("a well-formed answer comes back parsed",
      client.get_json("/readyz") == {"status": "ready", "service": "identity"},
      repr(client.get_json("/readyz")))

print("\n=== 5. a neighbour that answers with JSON of the wrong shape ===")
error = raised(lambda: client.get_json("/list"))
check("a JSON array where an object was promised raises DownstreamMalformed",
      isinstance(error, DownstreamMalformed), f"got {error!r}")

print("\n=== 6. a neighbour that is not there at all ===")
# The criterion the issue names: a service behind the gateway is down, and the
# caller gets a defined behaviour rather than whatever the socket raised.
# Bind, read the port, release it: a hard-coded "closed" port is a guess, and
# CI points IDENTITY_BASE_URL at the same number this file used to assume.
probe = socket.socket()
probe.bind(("127.0.0.1", 0))
dead_port = probe.getsockname()[1]
probe.close()
down = ServiceClient(
    service="identity", base_url=f"http://127.0.0.1:{dead_port}", timeout=0.3
)
error = raised(lambda: down.get_json("/readyz"))
check("a refused connection raises DownstreamUnavailable",
      isinstance(error, DownstreamUnavailable), f"got {error!r}")
# Linux answers a closed port with RST at once, so the reason is "unreachable".
# Windows may instead drop the SYN — the default for a port nothing listens on —
# and then "timeout" is the only truthful reading of what happened. Either way
# the call ends in DownstreamUnavailable, which is what the issue asks for; the
# finer label belongs to the operating system, so pin it where it can be pinned.
if sys.platform == "win32":
    check("the error names a defined reason: refused or timed out",
          getattr(error, "reason", None) in ("unreachable", "timeout"),
          f"got {error!r}")
else:
    check("the error names being unreachable, not a timeout",
          getattr(error, "reason", None) == "unreachable", f"got {error!r}")

print("\n=== 7. a base URL configured with a trailing slash ===")
# The base URL comes from an environment variable, so sooner or later one
# carries a trailing slash. The path must not become "//readyz".
slashed = ServiceClient(
    service="identity", base_url=base_url + "/", timeout=2.0
)
check("a trailing slash in the base URL does not double the separator",
      slashed.get_json("/readyz") == {"status": "ready", "service": "identity"},
      repr(raised(lambda: slashed.get_json("/readyz"))))

print("\n=== 8. a base URL with no scheme ===")
# A typo in one environment variable (identity.svc for http://identity.svc)
# must not become an uncaught ValueError out of urllib: the caller catches
# DownstreamError and nothing else, so anything else reaches the client as a
# generic 500 the contract never declares.
for bad in ("identity.svc", "//identity:8000", ""):
    broken = ServiceClient(service="identity", base_url=bad, timeout=0.3)
    error = raised(lambda: broken.get_json("/readyz"))
    check(f"base_url {bad!r} raises DownstreamError, not the URL parser's own error",
          isinstance(error, DownstreamUnavailable), f"got {error!r}")

print("\n=== 9. a neighbour that answers slowly, forever ===")
# The timeout urllib takes applies to each socket operation, not to the call.
# A neighbour that trickles one byte at a time stays inside it indefinitely, so
# the call must carry a deadline of its own. Every authenticated request at the
# Gateway pays this call, so an unbounded one pins the worker pool and even
# liveness stops answering — the cascade _shared/health.py exists to avoid.
slow = ServiceClient(service="identity", base_url=base_url, timeout=0.5)
started = time.monotonic()
error = raised(lambda: slow.get_json("/trickle"))
elapsed = time.monotonic() - started
check("a trickling neighbour raises DownstreamUnavailable",
      isinstance(error, DownstreamUnavailable), f"got {error!r}")
check("and the call is bounded by its own deadline, not by each read",
      elapsed < 2.0, f"took {elapsed:.1f}s")

print("\n=== 10. a neighbour that answers with far too much ===")
# Without a cap the neighbour decides how much memory this process uses. The
# answer is well-formed JSON, so only the size makes it unusable.
big = ServiceClient(service="identity", base_url=base_url, timeout=5.0)
error = raised(lambda: big.get_json("/huge"))
check("a body past the cap is refused, not buffered whole",
      isinstance(error, DownstreamMalformed), f"got {error!r}")
check("and the reason says it was the size",
      getattr(error, "reason", None) == "too-large", f"got {error!r}")

server.shutdown()
print(f"\n{ok} passed, {fail} failed")
raise SystemExit(1 if fail else 0)
