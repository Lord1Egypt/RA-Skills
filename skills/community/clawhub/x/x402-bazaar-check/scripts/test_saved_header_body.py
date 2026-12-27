#!/usr/bin/env python3
"""Offline header/body comparison for x402 Bazaar declarations."""

from __future__ import annotations

import base64
import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ACTION = Path(__file__).resolve().parent
SECRET_URL = "https://seller.example/private-route"
SECRET_ID = "offer-secret-id"
DRAFT = "https://json-schema.org/draft/2020-12/schema"


def load_checker():
    spec = importlib.util.spec_from_file_location("x402_bazaar_check", ACTION / "x402_bazaar_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = load_checker()


def bazaar_block(method="GET"):
    return {
        "info": {
            "input": {"type": "http", "method": method, "queryParams": {"city": "Paris"}},
            "output": {"type": "json", "example": {"city": "Paris"}},
        },
        "schema": {
            "$schema": DRAFT,
            "type": "object",
            "properties": {"input": {"type": "object"}, "output": {"type": "object"}},
            "required": ["input"],
        },
    }


def document(with_bazaar=True, method="GET"):
    payload = {
        "x402Version": 2,
        "error": "Payment required",
        "resource": {"url": SECRET_URL, "description": "Example resource"},
        "accepts": [{
            "scheme": "exact",
            "network": "eip155:8453",
            "amount": "1000",
            "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
            "payTo": "0x1111111111111111111111111111111111111111",
            "maxTimeoutSeconds": 60,
            "extra": {"id": SECRET_ID},
        }],
    }
    if with_bazaar:
        payload["extensions"] = {"bazaar": bazaar_block(method)}
    return payload


def encode_header(doc):
    raw = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(raw).decode("ascii")


def write_pair(directory, header_doc, body_doc=None, header_text=None):
    header_path = Path(directory) / "payment-required.b64"
    header_path.write_text(header_text if header_text is not None else encode_header(header_doc), encoding="utf-8")
    body_path = None
    if body_doc is not None:
        body_path = Path(directory) / "payment-required.json"
        if isinstance(body_doc, (bytes, str)):
            data = body_doc if isinstance(body_doc, str) else body_doc.decode("utf-8")
            body_path.write_text(data, encoding="utf-8")
        else:
            body_path.write_text(json.dumps(body_doc), encoding="utf-8")
    return header_path, body_path


def run_cli(args, env=None):
    stdout = io.StringIO()
    stderr = io.StringIO()
    patched = mock.patch.dict(os.environ, env or {}, clear=False)
    with patched, redirect_stdout(stdout), redirect_stderr(stderr):
        code = MOD.main(args)
    return code, stdout.getvalue(), stderr.getvalue()


def assert_private(test, *texts):
    blob = "\n".join(texts)
    test.assertNotIn(SECRET_URL, blob)
    test.assertNotIn(SECRET_ID, blob)
    test.assertNotIn("0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", blob)
    test.assertNotIn("/tmp/", blob)
    test.assertNotIn("paid", blob)
    test.assertNotIn("settled", blob)


class SavedCompareTests(unittest.TestCase):
    def test_before_body_only_then_after_matching(self):
        with tempfile.TemporaryDirectory() as directory:
            header_path, body_path = write_pair(directory, document(False), document(True))
            code, stdout, stderr = run_cli(["--saved-header", str(header_path), "--saved-body", str(body_path), "--json"])
            self.assertEqual(code, 1, stderr + stdout)
            report = json.loads(stdout)
            self.assertEqual(report["decision"], "body_only")
            self.assertFalse(report["ok"])
            self.assertFalse(report["network"])
            self.assertIn("PAYMENT-REQUIRED", report["nextStep"])
            assert_private(self, stdout, stderr)

            header_path, body_path = write_pair(directory, document(True), document(True))
            code, stdout, stderr = run_cli(["--saved-header", str(header_path), "--saved-body", str(body_path)])
            self.assertEqual(code, 0, stderr + stdout)
            self.assertIn("decision=matching", stdout)
            self.assertNotIn("next:", stdout)
            assert_private(self, stdout, stderr)

    def test_missing_extension_no_mirror_and_differing(self):
        with tempfile.TemporaryDirectory() as directory:
            header_path, _ = write_pair(directory, document(False))
            code, stdout, stderr = run_cli(["--saved-header", str(header_path), "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(stdout)["decision"], "missing_extension")
            assert_private(self, stdout, stderr)

            header_path, body_path = write_pair(directory, document(True), document(False))
            code, stdout, stderr = run_cli(["--saved-header", str(header_path), "--saved-body", str(body_path), "--json"])
            self.assertEqual(code, 0, stdout)
            self.assertEqual(json.loads(stdout)["decision"], "no_mirror")

            header_path, body_path = write_pair(directory, document(True), document(True, method="POST"))
            code, stdout, _stderr = run_cli(["--saved-header", str(header_path), "--saved-body", str(body_path), "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(stdout)["decision"], "differing")

    def test_type_and_malformed_bazaar_are_not_clean(self):
        header = document(True)
        body = document(True)
        body["extensions"]["bazaar"]["info"]["output"]["example"]["ok"] = 1
        header["extensions"]["bazaar"]["info"]["output"]["example"]["ok"] = True
        with tempfile.TemporaryDirectory() as directory:
            header_path, body_path = write_pair(directory, header, body)
            code, stdout, _stderr = run_cli(["--saved-header", str(header_path), "--saved-body", str(body_path), "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(stdout)["decision"], "differing")

            for bad in (None, "yes", ["bazaar"]):
                payload = document(False)
                payload["extensions"] = {"bazaar": bad}
                header_path, body_path = write_pair(directory, document(True), payload)
                code, stdout, stderr = run_cli(["--saved-header", str(header_path), "--saved-body", str(body_path), "--json"])
                self.assertEqual(code, 1, stdout + stderr)
                self.assertEqual(json.loads(stdout)["decision"], "malformed")
                self.assertNotEqual(json.loads(stdout)["decision"], "no_mirror")

            payload = document(False)
            payload["extensions"] = None
            header_path, body_path = write_pair(directory, document(True), payload)
            code, stdout, _stderr = run_cli(["--saved-header", str(header_path), "--saved-body", str(body_path), "--json"])
            self.assertEqual(json.loads(stdout)["decision"], "malformed")

            header_path, _ = write_pair(directory, {**document(False), "extensions": {"bazaar": "x"}})
            code, stdout, _stderr = run_cli(["--saved-header", str(header_path), "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(stdout)["decision"], "malformed")

    def test_missing_header_file_value_and_wrong_version(self):
        with tempfile.TemporaryDirectory() as directory:
            header_path, body_path = write_pair(directory, document(False), document(True), header_text="")
            code, stdout, stderr = run_cli(["--saved-header", str(header_path), "--saved-body", str(body_path), "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(stdout)["decision"], "missing_header")
            assert_private(self, stdout, stderr)

            bad = document(True)
            bad["x402Version"] = 1
            header_path, _ = write_pair(directory, bad)
            code, stdout, _stderr = run_cli(["--saved-header", str(header_path), "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(stdout)["decision"], "wrong_version")

    def test_strict_json_base64_and_depth(self):
        with tempfile.TemporaryDirectory() as directory:
            header_path, _ = write_pair(directory, document(True), header_text="{not-base64")
            code, stdout, stderr = run_cli(["--saved-header", str(header_path)])
            self.assertEqual(code, 2)
            self.assertEqual(stdout, "")
            self.assertIn("standard base64", stderr)
            self.assertNotIn("{not-base64", stderr)

            encoded = encode_header(document(True))
            header_path.write_text(encoded[:12] + "\n" + encoded[12:], encoding="utf-8")
            code, stdout, stderr = run_cli(["--saved-header", str(header_path)])
            self.assertEqual(code, 2)

            header_path.write_text(encoded.rstrip("="), encoding="utf-8")
            self.assertEqual(run_cli(["--saved-header", str(header_path)])[0], 2)

            raw = json.dumps(document(True), separators=(",", ":")).encode()
            urlsafe = base64.urlsafe_b64encode(raw + b"\xff").decode("ascii")
            if "-" in urlsafe or "_" in urlsafe:
                header_path.write_text(urlsafe, encoding="utf-8")
                self.assertEqual(run_cli(["--saved-header", str(header_path)])[0], 2)

            duplicate = '{"x402Version":2,"x402Version":2,"resource":{"url":"%s"}}' % SECRET_URL
            header_path.write_text(base64.b64encode(duplicate.encode()).decode(), encoding="utf-8")
            code, stdout, stderr = run_cli(["--saved-header", str(header_path), "--json"])
            self.assertEqual(code, 2)
            self.assertEqual(stdout, "")
            assert_private(self, stdout, stderr)

            header_path.write_text(base64.b64encode(b'{"x402Version":2,"n":NaN}').decode(), encoding="utf-8")
            self.assertEqual(run_cli(["--saved-header", str(header_path)])[0], 2)
            header_path.write_text(base64.b64encode(b'{"x402Version":2,"n":1e999}').decode(), encoding="utf-8")
            self.assertEqual(run_cli(["--saved-header", str(header_path)])[0], 2)

            nest = {"x402Version": 2}
            cursor = nest
            for _ in range(80):
                cursor["n"] = {}
                cursor = cursor["n"]
            header_path, _ = write_pair(directory, nest)
            self.assertEqual(run_cli(["--saved-header", str(header_path)])[0], 2)

            header_path, body_path = write_pair(directory, document(True), '{"x402Version":2,"x402Version":2}')
            code, stdout, stderr = run_cli(["--saved-header", str(header_path), "--saved-body", str(body_path)])
            self.assertEqual(code, 2)
            self.assertIn("JSON object", stderr)

    def test_saved_values_compare_with_json_numeric_precision(self):
        with tempfile.TemporaryDirectory() as directory:
            for value, decision in (("1.00", "matching"), ("1.0000000000000001", "differing")):
                header = {"x402Version": 2, "extensions": {"bazaar": {"value": 1}}}
                body = '{"x402Version":2,"extensions":{"bazaar":{"value":%s}}}' % value
                a, b = write_pair(directory, header, body)
                code, result, _ = run_cli(["--saved-header", str(a), "--saved-body", str(b), "--json"])
                self.assertEqual(code, int(decision != "matching"))
                self.assertEqual(json.loads(result)["decision"], decision)

    def test_empty_mixed_and_body_only_never_probe(self):
        with tempfile.TemporaryDirectory() as directory:
            header_path, body_path = write_pair(directory, document(True), document(True))
            output = Path(directory) / "out.json"
            marker = Path(directory) / "evidence.txt"
            marker.write_text("keep", encoding="utf-8")
            cases = [
                ["--saved-header", str(header_path), "--urls", "https://example.com/resource"],
                ["--saved-header", "", "--urls", "https://example.com/resource"],
                ["--saved-header", "", "--from-env"],
                ["--saved-header", "", "--urls", ""],
                ["--saved-header", str(header_path), "--from-env"],
                ["--saved-header", str(header_path), "--allow-loopback"],
                ["--saved-header", str(header_path), "--output", str(output)],
                ["--saved-header", str(header_path), "--output", ""],
                ["--saved-header", str(header_path), "--targets", ""],
                ["--saved-header", str(header_path), "--summary", ""],
                ["--saved-body", str(body_path)],
                ["--saved-body", ""],
                ["--saved-header", ""],
                ["--saved-header", str(Path(directory) / "missing.b64")],
            ]
            env = {"INPUT_URLS": "https://example.com/resource"}
            with mock.patch("socket.getaddrinfo", side_effect=AssertionError("dns")), mock.patch(
                "socket.socket", side_effect=AssertionError("socket")
            ), mock.patch.object(MOD.http_client.HTTPConnection, "request", side_effect=AssertionError("http")), mock.patch.object(
                MOD.http_client.HTTPSConnection, "request", side_effect=AssertionError("https")
            ):
                for args in cases:
                    code, stdout, stderr = run_cli(args, env=env)
                    self.assertEqual(code, 2, args)
                    self.assertEqual(stdout, "")
                    self.assertFalse(output.exists())
                    self.assertEqual(marker.read_text(encoding="utf-8"), "keep")
                    self.assertNotIn(str(header_path), stderr)
                    self.assertNotIn(str(header_path), stdout)
                    self.assertNotIn("example.com", stderr)
                    self.assertNotIn("GET", stdout)

    def test_offline_mode_makes_no_network_calls(self):
        with tempfile.TemporaryDirectory() as directory:
            header_path, body_path = write_pair(directory, document(True), document(True))
            with mock.patch("socket.getaddrinfo", side_effect=AssertionError("dns")), mock.patch(
                "socket.create_connection", side_effect=AssertionError("connect")
            ), mock.patch.object(MOD.http_client.HTTPConnection, "request", side_effect=AssertionError("http")), mock.patch.object(
                MOD.http_client.HTTPSConnection, "request", side_effect=AssertionError("https")
            ):
                code, stdout, stderr = run_cli(["--saved-header", str(header_path), "--saved-body", str(body_path), "--json"])
            self.assertEqual(code, 0, stderr + stdout)
            self.assertEqual(json.loads(stdout)["decision"], "matching")

    def test_live_decoder_still_accepts_compat_modes(self):
        document_ok = {"x402Version": 2, "resource": {"url": "https://example.com/resource"}}
        raw = json.dumps(document_ok, separators=(",", ":"))
        self.assertEqual(MOD.decode_payment_required(raw), document_ok)
        encoded = base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")
        self.assertEqual(MOD.decode_payment_required(encoded), document_ok)


def run_demo():
    with tempfile.TemporaryDirectory() as directory:
        before_header, before_body = write_pair(directory, document(False), document(True))
        print("before:")
        before = MOD.main(["--saved-header", str(before_header), "--saved-body", str(before_body)])
        after_header, after_body = write_pair(directory, document(True), document(True))
        print("after:")
        after = MOD.main(["--saved-header", str(after_header), "--saved-body", str(after_body)])
    return 0 if before == 1 and after == 0 else 1


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    demo = run_demo()
    raise SystemExit(0 if demo == 0 and result.wasSuccessful() else 1)
