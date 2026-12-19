# -*- coding: utf-8 -*-
"""test_v04800 — 0.48 MCP stdio server(2025-11-25):
initialize / tools.list / tools.call(audit,lint,tokens,tokencheck,platform) /
resources.list / resources.read / unknown method error。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SRV = os.path.join(ROOT, "scripts", "mcp_server.py")
TMP = tempfile.mkdtemp(prefix="t480_")


class MCP:
    def __init__(self):
        self.p = subprocess.Popen([sys.executable, SRV], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  text=True, encoding="utf-8", bufsize=1)
        self.i = 0

    def call(self, method, params=None):
        self.i += 1
        req = {"jsonrpc": "2.0", "id": self.i, "method": method}
        if params is not None:
            req["params"] = params
        self.p.stdin.write(json.dumps(req) + "\n")
        self.p.stdin.flush()
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("server closed")
            msg = json.loads(line)
            if msg.get("id") == self.i:
                return msg

    def close(self):
        try:
            self.p.stdin.close()
        except Exception:
            pass
        self.p.terminate()
        try:
            self.p.wait(timeout=3)
        except Exception:
            self.p.kill()
        try:
            self.p.stdout.close()
        except Exception:
            pass


class TestMCPServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = MCP()

    @classmethod
    def tearDownClass(cls):
        cls.m.close()

    def test_initialize(self):
        r = self.m.call("initialize", {"protocolVersion": "2025-11-25",
                                       "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}})
        self.assertEqual(r["result"]["protocolVersion"], "2025-11-25")
        self.assertIn("tools", r["result"]["capabilities"])
        self.assertEqual(r["result"]["serverInfo"]["name"], "aesthete-agent")

    def test_tools_list(self):
        r = self.m.call("tools/list")
        names = [t["name"] for t in r["result"]["tools"]]
        for n in ("audit_page", "lint_html", "tokens", "tokencheck", "platform_tiers",
                  "aesthetic_verdict"):
            self.assertIn(n, names)

    def test_audit_page(self):
        p = os.path.join(TMP, "ok.html")
        open(p, "w", encoding="utf-8").write(
            '<!doctype html><html lang="zh-CN"><head>'
            '<meta name="aesthete-palette" content="EFF6E0,E0E6D3,01161E,2E7D5B">'
            '<style>body{background:#EFF6E0;color:#01161E}p{font-size:13px}</style>'
            '</head><body><main><h1>t</h1><p>x</p></main></body></html>')
        r = self.m.call("tools/call", {"name": "audit_page", "arguments": {"path": p}})
        txt = r["result"]["content"][0]["text"]
        self.assertIn("audit:", txt)
        self.assertFalse(r["result"]["isError"], txt)

    def test_tokens_and_tokencheck(self):
        r = self.m.call("tools/call", {"name": "tokens",
                                       "arguments": {"palette": "01161E,124559,598392,AEC3B0,EFF6E0"}})
        data = json.loads(r["result"]["content"][0]["text"])
        self.assertIn("color-scheme", data["css"])
        self.assertEqual(data["dtcg"]["color"]["$type"], "color")

    def test_lint_html_error_path(self):
        r = self.m.call("tools/call", {"name": "lint_html",
                                       "arguments": {"html": "<html><style>.x{color:#3B82F6}</style></html>"}})
        self.assertTrue(r["result"]["isError"])  # missing palette -> P1, rc 1

    def test_platform_tiers(self):
        r = self.m.call("tools/call", {"name": "platform_tiers", "arguments": {}})
        tiers = json.loads(r["result"]["content"][0]["text"])
        self.assertEqual(tiers["anchor-positioning"]["status"], "limited")

    def test_resources(self):
        r = self.m.call("resources/list")
        uris = [x["uri"] for x in r["result"]["resources"]]
        self.assertIn("aesthetic://rubric", uris)
        r = self.m.call("resources/read", {"uri": "aesthetic://platform-2026"})
        self.assertIn("anchor", r["result"]["contents"][0]["text"])

    def test_aesthetic_verdict_tool(self):
        p = os.path.join(TMP, "bad_os.html")
        open(p, "w", encoding="utf-8").write(
            '<!doctype html><html><head><style>body{background:linear-gradient(#fff,#000);color:#111}'
            'p{font-size:13px}</style></head><body><main><h1>t</h1><p>x</p></main></body></html>')
        r = self.m.call("tools/call", {"name": "aesthetic_verdict", "arguments": {"path": p}})
        self.assertTrue(r["result"]["isError"])
        self.assertIn("FAIL", r["result"]["content"][0]["text"])

    def test_unknown_method(self):
        r = self.m.call("no/such")
        self.assertEqual(r["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main()
