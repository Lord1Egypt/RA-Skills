"""Short-lived CLI client used by Agent hosts."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from multiprocessing.connection import Client
from pathlib import Path
from typing import Any

try:
    from .engine import SUPPORTED_EXTENSIONS, openvino_device_info, summarize_for_console
    from .protocol import ProtocolError, receive_message, send_message
except ImportError:
    from engine import SUPPORTED_EXTENSIONS, openvino_device_info, summarize_for_console
    from protocol import ProtocolError, receive_message, send_message


SKILL_NAME = "local-doc-guardian"
PIPE_ADDRESS = rf"\\.\pipe\{SKILL_NAME}"
AUTHKEY = b"local-doc-guardian-v1"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUNTIME_DIR = Path(
    os.environ.get("DOC_GUARDIAN_RUNTIME", PROJECT_ROOT / ".runtime")
).resolve()
LOG_DIR = RUNTIME_DIR / "logs"
PENDING_DIR = RUNTIME_DIR / "pending"
PENDING_PATH = PENDING_DIR / "request.json"
STARTUP_TIMEOUT = 120.0

CAPABILITIES: dict[str, Any] = {
    "schema_version": 1,
    "skill": SKILL_NAME,
    "display_name": "外发密盾",
    "local_only": True,
    "entrypoint": "scripts\\run.ps1",
    "operations": ["scan", "health", "shutdown", "capabilities", "devices"],
    "composable": True,
    "input_contract": {
        "operation": "scan",
        "input": "local file path",
        "redact": "boolean",
        "format": ["json", "text"],
    },
    "output_contract": {
        "required": ["risk.level", "risk.total", "findings", "processing", "input.sha256"],
        "optional": ["redacted_output", "redacted_sha256", "report_json", "report_markdown", "risk.recommended_action"],
        "safe_for_downstream": True,
    },
    "downstream_actions": ["approval", "archive", "summarize", "notify"],
    "supported_extensions": sorted(SUPPORTED_EXTENSIONS),
    "features": {
        "ocr": "PP-OCRv4 via OpenVINO",
        "device_policy": "AUTO with CPU fallback",
        "redaction": ["text", "image", "pdf"],
        "reports": ["json", "markdown"],
        "source_overwrite": False,
    },
}


def _configure_stream_encoding(stream: Any) -> None:
    reconfigure = getattr(stream, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")


def _format_device_info(info: dict[str, Any]) -> str:
    if not info.get("ok"):
        return f"设备探测失败: {info.get('error', '未知错误')}"
    devices = ", ".join(info.get("available_devices", [])) or "未发现"
    return "\n".join(
        [
            f"OpenVINO: {info.get('openvino_version', 'unknown')}",
            f"请求设备: {info.get('requested_device', 'AUTO')}",
            f"可用设备: {devices}",
            "本地处理: 是",
        ]
    )


_configure_stream_encoding(sys.stdout)
_configure_stream_encoding(sys.stderr)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="本地文档外发风险检查与脱敏")
    parser.add_argument("input", nargs="?", help="待检查的文件路径")
    parser.add_argument("--redact", action="store_true", help="生成脱敏副本")
    parser.add_argument(
        "--format", choices=("text", "json"), default="text", help="控制台输出格式"
    )
    parser.add_argument("--output-dir", help="报告与脱敏文件输出目录")
    parser.add_argument("--policy", help="组织自定义策略 JSON")
    parser.add_argument(
        "--min-confidence", type=float, default=0.55, help="OCR 最低置信度"
    )
    parser.add_argument(
        "--continue", dest="resume", action="store_true", help="恢复首次初始化请求"
    )
    parser.add_argument("--health", action="store_true", help="查看本地服务状态")
    parser.add_argument("--shutdown", action="store_true", help="关闭本地服务")
    parser.add_argument(
        "--capabilities", action="store_true", help="输出 Skill 能力清单"
    )
    parser.add_argument(
        "--devices", action="store_true", help="探测当前 OpenVINO 可用设备"
    )
    return parser.parse_args(argv)


def _send(payload: dict[str, Any]) -> dict[str, Any]:
    with Client(PIPE_ADDRESS, family="AF_PIPE", authkey=AUTHKEY) as connection:
        try:
            send_message(connection, payload)
            return receive_message(connection)
        except ProtocolError as exc:
            raise ConnectionError("服务返回格式无效") from exc


def _try_status() -> dict[str, Any] | None:
    try:
        return _send({"op": "status"})
    except (OSError, EOFError, ConnectionError):
        return None


def _start_server() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"server-bootstrap-{time.strftime('%Y%m%d-%H%M%S')}.log"
    creation_flags = 0
    if os.name == "nt":
        creation_flags = subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS
    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    with log_path.open("a", encoding="utf-8") as log_file:
        subprocess.Popen(
            [sys.executable, str(Path(__file__).with_name("server.py"))],
            cwd=str(PROJECT_ROOT),
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=log_file,
            creationflags=creation_flags,
            close_fds=True,
        )


def _ensure_server() -> dict[str, Any]:
    status = _try_status()
    if status is None:
        _start_server()
    deadline = time.monotonic() + STARTUP_TIMEOUT
    while time.monotonic() < deadline:
        status = _try_status()
        if status:
            state = status.get("state")
            if state == "running":
                return status
            if state == "error":
                raise RuntimeError(status.get("error") or "本地服务初始化失败")
        time.sleep(0.5)
    raise TimeoutError("本地服务启动超时")


def _request_from_args(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "op": "scan",
        "input": args.input,
        "redact": args.redact,
        "output_dir": args.output_dir,
        "policy": args.policy,
        "min_confidence": args.min_confidence,
        "format": args.format,
    }


def _save_pending(payload: dict[str, Any]) -> None:
    PENDING_DIR.mkdir(parents=True, exist_ok=True)
    PENDING_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _load_pending() -> dict[str, Any]:
    if not PENDING_PATH.is_file():
        raise ValueError("没有可恢复的请求")
    try:
        payload = json.loads(PENDING_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("恢复请求文件无效") from exc
    if not isinstance(payload, dict) or payload.get("op") != "scan":
        raise ValueError("恢复请求格式无效")
    return payload


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    if args.capabilities:
        print(
            json.dumps(CAPABILITIES, ensure_ascii=False, indent=2)
            if args.format == "json"
            else "外发密盾: 本地文档风险检查与脱敏\n"
            "输入: PDF、图片、TXT、Markdown、CSV、JSON、日志\n"
            "能力: 本地 OpenVINO OCR、风险报告、文本/图片/PDF 脱敏\n"
            "设备: AUTO（不可用时回退 CPU）"
        )
        return 0
    if args.devices:
        info = openvino_device_info()
        print(
            json.dumps(info, ensure_ascii=False, indent=2)
            if args.format == "json"
            else _format_device_info(info)
        )
        return 0 if info.get("ok") else 1
    if args.health:
        status = _try_status()
        if not status:
            print("本地服务: 未运行")
            return 2
        print(
            json.dumps(status, ensure_ascii=False)
            if args.format == "json"
            else f"本地服务: {status.get('state')}"
        )
        return 0
    if args.shutdown:
        status = _try_status()
        if not status:
            print("本地服务: 未运行")
            return 0
        response = _send({"op": "shutdown"})
        print(
            json.dumps(response, ensure_ascii=False)
            if args.format == "json"
            else "本地服务已关闭"
        )
        return 0

    try:
        payload = _load_pending() if args.resume else _request_from_args(args)
    except ValueError as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    if not payload.get("input"):
        print("错误: 请提供待检查文件路径", file=sys.stderr)
        return 1

    try:
        _ensure_server()
    except TimeoutError:
        _save_pending(payload)
        print(
            "模型仍在初始化，请稍后运行 'scripts\\run.ps1 --continue' 继续",
            file=sys.stderr,
        )
        return 3
    except (OSError, RuntimeError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 2

    try:
        response = _send(payload)
    except (OSError, EOFError, ConnectionError):
        print("错误: 无法与本地服务通信", file=sys.stderr)
        return 2
    if not response.get("ok"):
        print(f"错误: {response.get('error', '处理失败')}", file=sys.stderr)
        return 1
    if PENDING_PATH.exists():
        PENDING_PATH.unlink()
    output_format = payload.get("format", args.format)
    if output_format == "json":
        print(json.dumps(response, ensure_ascii=False, indent=2))
    else:
        print(summarize_for_console(response))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
