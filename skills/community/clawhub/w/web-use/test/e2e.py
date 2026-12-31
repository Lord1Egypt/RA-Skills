"""本地端到端验收。仅在回环端口提供虚构数据，浏览器串行使用临时配置。"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import xlsx_lite
from access_policy import BrowserPolicy
from browser_engine import BrowserSession, BrowserError


class SampleSite(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        self.server.calls.append((path, self.headers.get("Cookie")))
        media = "text/html"
        if path == "/robots.txt":
            media = "text/plain"
            body = "User-agent: *\nDisallow: /private\n"
        elif path == "/tickets":
            media = "application/json"
            params = parse_qs(urlsplit(self.path).query)
            start = int(params["offset"][0])
            size = int(params["limit"][0])
            rows = self.server.tickets
            body = json.dumps({"rows": rows[start:start + size], "total": len(rows)})
        elif path == "/api":
            media = "application/json"
            body = json.dumps({"rows": [{"ticketId": "%03d" % n, "subject": "工单"}
                                        for n in range(1, 5)], "total": 4})
        elif path == "/redirect":
            self.send_response(302)
            self.send_header("Location", self.server.other + "/trap")
            self.end_headers()
            return
        elif path == "/network":
            body = ('<img src="%s/pixel"><script>fetch("/update",{method:"POST"})</script>'
                    % self.server.other)
        else:
            rows = "".join("<tr><td>%03d</td><td>工单</td></tr>" % n for n in range(1, 5))
            body = ('<table class="data-table"><thead><tr><th>编号</th><th>名称</th></tr></thead>'
                    '<tbody>%s</tbody></table><button id="ok" onclick="this.innerText=\'已完成\'">'
                    '查询</button><button id="del">删除</button>' % rows)
            if path == "/page":
                body += '<a rel="next" href="%s/trap">下一页</a>' % self.server.other
        self.send_response(200)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())

    do_POST = do_GET


class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="web-use-test-")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.sites = []
        for _ in range(2):
            server = ThreadingHTTPServer(("127.0.0.1", 0), SampleSite)
            server.calls = []
            server.url = "http://127.0.0.1:%d" % server.server_port
            cls.sites.append(server)
            cls.addClassCleanup(server.server_close)
            cls.addClassCleanup(server.shutdown)
            threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.site, cls.other = cls.sites
        cls.site.other = cls.other.url
        cls.base = cls.site.url

    def setUp(self):
        self.site.calls.clear()
        self.other.calls.clear()

    def cli(self, script, *args, cwd=None, code=0, credential=False):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", NO_PROXY="127.0.0.1",
                   no_proxy="127.0.0.1")
        env.pop("WBE_SESSION", None)
        if credential:
            env["WEB_USE_TEST_COOKIE"] = "sid=fixture_only"
        result = subprocess.run([sys.executable, "-B", str(script), *args], env=env,
                                cwd=cwd or self.root, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, code, result.stdout[-500:] + result.stderr[-800:])
        self.assertNotIn("fixture_only", result.stdout + result.stderr)
        return result.stdout

    def scaffold(self, mode):
        folder = self.root / mode
        self.cli(SCRIPTS / "scaffold_export.py", folder, "--mode", mode)
        return folder

    def test_blocked_text_report(self):
        # --json 跳过人类可读报告，不能单独覆盖 --out 的默认打印路径。
        probe = SCRIPTS / "probe_site.py"
        self.assertIn("STOP", self.cli(probe, self.base + "/private", code=3))
        for path in ("/private", "/redirect"):
            with self.subTest(path=path):
                dest = self.root / (path[1:] + ".json")
                text = self.cli(SCRIPTS / "probe_site.py", self.base + path,
                                "--with-browser", "--out", dest, code=3)
                report = json.loads(dest.read_text())
                self.assertTrue(report["blocked"])
                self.assertIsNone(report["browser"])
                self.assertEqual(report["recommendation"]["channel"], "STOP")
                self.assertIn("STOP", text)
                self.assertIn(report["http"]["error"], text)
                self.assertNotIn("无需登录", text)
                self.assertNotIn("None", text)
        self.assertNotIn("/private", [p for p, _ in self.site.calls])
        self.assertFalse(self.other.calls)

    def test_probe(self):
        probe = SCRIPTS / "probe_site.py"
        for path in ("/private", "/redirect"):
            result = json.loads(self.cli(probe, self.base + path, "--with-browser", "--json", code=3))
            self.assertTrue(result["blocked"])
            self.assertFalse(result["browser"])
        self.assertNotIn("/private", [p for p, _ in self.site.calls])
        self.assertFalse(self.other.calls)
        resumed = self.cli(probe, self.base + "/private", "--robots-authorized", "--json")
        self.assertTrue(json.loads(resumed)["http"]["ok"])
        output = self.cli(probe, self.base + "/list?token=fixture_only", "--with-browser",
                          "--attach", "never", "--har", "probe.har", "--json")
        self.assertTrue(json.loads(output)["browser"]["har_kept"])
        self.assertNotIn("fixture_only", (self.root / "probe.har").read_text())

    def test_exports(self):
        for mode, script in (("api", "export_main.py"), ("html", "scrape_html.py"),
                             ("browser", "scrape_browser.py")):
            with self.subTest(mode=mode):
                self.site.calls.clear()
                folder = self.scaffold(mode)
                path = folder / "config.json"
                cfg = json.loads(path.read_text())
                self.assertEqual(cfg["source"]["max_pages"], 10000 if mode == "api" else 50)
                self.assertEqual(cfg["source"]["timeout"], 30)
                cfg["system"].update(base_url=self.base, referer=self.base + "/list",
                                     cookie_env="WEB_USE_TEST_COOKIE")
                cfg["list"]["url"] = self.base + "/api"
                cfg["source"].update(url=self.base + "/list", max_pages=1)
                path.write_text(json.dumps(cfg))
                self.cli(script, "--check", cwd=folder, credential=True)
                self.cli(script, "--state", "--dry-run", "-o", "out.xlsx", cwd=folder, credential=True)
                self.assertFalse((folder / "out.xlsx").exists())
                state = folder / ".export_state.json"
                self.assertFalse(state.exists())
                self.cli(script, "--state", "-o", "out.xlsx", cwd=folder, credential=True)
                self.assertEqual(json.loads(state.read_text())["exported_ids"], ["001", "002", "003", "004"])
                self.assertEqual(xlsx_lite.read_xlsx(folder / "out.xlsx")[1][0][0], "001")
                self.cli(script, "--state", "-o", "again.xlsx", cwd=folder, credential=True)
                self.assertFalse((folder / "again.xlsx").exists())
                self.assertIn("sid=fixture_only", [cookie for _, cookie in self.site.calls])
                if mode == "api":
                    cfg["list"]["method"] = "post"
                    path.write_text(json.dumps(cfg))
                    before = len(self.site.calls)
                    self.cli(script, "--check", cwd=folder, credential=True, code=1)
                    self.assertEqual(len(self.site.calls), before)
                    self.cli(script, "--check", "--approve-write", cwd=folder, credential=True)
                if mode == "html":
                    cfg["source"].update(url=self.base + "/page", max_pages=2)
                    path.write_text(json.dumps(cfg))
                    self.cli(script, "-o", "partial.xlsx", cwd=folder, code=1, credential=True)
                    self.assertFalse((folder / "partial.xlsx").exists())
                    self.assertFalse(self.other.calls)
                if mode == "browser":
                    self.cli("lib/browser_fetch.py", self.base + "/list?token=fixture_only",
                             "--mode", "har", "--har", "sample.har", cwd=folder)
                    for name in ("sample.har", "fetch_report.json"):
                        self.assertNotIn("fixture_only", (folder / name).read_text())
                        self.assertEqual((folder / name).stat().st_mode & 0o777, 0o600)

    def test_incremental_reconciliation(self):
        folder = self.root / "late-tickets"
        self.cli(SCRIPTS / "scaffold_export.py", folder, "--mode", "api")
        cfg_path = folder / "config.json"
        cfg = json.loads(cfg_path.read_text())
        cfg["system"].update(base_url=self.base, referer=self.base)
        cfg["source"].update(delay=0.3, max_pages=5)
        cfg["list"].update(url=self.base + "/tickets", page_size=2)
        cfg["output"].update(dir="batches", file_template="daily.xlsx")
        cfg_path.write_text(json.dumps(cfg))

        def export(*args, code=0):
            return self.cli("export_main.py", *args, cwd=folder, code=code)

        self.site.tickets = [{"ticketId": "%03d" % n, "createDT": "2026-12-31 10:00:00"}
                             for n in range(1, 8)]
        export("--state")
        original = folder / "batches/daily.xlsx"
        state = folder / ".export_state.json"
        before = original.read_bytes(), state.read_bytes()
        self.assertEqual(len(xlsx_lite.read_xlsx(original)[1]), 7)

        # 连续三页都是已知 ID，后面仍有重复项及一条迟到记录。
        self.site.tickets.extend([self.site.tickets[0],
                                  {"ticketId": "008", "createDT": "2026-12-30 08:00:00"}])
        self.assertIn("剩余 1 条", export("--state", "--dry-run"))
        self.assertIn("待补 1", export("--full"))
        export("--full", "--state", "--dry-run")
        export("--full", "--limit", "2", code=2)
        cfg["source"]["max_pages"] = 2
        cfg_path.write_text(json.dumps(cfg))
        export("--state", "-o", original, code=1)
        self.assertIn("待补 1", export("--full", "--max-pages", "5", "--delay", "0.3"))
        cfg["source"]["max_pages"] = 5
        cfg_path.write_text(json.dumps(cfg))
        export("--delay", "0", code=1)
        self.assertEqual((original.read_bytes(), state.read_bytes()), before)
        export("--full", "--state")
        files = sorted(original.parent.glob("*.xlsx"))
        self.assertEqual(len(files), 2)
        self.assertEqual(original.read_bytes(), before[0])
        added = next(path for path in files if path != original)
        self.assertEqual(xlsx_lite.read_xlsx(added)[1], [["008", "2026-12-30 08:00:00"]])
        after = state.read_bytes()
        self.assertEqual(len(json.loads(after)["exported_ids"]), 8)
        export("--state", "-o", "empty.xlsx")
        self.assertFalse((folder / "empty.xlsx").exists())
        self.site.tickets = self.site.tickets[:4]
        self.assertIn("仅历史 4", export("--full", "--state"))
        self.assertEqual(state.read_bytes(), after)

    def test_network(self):
        for allowed in (False, True):
            self.site.calls.clear()
            self.other.calls.clear()
            policy = BrowserPolicy(self.base, [self.other.url] if allowed else [],
                                   ["write"] if allowed else [])
            with BrowserSession(policy=policy, timeout_ms=6000) as session:
                session.goto(self.base + "/network", wait_until="load")
                session.wait_ms(400)
                if allowed:
                    session.goto(self.base + "/redirect", wait_until="load")
                else:
                    with self.assertRaises(BrowserError):
                        session.goto(self.base + "/redirect", wait_until="load", retries=0)
            for path in ("/trap", "/pixel"):
                self.assertEqual(any(p == path for p, _ in self.other.calls), allowed)
            self.assertEqual(any(p == "/update" for p, _ in self.site.calls), allowed)

    def test_recipe(self):
        folder = self.scaffold("recipe")
        ctl = "lib/browser_ctl.py"
        recipe = {"steps": [{"action": "goto", "params": {"url": self.base + "/list"}},
                            {"action": "click", "params": {"selector": "#ok"}}],
                  "capture": {"text_selector": "#ok"}}
        (folder / "test.json").write_text(json.dumps(recipe))
        dry = self.cli(ctl, "replay", "test.json", "--dry-run", cwd=folder)
        self.assertEqual(json.loads(dry)["missing_approvals"], ["interact"])
        self.cli(ctl, "replay", "test.json", "--allow-origin", self.base, cwd=folder, code=8)
        self.assertFalse(self.site.calls)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = str(sock.getsockname()[1])
        try:
            self.cli(ctl, "start", "--profile", str(folder / "profile"), "--port", port, cwd=folder)
            self.cli(ctl, "start", "--url", self.base + "/list", cwd=folder)
            self.cli(ctl, "snapshot", cwd=folder)
            self.assertEqual((folder / ".wbe_session.json").stat().st_mode & 0o777, 0o600)
            out = self.cli(ctl, "replay", "test.json", "--allow-origin", self.base,
                           "--approve", "interact", cwd=folder)
            self.assertEqual(json.loads(out)["text"], "已完成")
            self.cli(ctl, "click", "--selector", "#del", "--approve", "interact",
                     "--allow-origin", self.base, cwd=folder, code=8)
        finally:
            self.cli(ctl, "stop", cwd=folder)


if __name__ == "__main__":
    unittest.main(verbosity=2)
