"""一键 Demo 编排 - 环境检查→模型就绪→样例处理→产物对比→Web UI。"""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
from typing import Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
sys.path.insert(0, os.path.dirname(__file__))


def _check_environment() -> list:
    issues = []
    if sys.version_info < (3, 10):
        issues.append(f"Python >= 3.10 required, got {sys.version_info}")
    for mod in ["fastapi", "pydantic", "soundfile", "numpy"]:
        try:
            __import__(mod)
        except ImportError:
            issues.append(f"Missing dependency: {mod}. Run: pip install -r requirements.txt")
    return issues


def _find_free_port(start: int = 8765) -> int:
    for port in range(start, start + 100):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return start


def _start_server(port: int) -> subprocess.Popen:
    env = os.environ.copy()
    env["SERVICE_PORT"] = str(port)
    cmd = [sys.executable, "scripts/server.py"]
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(3)
    return proc


def _submit_and_poll(file_path: str, port: int, timeout: int = 120) -> dict:
    import urllib.request
    import json

    base = f"http://127.0.0.1:{port}"
    data = json.dumps({"file_path": os.path.abspath(file_path), "output_format": "json"}).encode()
    req = urllib.request.Request(f"{base}/v1/minutes", data=data, headers={"Content-Type": "application/json"})
    resp = urllib.request.urlopen(req)
    task_info = json.loads(resp.read())
    task_id = task_info["task_id"]

    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            resp2 = urllib.request.urlopen(f"{base}/v1/minutes/{task_id}")
            result = json.loads(resp2.read())
            if result["status"] in ("success", "error"):
                return result
        except Exception:
            pass
        time.sleep(2)
    return {"status": "timeout", "task_id": task_id}


def main(no_web: bool = False, sample: Optional[str] = None, port: Optional[int] = None) -> int:
    print("=" * 60)
    print("  本地会议纪要智能提取 - 一键 Demo")
    print("=" * 60)

    issues = _check_environment()
    if issues:
        print("\n[ERROR] Environment issues:")
        for issue in issues:
            print(f"  - {issue}")
        print("\nPlease run: pip install -r requirements.txt")
        return 1

    samples = []
    sample_dir = os.path.join(os.path.dirname(__file__), "samples")
    if sample:
        samples = [sample]
    else:
        for f in sorted(os.listdir(sample_dir)):
            if f.endswith(".wav"):
                samples.append(os.path.join(sample_dir, f))

    if not samples:
        print("[ERROR] No sample audio found in demo/samples/")
        return 1

    print(f"\n[INFO] Found {len(samples)} sample(s): {samples}")

    port = port or _find_free_port()
    print(f"[INFO] Starting server on port {port}...")
    server_proc = _start_server(port)

    try:
        from compare_output import compare

        for sample_path in samples:
            sample_name = os.path.splitext(os.path.basename(sample_path))[0]
            print(f"\n[PROCESS] {sample_name}...")

            t0 = time.time()
            result = _submit_and_poll(sample_path, port)
            elapsed = time.time() - t0

            if result["status"] == "success":
                print(f"  [OK] Processed in {elapsed:.1f}s")

                expected_json = os.path.join(os.path.dirname(__file__), "expected_output", f"{sample_name}.json")
                if os.path.exists(expected_json):
                    output_dir = os.path.join("reports", "demo_output")
                    actual_json = os.path.join(output_dir, f"{sample_name}.json")
                    if os.path.exists(actual_json):
                        report = compare(actual_json, expected_json)
                        print(f"  [COMPARE] 议题数一致: {report.topic_count_match}")
                        print(f"  [COMPARE] 决议数一致: {report.decision_count_match}")
                        print(f"  [COMPARE] 待办数一致: {report.action_count_match}")
                        if report.differences:
                            print(f"  [DIFF] {report.differences}")
                    else:
                        print(f"  [SKIP] No actual output to compare")
                else:
                    print(f"  [SKIP] No expected output for {sample_name}")
            else:
                print(f"  [FAIL] Status: {result.get('status')}, error: {result.get('error', '')}")

        if not no_web:
            web_ui_path = os.path.join(os.path.dirname(__file__), "web_ui.html")
            print(f"\n[WEB UI] Open: file:///{os.path.abspath(web_ui_path)}")
            print("[INFO] Press Ctrl+C to stop the server...")
            try:
                server_proc.wait()
            except KeyboardInterrupt:
                print("\n[INFO] Shutting down...")
        else:
            print("\n[INFO] Demo complete (--no-web mode)")

    except KeyboardInterrupt:
        print("\n[INFO] Interrupted by user")
    finally:
        server_proc.terminate()
        try:
            server_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server_proc.kill()

    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="One-click Demo")
    parser.add_argument("--no-web", action="store_true", help="Skip Web UI")
    parser.add_argument("--sample", default=None, help="Specific sample file")
    parser.add_argument("--port", type=int, default=None, help="Server port")
    args = parser.parse_args()
    sys.exit(main(args.no_web, args.sample, args.port))