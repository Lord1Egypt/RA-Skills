import json
import os
import socket
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class LocalShieldServerTests(unittest.TestCase):
    def test_http_server_reuses_warm_model(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["PYTHONUTF8"] = "1"
        token = "test-token-0123456789-0123456789-0123"
        environment["LOCALSHIELD_SERVER_TOKEN"] = token
        process = subprocess.Popen(
            [sys.executable, str(ROOT / "scripts" / "server.py"), "--host", "127.0.0.1", "--port", str(port), "--root", str(ROOT)],
            cwd=str(ROOT),
            env=environment,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        base_url = f"http://127.0.0.1:{port}"
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(
                        urllib.request.Request(base_url + "/health", headers={"X-LocalShield-Token": token}),
                        timeout=0.2,
                    ) as response:
                        if json.load(response).get("status") == "ok":
                            break
                except Exception:
                    time.sleep(0.05)
            else:
                self.fail("LocalShield server did not become healthy")

            with self.assertRaises(urllib.error.HTTPError) as unauthorized:
                urllib.request.urlopen(base_url + "/health", timeout=1)
            self.assertEqual(unauthorized.exception.code, 401)

            decisions = []
            for index in range(20):
                text = "公开产品介绍" if index % 2 == 0 else "联系人电话 13800138000"
                payload = {
                    "text": text,
                    "action": "send",
                    "destination": "external_partner",
                    "mode": "gate",
                    "policy": "workbuddy_contract_policy",
                    "generate_sanitized": False,
                    "device": "AUTO",
                }
                request = urllib.request.Request(
                    base_url + "/inspect",
                    data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                    headers={"Content-Type": "application/json; charset=utf-8", "X-LocalShield-Token": token},
                    method="POST",
                )
                with urllib.request.urlopen(request, timeout=5) as response:
                    decisions.append(json.load(response)["decision"])
            with urllib.request.urlopen(
                urllib.request.Request(base_url + "/health", headers={"X-LocalShield-Token": token}),
                timeout=1,
            ) as response:
                health = json.load(response)
            self.assertEqual(decisions.count("PASS"), 10)
            self.assertEqual(decisions.count("BLOCK"), 10)
            self.assertEqual(health["model_loads"], 1)
            self.assertEqual(health["requests"], 20)
            self.assertIsNone(process.poll())
        finally:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
