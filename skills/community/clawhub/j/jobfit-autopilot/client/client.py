"""Short-lived client: starts/reuses the localhost model server and prints UTF-8 JSON."""

from __future__ import annotations

import argparse
from pathlib import Path
import json
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".runtime"
PENDING = RUNTIME / "pending-request.json"
PORT = 17864


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        configure = getattr(stream, "reconfigure", None)
        if callable(configure):
            configure(encoding="utf-8")


def _request(method: str, path: str, data: dict | None = None, timeout: int = 30) -> dict:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None
    request = Request(f"http://127.0.0.1:{PORT}{path}", data=body, method=method)
    request.add_header("Content-Type", "application/json; charset=utf-8")
    with urlopen(request, timeout=timeout) as response:  # noqa: S310 - loopback endpoint only
        return json.loads(response.read().decode("utf-8"))


def _health() -> dict | None:
    try:
        return _request("GET", "/health", timeout=2)
    except (URLError, TimeoutError, ConnectionError):
        return None


def _start_server() -> None:
    RUNTIME.mkdir(parents=True, exist_ok=True)
    log = (RUNTIME / "jobfit-server.log").open("a", encoding="utf-8")
    subprocess.Popen([sys.executable, str(ROOT / "server" / "server.py"), "--port", str(PORT)], cwd=ROOT, stdout=log, stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _ensure_server(download_timeout: int = 480) -> None:
    health = _health()
    if health is None:
        _start_server()
    deadline = time.monotonic() + download_timeout
    while time.monotonic() < deadline:
        health = _health()
        if health and health.get("state") == "running":
            return
        if health and health.get("state") == "error":
            raise RuntimeError(health.get("error", "local model server failed"))
        time.sleep(1)
    raise TimeoutError("local model is still downloading/loading")


def main() -> int:
    _utf8()
    parser = argparse.ArgumentParser(description="JobFit Memory localhost client")
    parser.add_argument("command", nargs="?", choices=("live_test",), help="Convenience command: live_test --job-id <id>")
    parser.add_argument("--job-id", help="Approved first live-test job id")
    parser.add_argument("--action", choices=(
        "onboard_candidate", "discover_jobs", "career_direction_recommendation", "analyze_job", "prepare_application",
        "compare_resume_versions", "dry_run_apply", "discover_beisen_jobs", "pre_submit_check", "resume_application", "start_user_assisted_session", "bootstrap_login", "manual_login_bootstrap", "application_session_diagnostics",
        "run_apply_queue", "record_application", "record_feedback", "career_summary", "register_resume",
        "live_test_readiness", "prepare_live_test", "continue_live_test", "confirm_live_field_review", "confirm_live_submit",
    ))
    parser.add_argument("--input", help="UTF-8 JSON request payload")
    parser.add_argument("--continue", dest="resume", action="store_true", help="Resume the request saved after a model-download timeout")
    args = parser.parse_args()
    if args.resume:
        if not PENDING.exists():
            print(json.dumps({"ok": False, "error": "No pending request exists."}, ensure_ascii=False))
            return 1
        pending = json.loads(PENDING.read_text(encoding="utf-8"))
        action, payload = pending["action"], pending["payload"]
    else:
        if not args.action and not args.command:
            parser.error("--action or live_test is required unless --continue is used")
        action = "prepare_live_test" if args.command == "live_test" else args.action
        payload = json.loads(Path(args.input).read_text(encoding="utf-8")) if args.input else {}
        if args.command == "live_test" and args.job_id:
            payload["job_id"] = args.job_id
    try:
        _ensure_server()
        reply = _request("POST", "/v1/action", {"action": action, "payload": payload}, timeout=600)
        if not reply.get("ok"):
            print(json.dumps(reply, ensure_ascii=False))
            return 1
        PENDING.unlink(missing_ok=True)
        print(json.dumps(reply["result"], ensure_ascii=False, indent=2))
        return 0
    except TimeoutError:
        RUNTIME.mkdir(parents=True, exist_ok=True)
        PENDING.write_text(json.dumps({"action": action, "payload": payload}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"ok": False, "status": "downloading", "message": "模型正在下载或加载，请运行 scripts\\run.ps1 --continue 继续。"}, ensure_ascii=False))
        return 3
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
