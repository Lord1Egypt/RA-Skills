import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from modelpilot_local import endpoint, local_ollama_model, request
from modelpilot_gate import evaluate, preflight
from modelpilot_benchmark import build_records


def evidence(profile="assistant", actual=True):
    p = ROOT / f"examples/workflow-evidence.{profile}.json"
    data = json.loads(p.read_text())
    if actual:
        data.pop("example_only")
    return data


CATALOG = {"models": [{"model": "demo:latest", "size": 1024, "digest": "a" * 64}]}
ON_WIRE = {"model": "demo:latest", "response": "Answer", "thinking": "not copied", "done": True}


class Gate(unittest.TestCase):
    def test_paired_profiles(self):
        for profile in ("assistant", "reader"):
            self.assertEqual(evaluate(evidence(profile))["decision"], "ready_for_manual_switch")

    def test_examples_are_not_real_acceptance_evidence(self):
        self.assertEqual(evaluate(evidence(actual=False))["decision"], "trial_only")

    def test_one_round_insufficient(self):
        d = evidence()
        d["rounds"].pop()
        self.assertEqual(evaluate(d)["decision"], "trial_only")

    def test_duplicate_session_rejected(self):
        d = evidence()
        d["rounds"][1]["session"] = d["rounds"][0]["session"]
        with self.assertRaises(ValueError):
            evaluate(d)

    def test_unknown_provenance_or_thinking_or_fallback(self):
        for key, value in (("provenance", "configuration"), ("thinking", None), ("cloud_fallback", None)):
            d = evidence()
            d["rounds"][0]["candidate"][key] = value
            self.assertEqual(evaluate(d)["decision"], "trial_only")

    def test_mismatch_blocks(self):
        for field, val in (("model", "wrong-id"), ("endpoint", "http://127.0.0.1:8"), ("engine", "ollama"),
                           ("thinking", "on"), ("cloud_fallback", True)):
            d = evidence()
            d["rounds"][0]["candidate"][field] = val
            self.assertEqual(evaluate(d)["decision"], "keep_baseline")

    def test_tool_not_just_claiming_use(self):
        d = evidence()
        d["rounds"][0]["candidate"]["checks"]["tool_round_trip"]["arguments"] = {"id": "wrong"}
        self.assertEqual(evaluate(d)["decision"], "keep_baseline")

    def test_reader_needs_both_sources_and_no_publication(self):
        for key, field, value in (("structured", "source_ids", ["fict-a"]),
                                  ("failure_stage", "published", 0),
                                  ("failure_stage", "stage", "write")):
            d = evidence("reader")
            d["rounds"][0]["candidate"]["checks"][key]["object"][field] = value
            self.assertEqual(evaluate(d)["decision"], "keep_baseline")

    def test_no_rollback_no_switch(self):
        d = evidence()
        d["rollback"]["restore_config_checked"] = False
        self.assertEqual(evaluate(d)["decision"], "trial_only")

    def test_outside_scope_no_switch(self):
        d = evidence()
        d["synthetic_only"] = False
        self.assertEqual(evaluate(d)["decision"], "trial_only")


