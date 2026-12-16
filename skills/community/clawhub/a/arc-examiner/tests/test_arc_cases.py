"""Tests for scripts/arc_cases.py against a local stub MCP endpoint.

The stub implements just enough of the streamable-HTTP MCP surface
(initialize, notifications/initialized, tools/call) to exercise the
client's request shapes, SSE parsing, exit-code mapping, and the
arc-side review gate. No test touches the network beyond localhost.
"""

from __future__ import annotations

import json
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import arc_cases  # noqa: E402

PIN = "2f055ee32c4c826e10b5b2a90a5f2b7ae4da9e028203992521614ad37b236770"

TOOL_ANSWERS = {
    "record_status": {
        "record": {"sha256": PIN, "entries": 269},
        "contributors": 109,
        "plain": {"coverage": 269},
    },
    "list_cases": {
        "cases": [{"id": "driftobserver-run-finished", "stage": "examination-of-results"}],
        "total": 1,
        "record": {"sha256": PIN},
    },
    "get_case": {
        "caseId": "driftobserver-run-finished",
        "found": True,
        "plain": {"title": "Unfinished file looks clean and complete"},
        "record": {"sha256": PIN},
    },
    "get_case_package": {
        "caseId": "driftobserver-run-finished",
        "found": True,
        "record": {"sha256": PIN},
        "digests": {"entry": "a" * 64, "package": "b" * 64},
    },
    "examine_published_case": {"found": True, "record": {"sha256": PIN}},
    "inspect_case_status": {"found": True, "stage": "examination-of-results"},
    "run_instrument": {"ran": False, "instrument": {"digest": "c" * 64}},
}


class StubHandler(BaseHTTPRequestHandler):
    requests: list[dict] = []
    use_sse = False
    redirect_mode: str | None = None  # None, "same", "cross", "302"

    def log_message(self, *args):  # silence test server logging
        pass

    def do_POST(self):
        if type(self).redirect_mode and self.path == "/mcp":
            mode = type(self).redirect_mode
            if mode == "same":
                location = "/mcp2"
                code = 308
            elif mode == "cross":
                location = "https://example.com/mcp"
                code = 308
            else:  # "302"
                location = "/mcp2"
                code = 302
            self.send_response(code)
            self.send_header("Location", location)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        type(self).requests.append(payload)
        method = payload.get("method")
        if method == "notifications/initialized":
            self.send_response(202)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if method == "initialize":
            result = {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "serverInfo": {"name": "stub", "version": "0"},
            }
        elif method == "tools/call":
            name = payload["params"]["name"]
            arguments = payload["params"].get("arguments", {})
            if arguments.get("case_id") == "no-such-case":
                answer = {"status": "not_found_at_pin", "record": {"sha256": PIN}}
            elif name == "run_instrument" and arguments.get("mode") == "arc-side":
                answer = {"ran": True, "result": {"outcome": "refused", "missingWitnesses": ["receipt"]}}
            else:
                answer = TOOL_ANSWERS[name]
            result = {
                "content": [{"type": "text", "text": json.dumps(answer)}],
                "structuredContent": answer,
                "isError": False,
            }
        else:
            result = {}
        body = json.dumps({"jsonrpc": "2.0", "id": payload.get("id"), "result": result})
        if type(self).use_sse:
            framed = f"event: message\ndata: {body}\n\n".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(framed)))
            self.end_headers()
            self.wfile.write(framed)
        else:
            encoded = body.encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Mcp-Session-Id", "stub-session")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)


class ArcCasesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), StubHandler)
        cls.endpoint = f"http://127.0.0.1:{cls.server.server_address[1]}/mcp"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        StubHandler.requests = []
        StubHandler.use_sse = False
        StubHandler.redirect_mode = None

    def run_cli(self, *argv):
        return arc_cases.main(["--endpoint", self.endpoint, *argv])

    def test_status_calls_record_status(self):
        self.assertEqual(self.run_cli("status"), 0)
        calls = [r for r in StubHandler.requests if r.get("method") == "tools/call"]
        self.assertEqual(calls[0]["params"]["name"], "record_status")
        self.assertEqual(calls[0]["params"]["arguments"], {})

    def test_list_passes_only_set_filters(self):
        self.assertEqual(self.run_cli("list", "--stage", "adoption", "--limit", "5"), 0)
        calls = [r for r in StubHandler.requests if r.get("method") == "tools/call"]
        self.assertEqual(
            calls[0]["params"]["arguments"], {"stage": "adoption", "limit": 5}
        )

    def test_get_missing_case_exits_2(self):
        self.assertEqual(self.run_cli("get", "no-such-case"), 2)

    def test_sse_framed_response_parses(self):
        StubHandler.use_sse = True
        self.assertEqual(self.run_cli("get", "driftobserver-run-finished"), 0)

    def test_run_local_sends_no_bundle(self):
        self.assertEqual(self.run_cli("run-local"), 0)
        calls = [r for r in StubHandler.requests if r.get("method") == "tools/call"]
        self.assertEqual(calls[0]["params"]["arguments"], {"mode": "local"})

    def test_arc_side_refuses_without_review_flag(self):
        bundle = Path(__file__).parent / "stub-bundle.json"
        bundle.write_text(json.dumps({"claim": "x"}), encoding="utf-8")
        try:
            self.assertEqual(self.run_cli("run-arc-side", str(bundle)), 1)
            calls = [r for r in StubHandler.requests if r.get("method") == "tools/call"]
            self.assertEqual(calls, [])
        finally:
            bundle.unlink(missing_ok=True)

    def test_arc_side_with_flag_sends_bundle_and_maps_refusal(self):
        bundle = Path(__file__).parent / "stub-bundle.json"
        bundle.write_text(json.dumps({"claim": "x"}), encoding="utf-8")
        try:
            code = self.run_cli("run-arc-side", str(bundle), "--i-reviewed-this-bundle")
            self.assertEqual(code, 2)
            calls = [r for r in StubHandler.requests if r.get("method") == "tools/call"]
            self.assertEqual(calls[0]["params"]["arguments"]["mode"], "arc-side")
            self.assertEqual(calls[0]["params"]["arguments"]["bundle"], {"claim": "x"})
        finally:
            bundle.unlink(missing_ok=True)

    def test_unreachable_endpoint_exits_1(self):
        code = arc_cases.main(["--endpoint", "http://127.0.0.1:9/mcp", "--timeout", "2", "status"])
        self.assertEqual(code, 1)

    def test_plain_http_off_loopback_refused(self):
        with self.assertRaises(arc_cases.McpError):
            arc_cases.validate_endpoint("http://example.com/mcp")
        code = arc_cases.main(["--endpoint", "http://example.com/mcp", "status"])
        self.assertEqual(code, 1)

    def test_https_and_loopback_http_accepted(self):
        self.assertEqual(
            arc_cases.validate_endpoint("https://arc-examination-mcp.fly.dev/mcp"),
            "https://arc-examination-mcp.fly.dev/mcp",
        )
        self.assertEqual(
            arc_cases.validate_endpoint("http://127.0.0.1:8123/mcp"),
            "http://127.0.0.1:8123/mcp",
        )

    def test_arc_side_announces_destination(self):
        import contextlib
        import io

        bundle = Path(__file__).parent / "stub-bundle.json"
        bundle.write_text(json.dumps({"claim": "x"}), encoding="utf-8")
        stderr = io.StringIO()
        try:
            with contextlib.redirect_stderr(stderr):
                code = self.run_cli("run-arc-side", str(bundle), "--i-reviewed-this-bundle")
            self.assertEqual(code, 2)
            self.assertIn("transmitting the reviewed bundle to", stderr.getvalue())
            self.assertIn(self.endpoint, stderr.getvalue())
        finally:
            bundle.unlink(missing_ok=True)

    def test_redirect_validation_rules(self):
        # HTTPS-to-HTTP downgrade off loopback is refused.
        with self.assertRaises(arc_cases.McpError):
            arc_cases.validate_redirect(
                "https://arc-examination-mcp.fly.dev/mcp",
                "http://arc-examination-mcp.fly.dev/mcp",
            )
        # Cross-origin redirects are refused even over HTTPS.
        with self.assertRaises(arc_cases.McpError):
            arc_cases.validate_redirect(
                "https://arc-examination-mcp.fly.dev/mcp",
                "https://example.com/mcp",
            )
        # Same-origin HTTPS hops are accepted.
        self.assertEqual(
            arc_cases.validate_redirect(
                "https://arc-examination-mcp.fly.dev/mcp",
                "https://arc-examination-mcp.fly.dev/mcp2",
            ),
            "https://arc-examination-mcp.fly.dev/mcp2",
        )

    def test_same_origin_308_redirect_followed(self):
        StubHandler.redirect_mode = "same"
        self.assertEqual(self.run_cli("status"), 0)

    def test_cross_origin_redirect_refused(self):
        StubHandler.redirect_mode = "cross"
        self.assertEqual(self.run_cli("status"), 1)

    def test_302_redirect_refused_for_post(self):
        StubHandler.redirect_mode = "302"
        self.assertEqual(self.run_cli("status"), 1)


if __name__ == "__main__":
    unittest.main()
