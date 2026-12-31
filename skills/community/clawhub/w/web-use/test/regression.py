"""跨模块离线回归。所有 HTTP 请求在适配器处拦截。"""
import argparse
from contextlib import redirect_stderr, redirect_stdout
import io
import runpy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import requests

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import access_policy
import credentials
import browser_engine
import browser_ctl
import export_state
import har_guard
import probe_site
import web_client
import xlsx_lite


class Regression(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base = "https://first.invalid"
        self.sent = []

    def reply(self, request, **kwargs):
        self.sent.append((request.path_url, request.headers.get("Cookie")))
        result = requests.Response()
        result.request = request
        result.url = request.url
        result.status_code = 200
        result._content = b"ok"
        result._content_consumed = True
        if request.path_url == "/robots.txt":
            result._content = b"User-agent: *\nDisallow: /\nAllow: /start\n"
        elif request.path_url == "/start":
            result.status_code = 302
            result.headers["Location"] = self.redirect
        return result

    def test_credential_sources(self):
        parser = argparse.ArgumentParser()
        credentials.add_options(parser, browser=True)
        args = parser.parse_args(["--cookie-env", "WEB_USE_TEST_COOKIE"])
        with patch.dict(os.environ, {"WEB_USE_TEST_COOKIE": "sid=example"}):
            self.assertEqual(credentials.resolve(args), ("sid=example", None))
            self.assertNotIn("WEB_USE_TEST_COOKIE", os.environ)
            with self.assertRaises(credentials.CredentialError):
                credentials.resolve(args)
        state = {"cookies": [], "origins": []}
        args = parser.parse_args(["--state-env", "WEB_USE_TEST_STATE"])
        with patch.dict(os.environ, {"WEB_USE_TEST_STATE": json.dumps(state)}):
            self.assertEqual(credentials.resolve(args), (None, state))

    def test_keyring(self):
        parser = argparse.ArgumentParser()
        credentials.add_options(parser, browser=True)
        args = parser.parse_args(["--cookie-keyring", "demo"])
        with patch.object(credentials, "_vault") as vault:
            backend = vault.return_value
            backend.get_password.return_value = "sid=demo"
            self.assertEqual(credentials.resolve(args), ("sid=demo", None))
            backend.get_password.assert_called_once_with("web-use/cookie", "demo")
            data = {"cookies": [], "origins": []}
            credentials.save_state("demo", data)
            backend.set_password.assert_called_once_with("web-use/state", "demo", json.dumps(data))
            backend.get_password.side_effect = RuntimeError("private data")
            with self.assertRaises(credentials.CredentialError) as err:
                credentials.resolve(args)
            self.assertNotIn("private data", str(err.exception))

    def test_legacy_files_opt_in(self):
        parser = argparse.ArgumentParser()
        credentials.add_options(parser, browser=True)
        config = {"cookie_file": ".cookie"}
        path = self.root / ".cookie"
        path.write_text("sid=demo")
        path.chmod(0o600)
        with self.assertRaises(credentials.CredentialError):
            credentials.resolve(parser.parse_args([]), config, self.root)
        args = parser.parse_args(["--allow-credential-files"])
        self.assertEqual(credentials.resolve(args, config, self.root)[0], "sid=demo")
        path.chmod(0o644)
        with self.assertRaises(credentials.CredentialError):
            credentials.resolve(args, config, self.root)

    def test_network_rules(self):
        policy = access_policy.BrowserPolicy(self.base, ["https://cdn.invalid"])
        policy.check("https://cdn.invalid:443/file")
        for url in ("http://first.invalid", self.base + ":444/path", "file:///tmp/",
                    "https://user@first.invalid/", "https://first.invalid.other/"):
            with self.assertRaises(access_policy.PolicyError):
                policy.check(url)
        with self.assertRaises(access_policy.PolicyError):
            policy.check(self.base, "POST")
        with self.assertRaises(access_policy.PolicyError):
            access_policy.BrowserPolicy(self.base, ["https://*.invalid"])

    def test_cdp_scope(self):
        with patch.object(browser_engine, "_http_json") as get:
            for endpoint in ("http://other.invalid:9222", "ws://other.invalid:9222/x",
                             "http://127.0.0.1@other.invalid:9222"):
                self.assertFalse(browser_engine.cdp_alive(endpoint)[0])
            get.assert_not_called()
            get.return_value = {"webSocketDebuggerUrl": "ws://other.invalid:9222/x"}
            with self.assertRaises(ValueError):
                browser_engine._cdp_socket("http://127.0.0.1:9222")

    def test_recipe_cannot_grant_permissions(self):
        recipe = {"approve": ["write", "upload", "script"], "dialog_policy": "accept",
                  "steps": [{"action": "open", "params": {"url": self.base}},
                            {"action": "attach", "params": {"path": "private"}},
                            {"action": "eval", "params": {"js": "private"}, "required": False},
                            {"action": "press", "params": {"keys": "Enter"}}]}
        path = self.root / "plan.json"
        path.write_text(json.dumps(recipe))
        cmd = [sys.executable, "-B", str(SCRIPTS / "browser_ctl.py"), "replay", str(path),
               "--session", str(self.root / "none")]
        plan = subprocess.run(cmd + ["--dry-run"], capture_output=True, text=True, check=True)
        self.assertNotIn("private", plan.stdout)
        self.assertEqual(set(json.loads(plan.stdout)["missing_approvals"]),
                         {"upload", "confirm", "script", "interact", "write"})
        denied = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(denied.returncode, 8)
        self.assertFalse(json.loads(denied.stdout)["ok"])
        self.assertFalse((self.root / "none").exists())

    def test_preview_ignores_ambient_session(self):
        recipe = self.root / "plan.json"
        recipe.write_text(json.dumps({"steps": [{"action": "goto", "params": {"url": self.base}}]}))
        cmd = ["replay", str(recipe), "--dry-run"]
        with patch.object(browser_ctl, "read_session", return_value={"origin": self.base}) as read, \
                patch.object(browser_ctl, "emit") as emit:
            self.assertEqual(browser_ctl.main(cmd), 0)
            read.assert_not_called()
            self.assertEqual(emit.call_args.args[0]["missing_origins"], [self.base])
            self.assertEqual(browser_ctl.main(cmd + ["--session", "explicit.json"]), 0)
            read.assert_called_once_with("explicit.json")
            self.assertEqual(emit.call_args.args[0]["missing_origins"], [])

    def test_api_template_timeout(self):
        # 在临时项目中运行真实入口，在 HTTP 发送边界记录每次实际传入的 timeout。
        script = self.root / "export_main.py"
        script.write_bytes((SCRIPTS.parent / "assets/templates/export_main.py").read_bytes())
        source = {}
        cfg = {"source": source, "list": {"url": self.base, "page_size": 1},
               "fields": {"id": "id"}}

        def run(*args):
            (self.root / "config.json").write_text(json.dumps(cfg))
            with patch.object(sys, "argv", [str(script), *args]), patch.object(sys, "path", sys.path[:]), \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                runpy.run_path(str(script), run_name="__main__")

        def reply(request, **kwargs):
            response = self.reply(request, **kwargs)
            response._content = json.dumps({"rows": [{"id": request.path_url}], "total": 2}).encode()
            return response

        with patch.object(requests.adapters.HTTPAdapter, "send", side_effect=reply) as send, \
                patch.object(web_client.time, "sleep"):
            source["timeout"] = 2.75
            with self.assertRaises(SystemExit) as check:
                run("--check")
            self.assertEqual(check.exception.code, 0)
            run("--full")
            run("--state", "--dry-run")
            self.assertEqual([call.kwargs["timeout"] for call in send.call_args_list], [2.75] * 5)
            source.clear()
            run("--limit", "1", "--dry-run")
            self.assertEqual(send.call_args.kwargs["timeout"], 60)
            send.reset_mock()
            for value in (None, False, 0, -1, "30", float("inf"), float("nan")):
                source["timeout"] = value
                with self.subTest(timeout=value), self.assertRaises(SystemExit) as error:
                    run("--check")
                self.assertEqual(error.exception.code, 2)
            send.assert_not_called()

    def test_offset_paging_total_and_delay(self):
        # 首行相同、第二行不同，且服务端实际页长比申请的小。
        pages = [{"rows": [{"id": "01"}, {"id": "02"}], "total": "4"},
                 {"rows": [{"id": "01"}, {"id": "03"}], "total": 4}]
        with patch.object(web_client, "request_json", side_effect=pages) as fetch, \
                patch.object(web_client.time, "sleep") as pause:
            rows = list(web_client.iter_paged(None, self.base, page_size=5, sleep=0.7))
            self.assertEqual([r["id"] for r in rows], ["01", "02", "01", "03"])
            self.assertEqual([call.kwargs["params"]["offset"] for call in fetch.call_args_list], [0, 2])
            pause.assert_called_once_with(0.7)

    def test_check_login_uses_configured_keys(self):
        reply = {"items": [{"id": "007"}], "count": 7}
        with patch.object(web_client, "request_json", return_value=reply) as fetch:
            ok, msg = web_client.check_login(None, self.base, page_key="p", limit_key="size",
                                             rows_key="items", total_key="count")
            self.assertTrue(ok)
            self.assertIn("total=7", msg)
            self.assertEqual(fetch.call_args.kwargs["params"], {"p": 1, "size": 1})

    def test_page_number_and_unknown_total(self):
        pages = [{"rows": [{"id": n}]} for n in ("1", "2")] + [{"rows": []}]
        with patch.object(web_client, "request_json", side_effect=pages) as fetch, \
                patch.object(web_client.time, "sleep"):
            rows = list(web_client.iter_paged(None, self.base, page_key="p", limit_key="size",
                                              page_size=2, require_empty=True, max_pages=3))
            self.assertEqual(rows, [{"id": "1"}, {"id": "2"}])
            self.assertEqual([call.kwargs["params"] for call in fetch.call_args_list],
                             [{"p": p, "size": 2} for p in (1, 2, 3)])

    def test_incomplete_pages_are_errors(self):
        first = {"rows": [{"id": 1}], "total": 3}
        second = {"rows": [{"id": 2}], "total": 3}
        cases = [([first, first], "整页重复"), ([first, second, first], "整页重复"),
                 ([first, {"rows": []}], "空页"), ([first, dict(second, total=4)], "总数变化"),
                 ([dict(first, total=0)], "超过"), ([dict(first, total=-1)], "非负"),
                 ([{"rows": None}], "数组"), ([first, second], "max_pages")]
        for replies, reason in cases:
            with self.subTest(reason=reason), patch.object(web_client.time, "sleep"), \
                    patch.object(web_client, "request_json", side_effect=replies):
                with self.assertRaisesRegex(web_client.ApiError, reason):
                    list(web_client.iter_paged(None, self.base, page_size=1, max_pages=len(replies)))

    def test_paging_parameter_validation(self):
        with patch.object(web_client, "request_json") as fetch:
            for kwargs in ({"page_size": 0}, {"max_pages": -1}, {"sleep": 0.2},
                           {"sleep": float("nan")}, {"page_key": "limit"}, {"max_items": 0}):
                with self.subTest(options=kwargs), self.assertRaises(ValueError):
                    list(web_client.iter_paged(None, self.base, **kwargs))
            fetch.assert_not_called()

    def test_no_retry_on_permission_denial(self):
        for code in (401, 403):
            response = requests.Response()
            response.status_code = code
            response._content = b'{"rows":[]}'
            with patch.object(requests.Session, "request", return_value=response) as fetch:
                with self.assertRaisesRegex(web_client.ApiError, str(code)):
                    web_client.request_json(requests.Session(), self.base, rows_key="rows")
                fetch.assert_called_once()

    def test_invalid_history_is_preserved(self):
        path = self.root / "history.json"
        for raw in ("{", "{}", '{"exported_ids":["001", null]}'):
            path.write_text(raw)
            with self.assertRaises(ValueError):
                export_state.ExportState(path, strict=True)
            self.assertEqual(path.read_text(), raw)

    def test_origin(self):
        session = web_client.make_session("sid=demo", referer=self.base)
        with patch.object(requests.adapters.HTTPAdapter, "send", self.reply):
            session.get(self.base + ":443/list")
            for url in ("http://first.invalid/", "https://second.invalid/", self.base + ":444/"):
                with self.assertRaises(web_client.OriginError):
                    session.get(url)
            self.redirect = "https://second.invalid/file"
            with self.assertRaises(web_client.OriginError):
                session.get(self.base + "/start")
        self.assertEqual(self.sent, [("/list", "sid=demo"), ("/start", "sid=demo")])

    def test_robots_before_target_and_redirect(self):
        self.redirect = "/private"
        with patch.object(requests.adapters.HTTPAdapter, "send", self.reply):
            for path in ("/private", "/start"):
                result = probe_site.probe_http(self.base + path, cookie="sid=demo")
                self.assertTrue(result["blocked"])
            self.assertEqual(self.sent, [("/robots.txt", None), ("/robots.txt", None),
                                         ("/start", "sid=demo")])
            result = probe_site.probe_http(self.base + "/private", robots_authorized=True)
            self.assertTrue(result["ok"])
            self.assertTrue(result["robots"]["target_disallowed"])

    def test_browser_origin(self):
        session = browser_engine.BrowserSession()
        with patch.object(session, "goto") as goto:
            session.goto_next(self.base, self.base + ":443/p2")
            with self.assertRaises(browser_engine.BrowserError):
                session.goto_next(self.base, "https://second.invalid/p2")
            goto.assert_called_once_with(self.base + ":443/p2")

    def test_required_attach(self):
        with patch.dict(sys.modules, {"browser_inventory": None}):
            session = browser_engine.BrowserSession(browser="auto", attach="require")
            with self.assertRaises(browser_engine.BrowserError):
                session._start_attach()

    def test_har_and_cli(self):
        src, dst = self.root / "raw.har", self.root / "safe.har"
        req = {"url": self.base + "/api?page=2&access%5Ftoken=TEST_URL",
               "method": "POST", "headers": [{"name": "X-CSRF-Token", "value": "TEST_HEAD"}],
               "queryString": [{"name": "token", "value": "TEST_PARAM"}],
               "postData": {"text": '{"nested":{"password":"TEST_BODY with space"}}',
                            "params": [{"name": "apiKey", "value": "TEST_FORM"}]}}
        resp = {"redirectURL": "/go?code=TEST_CODE", "headers": [
            {"name": "Content-Type", "value": "application/json"}]}
        src.write_text(json.dumps({"log": {"entries": [{"request": req, "response": resp}]}}))
        original = src.read_bytes()
        har_guard.sanitize_har(src, dst)
        self.assertNotIn("TEST_", dst.read_text())
        self.assertEqual(dst.stat().st_mode & 0o777, 0o600)
        run = subprocess.run([sys.executable, "-B", str(SCRIPTS / "probe_site.py"),
                              "--from-har", str(src), "--json", "--out", str(self.root / "p.json")],
                             capture_output=True, text=True, check=True, timeout=30)
        self.assertNotIn("TEST_", run.stdout)
        self.assertNotIn(har_guard.MASK * 2, run.stdout)
        clean = har_guard.redact_url(self.base + "/?token=TEST_A&key=TEST_B")
        self.assertEqual(har_guard.redact_report(clean), clean)
        self.assertEqual(json.loads(run.stdout), json.loads((self.root / "p.json").read_text()))
        self.assertEqual(json.loads(run.stdout)["sniffed_apis"]["apis"][0]["params"]["page"], "2")
        self.assertEqual(src.read_bytes(), original)

    def test_invalid_har_keeps_old_destination(self):
        src, dst = self.root / "raw.har", self.root / "old.har"
        src.write_text("{")
        dst.write_text("previous")
        with self.assertRaises(ValueError):
            har_guard.sanitize_har(src, dst)
        self.assertEqual(dst.read_text(), "previous")

    def test_incremental(self):
        state_path = self.root / "state.json"
        state = export_state.ExportState(state_path)
        headers = ["编号", "名称"]
        rows = [["001", "样例"], ["001", "样例"], ["002", "其他"]]
        pending, index = export_state.pending_rows(state, rows, headers, "编号")
        self.assertEqual(len(pending), 2)
        out = self.root / "out.xlsx"
        export_state.write_verified(out, headers, pending, "数据", state, index)
        self.assertEqual(xlsx_lite.read_xlsx(out), (headers, pending))
        loaded = export_state.ExportState(state_path)
        self.assertEqual(loaded.exported, {"001", "002"})
        self.assertEqual(export_state.pending_rows(loaded, rows, headers, "编号")[0], [])
        for data, field in [([["", "空"]], "编号"), (rows, "缺失"),
                            ([["003", "A"], ["003", "B"]], "编号")]:
            with self.assertRaises(ValueError):
                export_state.pending_rows(loaded, data, headers, field)

    def test_failed_verification(self):
        state = export_state.ExportState(self.root / "state.json")
        out = self.root / "existing.xlsx"
        out.write_bytes(b"previous")
        for returned in ([], [["002"]]):
            with patch.object(xlsx_lite, "read_xlsx", return_value=(["ID"], returned)):
                with self.assertRaises(ValueError):
                    export_state.write_verified(out, ["ID"], [["001"]], "data", state, 0)
            self.assertEqual(out.read_bytes(), b"previous")
            self.assertFalse(state.exported)
            self.assertFalse(os.path.exists(state.path))
            self.assertEqual(list(self.root.iterdir()), [out])


if __name__ == "__main__":
    unittest.main()
