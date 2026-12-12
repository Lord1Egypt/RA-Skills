"""Long-lived local OCR server for Local Doc Guardian."""

from __future__ import annotations

import logging
import os
import sys
import threading
import time
import traceback
from multiprocessing.connection import Listener
from pathlib import Path
from typing import Any

try:
    from .engine import GuardianError, OpenVinoOcr, scan_document
    from .protocol import ProtocolError, receive_message, send_message
except ImportError:
    from engine import GuardianError, OpenVinoOcr, scan_document
    from protocol import ProtocolError, receive_message, send_message


SKILL_NAME = "local-doc-guardian"
PIPE_ADDRESS = rf"\\.\pipe\{SKILL_NAME}"
AUTHKEY = b"local-doc-guardian-v1"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUNTIME_DIR = Path(
    os.environ.get("DOC_GUARDIAN_RUNTIME", PROJECT_ROOT / ".runtime")
).resolve()
LOG_DIR = RUNTIME_DIR / "logs"
OUTPUT_DIR = RUNTIME_DIR / "outputs"
DEFAULT_POLICY = PROJECT_ROOT / "config" / "policy.default.json"


def _configure_stream_encoding(stream: Any) -> None:
    reconfigure = getattr(stream, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")


_configure_stream_encoding(sys.stdout)
_configure_stream_encoding(sys.stderr)


def _configure_logging() -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"server-{time.strftime('%Y%m%d-%H%M%S')}.log"
    logging.basicConfig(
        filename=log_path,
        level=logging.INFO,
        encoding="utf-8",
        format="[%(asctime)s] [server pid=%(process)d] %(levelname)s %(message)s",
    )
    return logging.getLogger(SKILL_NAME)


LOGGER = _configure_logging()


class GuardianServer:
    def __init__(self) -> None:
        self.state = "starting"
        self.error = ""
        self.started_at = time.time()
        self.ocr: OpenVinoOcr | None = None
        self.shutdown_requested = False

    def init_async(self) -> None:
        threading.Thread(target=self._initialize, daemon=True).start()

    def _initialize(self) -> None:
        try:
            self.state = "loading"
            LOGGER.info("Initializing OpenVINO OCR")
            self.ocr = OpenVinoOcr()
            self.state = "running"
            LOGGER.info("OpenVINO OCR ready")
        except Exception:  # noqa: BLE001 - keep initialization details out of Agent responses.
            self.error = "OpenVINO OCR initialization failed"
            self.state = "error"
            LOGGER.error("Initialization failed\n%s", traceback.format_exc())

    def handle(self, message: Any) -> dict[str, Any]:
        if not isinstance(message, dict):
            return {"ok": False, "error": "请求格式无效"}
        operation = message.get("op")
        if operation == "status":
            return {
                "ok": True,
                "state": self.state,
                "pid": os.getpid(),
                "uptime_s": round(time.time() - self.started_at, 2),
                "error": self.error,
                "ocr": self.ocr.describe() if self.ocr is not None else None,
            }
        if operation == "shutdown":
            self.shutdown_requested = True
            return {"ok": True, "state": "shutting_down"}
        if operation != "scan":
            return {"ok": False, "error": "未知操作"}
        if self.state != "running" or self.ocr is None:
            return {"ok": False, "error": f"服务尚未就绪: {self.state}"}
        return self._scan(message)

    def _scan(self, message: dict[str, Any]) -> dict[str, Any]:
        input_path = message.get("input")
        if not isinstance(input_path, str) or not input_path.strip():
            return {"ok": False, "error": "缺少输入文件路径"}

        output_value = message.get("output_dir")
        if output_value is not None and (
            not isinstance(output_value, str) or not output_value.strip()
        ):
            return {"ok": False, "error": "输出目录路径无效"}
        output_dir = Path(output_value).expanduser() if output_value else OUTPUT_DIR
        policy_value = message.get("policy")
        if policy_value is not None and (
            not isinstance(policy_value, str) or not policy_value.strip()
        ):
            return {"ok": False, "error": "策略文件路径无效"}
        policy_path = (
            Path(policy_value).expanduser() if policy_value else DEFAULT_POLICY
        )
        redact = message.get("redact", False)
        if not isinstance(redact, bool):
            return {"ok": False, "error": "redact 必须是布尔值"}
        confidence_value = message.get("min_confidence", 0.55)
        if isinstance(confidence_value, bool) or not isinstance(
            confidence_value, (int, float)
        ):
            return {"ok": False, "error": "OCR 置信度必须是数字"}
        try:
            min_confidence = float(confidence_value)
            result = scan_document(
                input_path=input_path,
                output_dir=output_dir,
                policy_path=policy_path.resolve(strict=True),
                redact=redact,
                min_confidence=min_confidence,
                ocr=self.ocr,
            )
            LOGGER.info(
                "Scan completed type=%s findings=%s elapsed_ms=%s",
                Path(input_path).suffix.lower(),
                result["risk"]["total"],
                result["elapsed_ms"],
            )
            return result
        except GuardianError as exc:
            LOGGER.warning(
                "Scan rejected type=%s error_class=%s",
                Path(input_path).suffix.lower(),
                type(exc).__name__,
            )
            return {"ok": False, "error": str(exc)}
        except Exception:  # noqa: BLE001 - this is the final error-sanitization boundary.
            LOGGER.error("Unhandled scan error\n%s", traceback.format_exc())
            return {"ok": False, "error": "处理失败，请查看本地日志"}


def main() -> int:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    server = GuardianServer()
    server.init_async()
    LOGGER.info("Starting named-pipe listener")
    try:
        with Listener(PIPE_ADDRESS, family="AF_PIPE", authkey=AUTHKEY) as listener:
            while not server.shutdown_requested:
                try:
                    with listener.accept() as connection:
                        try:
                            request = receive_message(connection)
                            response = server.handle(request)
                            send_message(connection, response)
                        except ProtocolError as exc:
                            LOGGER.warning("Rejected invalid pipe message: %s", exc)
                except (EOFError, ConnectionError):
                    LOGGER.warning("Client disconnected before request completed")
    except OSError:
        LOGGER.error("Named-pipe listener failed\n%s", traceback.format_exc())
        return 2
    LOGGER.info("Server stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
