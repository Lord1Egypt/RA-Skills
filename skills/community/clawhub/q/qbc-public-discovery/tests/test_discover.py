# SPDX-License-Identifier: MIT-0
# Copyright ©2026 QUE BOLA COIN LLC.
"""Local synthetic transport tests; no external requests."""
import importlib.util
import multiprocessing
import pathlib
import sys
import time
import unittest

SOURCE = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "discover.py"
spec = importlib.util.spec_from_file_location("discover", SOURCE)
discover = importlib.util.module_from_spec(spec)
sys.modules["discover"] = discover
spec.loader.exec_module(discover)


def sleeping_worker(_name, sender):
    time.sleep(30)
    sender.close()


class Response:
    def __init__(self, body=b"<title>Example</title>", status=200, headers=None):
        self.body, self.status, self.headers = body, status, headers or {"Content-Type": "text/html"}

    def getheader(self, key, default=None):
        return self.headers.get(key, default)

    def read(self, limit):
        chunk, self.body = self.body[:limit], self.body[limit:]
        return chunk


class Tests(unittest.TestCase):
    def transport(self, response):
        calls = []
        class Connection:
            def __init__(self, host, port, **_kwargs):
                self.host, self.port = host, port
            def request(self, method, path, headers):
                calls.append((self.host, self.port, method, path, headers))
            def getresponse(self):
                return response
            def close(self):
                pass
        return Connection, calls

    def test_allowlist_and_count(self):
        for names in [["https://example.com"], ["memory-vault"] * 2, list(discover.RESOURCES) + ["other"], []]:
            with self.assertRaises(ValueError):
                discover.validate_resources(names)

    def test_exact_get_without_credentials(self):
        factory, calls = self.transport(Response())
        result = discover.fetch_once("memory-vault", factory)
        self.assertEqual(calls[0][:4], ("www.quebolacoin.com", 443, "GET", "/en/memory-vault"))
        self.assertNotIn("Authorization", calls[0][4])
        self.assertNotIn("Cookie", calls[0][4])
        self.assertEqual(result["outcome"], "read-only-observed")
        self.assertEqual(result["title"], "Example")
        self.assertFalse(result["permission_inferred"])

    def test_redirect_never_followed(self):
        factory, calls = self.transport(Response(status=302, headers={"Location": "https://evil.invalid/private"}))
        self.assertEqual(discover.fetch_once("pizarra", factory)["outcome"], "redirect-not-followed")
        self.assertEqual(len(calls), 1)

    def test_body_cap_never_claims_complete_hash(self):
        factory, _ = self.transport(Response(b"x" * (discover.MAX_BYTES + 1)))
        result = discover.fetch_once("pizarra", factory)
        self.assertEqual(result["outcome"], "body-limit")
        self.assertFalse(result["body_complete"])
        self.assertIsNone(result["body_sha256"])

    def test_large_or_compressed_body_is_not_read(self):
        for headers in [{"Content-Length": str(discover.MAX_BYTES + 1)}, {"Content-Encoding": "gzip"}]:
            factory, _ = self.transport(Response(headers=headers))
            self.assertIsNone(discover.fetch_once("network-models", factory)["body_sha256"])

    def test_truncated_declared_body_does_not_claim_complete_hash(self):
        factory, _ = self.transport(Response(b"x", headers={"Content-Length": "10"}))
        result = discover.fetch_once("pizarra", factory)
        self.assertEqual(result["outcome"], "incomplete-declared-body")
        self.assertFalse(result["body_complete"])
        self.assertIsNone(result["body_sha256"])

    def test_slow_child_is_terminated_and_joined_without_network(self):
        before = {p.pid for p in multiprocessing.active_children()}
        start = time.monotonic()
        result = discover.run_bounded("memory-vault", timeout=0.05, worker=sleeping_worker)
        self.assertEqual(result["outcome"], "unverified-timeout")
        self.assertLess(time.monotonic() - start, 2)
        self.assertEqual({p.pid for p in multiprocessing.active_children()}, before)


if __name__ == "__main__":
    unittest.main()
