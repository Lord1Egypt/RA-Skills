"""Short-lived LocalShield client used by run.ps1 and Agent hosts."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from render_result import write_result_panel


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
DEFAULT_URL = "http://127.0.0.1:8765"
TOKEN_PATH = SKILL_ROOT / ".runtime" / "server.token"


def _configure_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")


def _validate_loopback_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("LocalShield 仅允许 http://127.0.0.1、localhost 或 ::1 回环地址。")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("LocalShield 服务地址不能包含凭据、查询参数或片段。")
    if parsed.path not in {"", "/"}:
        raise ValueError("LocalShield 服务地址不能包含路径。")
    try:
        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            raise ValueError("LocalShield 服务端口无效。")
    except ValueError as exc:
        raise ValueError("LocalShield 服务端口无效。") from exc
    return url.rstrip("/")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="LocalShield preflight client")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", dest="input_path", help="要检查的本地文件")
    source.add_argument("--text", help="直接检查的文本")
    parser.add_argument("--action", default="audit", choices=["audit", "upload", "publish", "share", "send", "commit", "summarize"])
    parser.add_argument("--destination", default="unknown", choices=["local", "internal", "external_cloud", "external_partner", "public_web", "public_repo", "unknown"])
    parser.add_argument("--mode", default="gate", choices=["audit", "sanitize", "gate"])
    parser.add_argument("--host", dest="host_profile", default="workbuddy", choices=["workbuddy", "generic", "qoder", "trae"])
    parser.add_argument("--policy", default="workbuddy_contract_policy")
    parser.add_argument("--device", default=os.environ.get("LOCALSHIELD_DEVICE", "AUTO"), choices=["AUTO", "CPU", "GPU", "NPU"])
    parser.add_argument("--policy-path")
    parser.add_argument("--model-path")
    parser.add_argument("--output-dir")
    parser.add_argument("--server-url", default=os.environ.get("LOCALSHIELD_SERVER_URL", DEFAULT_URL))
    parser.add_argument("--include-model-trace", action="store_true")
    parser.add_argument("--no-sanitized-copy", action="store_true")
    parser.add_argument("--no-start-server", action="store_true")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--compact", action="store_true", help="输出单行 JSON")
    parser.add_argument("--render-html", action="store_true", help="将返回的决策 JSON 自动渲染为 HTML 面板")
    parser.add_argument("--html-output", help="HTML 面板输出路径；默认写入 outputs/<request_id>/decision_result.html")
    return parser


def _request(
    url: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: float = 30.0,
    token: str | None = None,
) -> dict[str, Any]:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    if token:
        headers["X-LocalShield-Token"] = token
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _read_server_token() -> str | None:
    try:
        token = TOKEN_PATH.read_text(encoding="ascii").strip()
    except (FileNotFoundError, OSError, UnicodeDecodeError):
        return None
    return token if len(token) >= 32 else None


def _write_server_token(token: str) -> None:
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = TOKEN_PATH.with_name(f".server.token.{secrets.token_hex(8)}.tmp")
    try:
        temporary.write_text(token + "\n", encoding="ascii")
        os.replace(temporary, TOKEN_PATH)
        try:
            os.chmod(TOKEN_PATH, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
    finally:
        temporary.unlink(missing_ok=True)


def _healthy(base_url: str, timeout: float = 1.0, token: str | None = None) -> bool:
    try:
        result = _request(base_url.rstrip("/") + "/health", timeout=timeout, token=token)
        return result.get("status") == "ok" and result.get("product") == "LocalShield"
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return False


def _start_server(base_url: str, timeout: float) -> None:
    parsed = urllib.parse.urlparse(base_url)
    parsed_port = parsed.port or 8765
    token = secrets.token_urlsafe(32)
    _write_server_token(token)
    runtime_dir = SKILL_ROOT / ".runtime"
    runtime_dir.mkdir(parents=True, exist_ok=True)
    log_path = runtime_dir / "server.log"
    log_handle = log_path.open("a", encoding="utf-8")
    command = [sys.executable, str(SCRIPT_DIR / "server.py"), "--host", "127.0.0.1", "--port", str(parsed_port), "--root", str(SKILL_ROOT)]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    environment = os.environ.copy()
    environment["LOCALSHIELD_SERVER_TOKEN"] = token
    subprocess.Popen(command, cwd=str(SKILL_ROOT), stdout=log_handle, stderr=log_handle, creationflags=creationflags, env=environment)
    log_handle.close()
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _healthy(base_url, timeout=0.5, token=token):
            return
        time.sleep(0.15)
    raise RuntimeError(f"LocalShield 服务未能在 {timeout:.1f} 秒内启动。日志：{log_path}")


def main() -> int:
    args = build_parser().parse_args()
    args.server_url = _validate_loopback_url(args.server_url)
    token = _read_server_token()
    if not _healthy(args.server_url, timeout=0.6, token=token):
        if args.no_start_server:
            raise RuntimeError("LocalShield 服务不可用，且已指定 --no-start-server。")
        _start_server(args.server_url, args.timeout)
        token = _read_server_token()
    if not token:
        raise RuntimeError("LocalShield 服务认证令牌不存在，请重新启动服务。")
    resolved_input = str(Path(args.input_path).expanduser().resolve()) if args.input_path else None
    resolved_policy_path = str(Path(args.policy_path).expanduser().resolve()) if args.policy_path else None
    resolved_model_path = str(Path(args.model_path).expanduser().resolve()) if args.model_path else None
    resolved_output_dir = str(Path(args.output_dir).expanduser().resolve()) if args.output_dir else None
    payload: dict[str, Any] = {
        "input_path": resolved_input,
        "text": args.text,
        "action": args.action,
        "destination": args.destination,
        "mode": args.mode,
        "host_profile": args.host_profile,
        "policy": args.policy,
        "device": args.device,
        "policy_path": resolved_policy_path,
        "model_path": resolved_model_path,
        "output_dir": resolved_output_dir,
        "include_model_trace": args.include_model_trace,
        "generate_sanitized": not args.no_sanitized_copy,
    }
    result = _request(args.server_url.rstrip("/") + "/inspect", method="POST", payload=payload, timeout=args.timeout, token=token)
    if args.render_html:
        output_path = Path(args.html_output).expanduser().resolve() if args.html_output else SKILL_ROOT / "outputs" / result.get("request_id", secrets.token_hex(8)) / "decision_result.html"
        panel_path = write_result_panel(result, output_path)
        artifacts = result.setdefault("artifacts", {})
        if isinstance(artifacts, dict):
            artifacts["result_panel_html"] = str(panel_path)
    print(json.dumps(result, ensure_ascii=False, indent=None if args.compact else 2))
    return 0


if __name__ == "__main__":
    _configure_streams()
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(json.dumps({
            "schema_version": "1.0",
            "product": "LocalShield",
            "decision": "REVIEW_REQUIRED",
            "effective_decision": "REVIEW_REQUIRED",
            "next_action": "manual_review",
            "error": {"code": "CLIENT_ERROR", "message": str(exc)},
        }, ensure_ascii=False))
        raise SystemExit(2)
