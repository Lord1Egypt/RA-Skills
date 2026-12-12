"""Long-lived localhost-only HTTP server for JobFit Memory."""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
import threading
import time
import traceback
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from jobfit_memory.skill_actions import dispatch  # noqa: E402
from jobfit_memory.browser_sessions import has_active_sessions  # noqa: E402
from model_runtime import LocalModelRuntime, MockModelRuntime  # noqa: E402


def configure_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")


class SkillServer(ThreadingHTTPServer):
    allow_reuse_address = True
    def __init__(self, address: tuple[str, int], runtime: Any, idle_timeout: int) -> None:
        super().__init__(address, Handler)
        self.runtime = runtime
        self.state = "loading"
        self.error = ""
        self.started_at = time.time()
        self.last_used_at = time.time()
        self.idle_timeout = idle_timeout


class Handler(BaseHTTPRequestHandler):
    server: SkillServer
    def log_message(self, _format: str, *_args: Any) -> None:
        return

    def _json(self, status: int, data: dict[str, Any]) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path != "/health":
            self._json(404, {"ok": False, "error": "not found"})
            return
        try:
            import psutil
            memory_mb = round(psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024, 1)
        except Exception:
            memory_mb = None
        self._json(200, {"ok": self.server.state == "running", "state": self.server.state, "error": self.server.error, "pid": os.getpid(), "uptime_s": round(time.time() - self.server.started_at, 1), "device": getattr(self.server.runtime, "device", "mock"), "memory_mb": memory_mb})

    def do_POST(self) -> None:
        if self.path == "/shutdown":
            self._json(200, {"ok": True, "state": "shutting_down"})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        if self.path != "/v1/action":
            self._json(404, {"ok": False, "error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            request = json.loads(self.rfile.read(length).decode("utf-8"))
            self.server.last_used_at = time.time()
            result = dispatch(str(request["action"]), dict(request.get("payload", {})), self.server.runtime)
            self.server.last_used_at = time.time()
            self._json(200, {"ok": True, "result": result})
        except Exception as exc:
            self._json(400, {"ok": False, "error": str(exc)})


def main() -> int:
    configure_utf8()
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=17864)
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--idle-timeout", type=int, default=300)
    args = parser.parse_args()
    runtime = MockModelRuntime() if args.mock else LocalModelRuntime()
    server = SkillServer(("127.0.0.1", args.port), runtime, args.idle_timeout)
    if args.mock:
        server.state = "running"
    else:
        def load_model() -> None:
            try:
                runtime.load()
                server.state = "running"
                server.last_used_at = time.time()
            except Exception:
                server.error = traceback.format_exc()
                server.state = "error"
        threading.Thread(target=load_model, daemon=True).start()

    def shutdown_when_idle() -> None:
        """Release model memory after inactivity; the client starts it again on demand."""
        while True:
            time.sleep(5)
            if server.state == "running" and not has_active_sessions() and time.time() - server.last_used_at >= server.idle_timeout:
                server.shutdown()
                return

    threading.Thread(target=shutdown_when_idle, daemon=True).start()
    server.serve_forever(poll_interval=0.5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