class Local(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual(endpoint("http://localhost:11434"), ("127.0.0.1", 11434))
        self.assertEqual(endpoint("http://[::1]:8010/"), ("::1", 8010))
        for url in ("https://127.0.0.1:8010", "http://192.168.1.20:11434", "http://api.ollama.com:11434",
                    "http://127.0.0.1:11434/v1", "http://127.0.0.1:11434?#", "http://evil@127.0.0.1:11434",
                    "http://127.0.0.1", "http://127.0.0.1.evil.test:11434", "http://[::]:11434"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                endpoint(url)

    def test_unknown_and_cloud_models_fail_closed(self):
        with self.assertRaises(ValueError):
            local_ollama_model(CATALOG, "missing")
        with self.assertRaises(ValueError):
            local_ollama_model(CATALOG, "test:tag-cloud")
        for key, val in (("remote_host", "example.invalid"), ("remote_model", "cloud"), ("size", 0), ("digest", "")):
            bad = copy.deepcopy(CATALOG)
            bad["models"][0][key] = val
            with self.assertRaises(ValueError):
                local_ollama_model(bad, "demo")

    def test_not_loaded_is_not_served(self):
        with patch("modelpilot_gate.request", side_effect=[{"version": "fict"}, CATALOG, {"models": []}]):
            info = preflight("ollama", "http://localhost:11434", "demo")
        self.assertFalse(info["loaded"])
        self.assertIsNone(info["served_model"])
        self.assertEqual(info["thinking_observed"], "unknown")

    def test_omlx_uses_only_the_catalog(self):
        with patch.dict(os.environ, {"MODELPILOT_OMLX_TOKEN": "not-a-real-key"}), patch(
            "modelpilot_gate.request", return_value={"data": [{"id": "demo"}]}
        ) as req:
            ans = preflight("omlx", "http://127.0.0.1:8010", "demo")
        req.assert_called_once_with("http://127.0.0.1:8010", "/v1/models", token="not-a-real-key")
        self.assertFalse(ans["egress_verified"])
        self.assertNotIn("not-a-real-key", str(ans))

    def test_missing_cannot_reach_generation(self):
        p = [{"id": "p", "prompt": "fictional"}]
        with patch("modelpilot_benchmark.request", return_value=CATALOG) as req:
            rec = build_records(["missing"], p, 1, 2)
        self.assertFalse(rec[0]["success"])
        self.assertEqual([c.args[1] for c in req.call_args_list], ["/api/tags"])

    def test_preserve_think_flag_without_storing_thinking(self):
        p = [{"id": "p", "prompt": "fictional"}]
        with patch("modelpilot_benchmark.request", side_effect=[CATALOG, ON_WIRE]):
            rec = build_records(["demo"], p, 1, 2)
        self.assertTrue(rec[0]["think_leak"])
        self.assertEqual(rec[0]["output"], "Answer")
        self.assertNotIn("not copied", str(rec))


class Wire(unittest.TestCase):
    def test_loopback_cli_and_no_redirects(self):
        calls = []
        class Server(BaseHTTPRequestHandler):
            def do_GET(self):
                calls.append(self.path)
                if self.path == "/v1/models":
                    self.send_response(302)
                    self.send_header("Location", "http://127.0.0.1:1/should-not-be-visited")
                    self.end_headers()
                    return
                data = {"/api/version": {"version": "fixture"},
                        "/api/tags": CATALOG, "/api/ps": CATALOG}[self.path]
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())

            def do_POST(self):
                calls.append(self.path)
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path != "/api/generate" or body != {"model": "demo:latest", "prompt": "fictional", "stream": False}:
                    self.send_error(400)
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(ON_WIRE).encode())

            def log_message(self, *a):
                pass
        with ThreadingHTTPServer(("127.0.0.1", 0), Server) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}"
                proc = subprocess.run([sys.executable, str(ROOT / "scripts/modelpilot_gate.py"), "preflight",
                                       "--engine", "ollama", "--url", url, "--model", "demo"],
                                      env={**os.environ, "HTTP_PROXY":"http://127.0.0.1:1"},
                                      capture_output=True, text=True, timeout=8, check=True)
                self.assertTrue(json.loads(proc.stdout)["loaded"])
                with self.assertRaisesRegex(ValueError, "HTTP 302"):
                    request(url, "/v1/models")
                self.assertEqual(calls, ["/api/version", "/api/tags", "/api/ps", "/v1/models"])
                with tempfile.TemporaryDirectory() as tmp:
                    p, out, md = (Path(tmp) / name for name in ("p.json", "out.json", "report.md"))
                    p.write_text(json.dumps({"prompts": [{"id": "p", "prompt": "fictional"}]}))
                    subprocess.run([sys.executable, str(ROOT / "scripts/modelpilot_benchmark.py"), "--url", url,
                                    "--models", "demo", "--prompts", str(p), "--output", str(out)],
                                   check=True, capture_output=True, timeout=8)
                    records = json.loads(out.read_text())["records"]
                    self.assertEqual(calls.count("/api/generate"), 2)
                    self.assertTrue(all(row["success"] and row["think_leak"] for row in records))
                    subprocess.run([sys.executable, str(ROOT / "scripts/modelpilot_report.py"),
                                    "--input", str(out), "--output", str(md)], check=True,
                                   capture_output=True, timeout=8)
                    self.assertTrue(md.is_file())
            finally:
                server.shutdown()
                worker.join()


if __name__ == "__main__":
    unittest.main()
