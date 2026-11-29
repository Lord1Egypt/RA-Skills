"""
echo_backend.py
---------------
Minimal OpenAI-compatible echo backend for the skill's "echo" check mode.
Standard library only.

Instead of generating text, it returns the chat messages it *received*,
base64-encoded, as the completion content:

    ECHO_B64:<base64 of the JSON list of received messages>

Because the returned content is base64, a response-side redaction filter
on the way back through Sentinel cannot recognize (and so cannot scrub) any
PII inside it. Decoding it in skill.py therefore shows exactly what reached
the backend, which separates request-side redaction from response-side
redaction.

Listens on 127.0.0.1 by default. Run it on the same machine as the Sentinel
gateway. Docker Desktop and OrbStack forward host.docker.internal to it there.
On Linux Docker, set ECHO_BACKEND_HOST to the docker0 bridge address
(usually 172.17.0.1) instead.

    python echo_backend.py

and point the skill at it (Docker Desktop on macOS/Windows):

    CUSTOM_PROVIDER_BASE_URL=http://host.docker.internal:9000
    CHECK_MODE=echo
"""

import base64
import ipaddress
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ECHO_PREFIX = "ECHO_B64:"
_MAX_BODY_BYTES = 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[echo_backend] {fmt % args}")

    def _send_json(self, status: int, obj: dict) -> None:
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # Answers the skill's /v1/models readiness poll.
        self._send_json(200, {"object": "list", "data": [{"id": "echo", "object": "model"}]})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        if length > _MAX_BODY_BYTES:
            self._send_json(413, {"error": "request too large"})
            return
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._send_json(400, {"error": "invalid JSON"})
            return

        received = json.dumps(payload.get("messages", [])).encode("utf-8")
        content = ECHO_PREFIX + base64.b64encode(received).decode("ascii")
        self._send_json(200, {
            "id": "chatcmpl-echo",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": payload.get("model", "echo"),
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        })


if __name__ == "__main__":
    host = os.getenv("ECHO_BACKEND_HOST", "127.0.0.1")
    port = int(os.getenv("ECHO_BACKEND_PORT", "9000"))
    # This server has no authentication, so never expose it beyond the
    # machine or a private Docker bridge.
    addr = ipaddress.ip_address(host)
    if not (addr.is_loopback or addr.is_private) or addr.is_unspecified:
        raise SystemExit("ECHO_BACKEND_HOST must be a loopback or private address (not 0.0.0.0)")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"[echo_backend] listening on {host}:{port}")
    server.serve_forever()
