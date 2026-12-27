#!/usr/bin/env python3
"""Unit tests for deai_client.py against a local mock HTTP server matching ExternalDeAiController."""

import json
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import deai_client  # noqa: E402


class MockExternalDeAiHandler(BaseHTTPRequestHandler):
    poll_counts = {}

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _auth_ok(self):
        auth = self.headers.get("Authorization", "")
        return auth == "Bearer ml_sk_test_valid"

    def do_GET(self):
        if not self._auth_ok():
            return self._send(401, {"success": False, "code": "INVALID_API_KEY", "message": "Invalid key"})
        if self.path == "/account":
            return self._send(
                200,
                {
                    "success": True,
                    "data": {
                        "userId": "u1",
                        "username": "tester",
                        "apiKeyId": "k1",
                        "scopes": ["deai:read", "deai:write"],
                        "availableCredits": 1000.0,
                        "pricing": {"currency": "credits", "creditPer1k": 40, "minCredits": 25, "maxInputChars": 100000},
                    },
                },
            )
        if self.path.startswith("/de-ai/jobs/job-123"):
            full = "full=true" in self.path
            n = self.poll_counts.get("job-123", 0) + 1
            self.poll_counts["job-123"] = n
            status = "running" if (not full and n == 1) else "succeeded"
            data = {
                "id": "job-123",
                "plan": "api",
                "status": status,
                "inputChars": 64,
                "outputChars": 66,
                "billing": {"enabled": True, "currency": "credits", "quotedCredits": 25, "actualCredits": 25, "state": "settled"},
                "progress": {"done": 1 if status == "succeeded" else 0, "total": 1},
            }
            if full:
                data["output"] = "“第七天账上余额 42850 元。”他放下杯子，没再往深处想，径直推开门走了出去。屋里静悄悄的，只有窗外风吹过院墙的声音。"
            return self._send(200, {"success": True, "data": data})
        if self.path.startswith("/de-ai/jobs?"):
            return self._send(200, {"success": True, "data": [{"id": "job-123", "status": "succeeded"}]})
        return self._send(404, {"success": False, "code": "not_found", "message": "not found"})

    def do_POST(self):
        if not self._auth_ok():
            return self._send(401, {"success": False, "code": "INVALID_API_KEY", "message": "Invalid key"})
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

        if self.path == "/de-ai/quote":
            chars = payload.get("chars") or len((payload.get("text") or "").replace(" ", ""))
            quoted = max(25, round((chars / 1000.0) * 40, 2))
            return self._send(
                200,
                {
                    "success": True,
                    "data": {
                        "enabled": True,
                        "currency": "credits",
                        "chars": chars,
                        "quotedCredits": quoted,
                        "creditPer1k": 40,
                        "minCredits": 25,
                        "availableCredits": 1000.0,
                        "affordable": 1000.0 >= quoted,
                    },
                },
            )
        if self.path == "/de-ai/jobs":
            text = payload.get("text", "")
            if text.isascii():
                return self._send(422, {"success": False, "code": "language_unsupported", "message": "Chinese only"})
            idem = self.headers.get("Idempotency-Key")
            if idem == "replay-key":
                return self._send(
                    200,
                    {
                        "success": True,
                        "data": {
                            "id": "job-123",
                            "status": "succeeded",
                            "replayed": True,
                            "output": "“第七天账上余额 42850 元。”他推门离开。",
                        },
                    },
                )
            return self._send(202, {"success": True, "data": {"id": "job-123", "status": "queued", "queuePosition": 1}})
        return self._send(404, {"success": False, "code": "not_found", "message": "not found"})


class TestDeAiClient(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), MockExternalDeAiHandler)
        cls.port = cls.srv.server_address[1]
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        MockExternalDeAiHandler.poll_counts.clear()
        self.base = f"http://127.0.0.1:{self.port}"
        self.cli = deai_client.MaliangDeAiClient(api_key="ml_sk_test_valid", base_url=self.base)

    def test_account_and_quote(self):
        acc = self.cli.account()
        self.assertEqual(acc["availableCredits"], 1000.0)
        q = self.cli.quote(chars=3000)
        self.assertEqual(q["quotedCredits"], 120.0)
        self.assertTrue(q["affordable"])

    def test_rewrite_poll_and_fact_verify(self):
        sample = (
            "“第七天账上余额 42850 元。”他猛地往后退了半步，右手食指死死扣住桌面底下那块木板，"
            "指节发白，顺着袖口贴着墙壁外头停住。屋里头半点声音也没有。"
        )
        res = self.cli.rewrite_and_wait(sample, poll_interval=0.05, verify_facts=True)
        self.assertEqual(res["job"]["status"], "succeeded")
        self.assertTrue(res["fact_audit"]["fact_pass"])
        self.assertTrue(res["fact_audit"]["checks"]["digit_exact"])
        self.assertLess(res["fact_audit"]["style_delta"]["score_after"], res["fact_audit"]["style_delta"]["score_before"])

    def test_spend_guard_blocks_without_confirm(self):
        big_text = "这是一段测试中文正文用来触发消费保护阈值。" * 400
        with self.assertRaises(deai_client.MaliangApiError) as ctx:
            self.cli.rewrite_and_wait(big_text, max_credits_guard=100.0, auto_confirm=False)
        self.assertEqual(ctx.exception.code, "CONFIRMATION_REQUIRED")

    def test_idempotent_replay_skips_poll(self):
        sample = "“第七天账上余额 42850 元。”他缓缓起身，推开了厚重的木门，向外走去，没有回头。"
        res = self.cli.rewrite_and_wait(sample, idempotency_key="replay-key", verify_facts=False)
        self.assertTrue(res["replayed"])
        self.assertEqual(res["job"]["status"], "succeeded")

    def test_english_returns_422(self):
        with self.assertRaises(deai_client.MaliangApiError) as ctx:
            self.cli.submit_job("This is purely English text with more than thirty characters.")
        self.assertEqual(ctx.exception.status, 422)
        self.assertEqual(ctx.exception.code, "language_unsupported")

    def test_missing_key_error(self):
        no_key = deai_client.MaliangDeAiClient(api_key="", base_url=self.base)
        with self.assertRaises(deai_client.MaliangApiError) as ctx:
            no_key.account()
        self.assertEqual(ctx.exception.code, "MISSING_API_KEY")


if __name__ == "__main__":
    unittest.main()
