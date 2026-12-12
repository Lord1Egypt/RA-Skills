"""LocalShield localhost service.

The service exposes a small JSON HTTP contract on 127.0.0.1. It is intended
to be started by client.py or run.ps1 and never binds to a public interface.
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from localshield_core import LocalShieldEngine, LocalShieldError, error_result


def _configure_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")


class LocalShieldHandler(BaseHTTPRequestHandler):
    server_version = "LocalShield/1.0"

    def setup(self) -> None:
        super().setup()
        self.connection.settimeout(15.0)

    def _authorized(self) -> bool:
        expected = getattr(self.server, "auth_token", "")
        supplied = self.headers.get("X-LocalShield-Token", "")
        if expected and hmac.compare_digest(supplied, expected):
            return True
        self._send(401, {"error": "unauthorized"})
        return False

    def _send(self, status: int, payload: dict[str, Any]) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if not self._authorized():
            return
        if self.path == "/health":
            engine = getattr(self.server, "engine")
            self._send(200, {
                "product": "LocalShield",
                "status": "ok",
                "transport": "localhost-http",
                "network_calls": 0,
                "model_local": True,
                **engine.health(),
            })
            return
        self._send(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        if not self._authorized():
            return
        if self.path != "/inspect":
            self._send(404, {"error": "not_found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 2 * 1024 * 1024:
                raise LocalShieldError("REQUEST_TOO_LARGE", "请求 JSON 超过 2 MB 或为空。")
            semaphore = getattr(self.server, "request_semaphore")
            if not semaphore.acquire(blocking=False):
                self._send(429, {"error": "busy", "message": "LocalShield 当前正在处理其他请求，请稍后重试。"})
                return
            try:
                body = self.rfile.read(length)
                request = json.loads(body.decode("utf-8"))
                if not isinstance(request, dict):
                    raise LocalShieldError("REQUEST_INVALID", "请求必须是 JSON 对象。")
                engine = getattr(self.server, "engine")
                result = engine.inspect(request)
                self._send(200, result)
            finally:
                semaphore.release()
        except LocalShieldError as exc:
            self._send(200, error_result(exc))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self._send(200, error_result(LocalShieldError("REQUEST_INVALID", f"请求 JSON 无效：{exc}")))
        except Exception as exc:  # Keep the host contract structured on unexpected failures.
            self._send(200, error_result(LocalShieldError("INTERNAL_ERROR", f"本地服务处理失败：{exc}")))

    def log_message(self, format: str, *args: Any) -> None:
        # Keep stdout machine-readable for host calls; diagnostics go to stderr.
        print(f"[localshield] {format % args}", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="LocalShield localhost service")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--token", default=os.environ.get("LOCALSHIELD_SERVER_TOKEN"))
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.host not in {"127.0.0.1", "localhost", "::1"}:
        print("LocalShield only binds to a loopback address.", file=sys.stderr)
        return 1
    if not args.token or len(args.token) < 32:
        print("LocalShield requires a per-process authentication token.", file=sys.stderr)
        return 1
    if not 1 <= args.port <= 65535:
        print("LocalShield port must be between 1 and 65535.", file=sys.stderr)
        return 1
    root = Path(args.root).resolve()
    server = ThreadingHTTPServer((args.host, args.port), LocalShieldHandler)
    server.skill_root = str(root)  # type: ignore[attr-defined]
    server.engine = LocalShieldEngine(root)  # type: ignore[attr-defined]
    server.auth_token = args.token  # type: ignore[attr-defined]
    server.request_semaphore = threading.BoundedSemaphore(4)  # type: ignore[attr-defined]
    server.daemon_threads = True
    print(f"LocalShield server listening on http://{args.host}:{args.port}", file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    _configure_streams()
    raise SystemExit(main())
