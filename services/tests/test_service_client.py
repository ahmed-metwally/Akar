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
import os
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
        elif self.path == "/readyz":
            self._body(200, b'{"status": "ready", "service": "identity"}')
        else:
            self._body(404, b'{"detail": "no such path", "asked": "%s"}'
                       % self.path.encode())

    def _body(self, status, payload):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass  # keep the suite's output readable


server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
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
dead_port = os.environ.get("RUNTIME_TEST_DEAD_PORT", "59999")
down = ServiceClient(
    service="identity", base_url=f"http://127.0.0.1:{dead_port}", timeout=0.3
)
error = raised(lambda: down.get_json("/readyz"))
check("a refused connection raises DownstreamUnavailable",
      isinstance(error, DownstreamUnavailable), f"got {error!r}")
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

server.shutdown()
print(f"\n{ok} passed, {fail} failed")
raise SystemExit(1 if fail else 0)
