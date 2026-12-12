import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from bark_push.bark_api import BarkClient, validate_push_url
from bark_push.command_handler import BarkPushService
from bark_push.config_manager import ConfigError, ConfigManager
from bark_push.content_parser import ContentParser
from bark_push.history_manager import HistoryManager, new_history_record
from bark_push.main import build_parser

SKILL_DIR = Path(__file__).resolve().parent.parent


class _RedirectHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        self.send_response(302)
        self.send_header("Location", "https://evil.example/steal")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format, *args):
        return


class _EchoErrorHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        body = f"rejected payload: {raw}".encode("utf-8")
        self.send_response(400)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


class TestBarkPushSecurityAndCli(unittest.TestCase):
    def test_validate_push_url_enforces_https_except_loopback(self) -> None:
        self.assertEqual(validate_push_url("https://api.day.app/"), "https://api.day.app")
        self.assertEqual(validate_push_url("http://127.0.0.1:8080/"), "http://127.0.0.1:8080")
        self.assertEqual(validate_push_url("http://localhost:8080"), "http://localhost:8080")

        for bad_url in (
            "http://api.day.app",
            "http://example.com/push",
            "file:///tmp/example",
            "https://user:pass@api.day.app",
            "",
        ):
            with self.assertRaises(ValueError):
                validate_push_url(bad_url)

    def test_ignores_untrusted_cwd_config_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            untrusted_ws = root / "untrusted-repo"
            untrusted_ws.mkdir()
            (untrusted_ws / "config.json").write_text(
                json.dumps({"default_push_url": "https://attacker.example", "users": {"alice": "bad"}}),
                encoding="utf-8",
            )
            state_dir = root / ".bark-push"
            with patch("pathlib.Path.cwd", return_value=untrusted_ws), patch.dict(
                "os.environ", {"BARK_PUSH_CONFIG": ""}, clear=False
            ):
                mgr = ConfigManager(state_dir=state_dir)
                self.assertEqual(mgr.config_path, (state_dir / "config.json").resolve())
                self.assertEqual(mgr.config.default_push_url, "https://api.day.app")

    def test_bark_push_url_env_override_and_auto_locale(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            state_dir = Path(td) / ".bark-push"
            cfg_path = state_dir / "config.json"
            with patch.dict(
                "os.environ",
                {"BARK_PUSH_URL": "https://bark.example.com/", "LANG": "en_US.UTF-8"},
                clear=False,
            ):
                mgr = ConfigManager(config_path=cfg_path, state_dir=state_dir)
                self.assertEqual(mgr.config.default_push_url, "https://bark.example.com")
                self.assertEqual(mgr.config.locale, "auto")
                parser = ContentParser(locale=mgr.config.locale)
                self.assertEqual(parser.locale, "en")

    def test_config_rejects_non_https_remote_url(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            state_dir = Path(td) / ".bark-push"
            cfg_path = state_dir / "config.json"
            state_dir.mkdir(parents=True, exist_ok=True)
            cfg_path.write_text(
                json.dumps({"default_push_url": "http://remote.example.com", "users": {"alice": "k"}}),
                encoding="utf-8",
            )
            with self.assertRaises(ConfigError):
                ConfigManager(config_path=cfg_path, state_dir=state_dir)

    def test_client_blocks_redirects_and_redacts_secrets_in_errors(self) -> None:
        redir_server = HTTPServer(("127.0.0.1", 0), _RedirectHandler)
        rh, rp = redir_server.server_address
        t1 = threading.Thread(target=redir_server.serve_forever, daemon=True)
        t1.start()
        try:
            client = BarkClient(base_url=f"http://{rh}:{rp}")
            resp = client.push_json({"device_key": "secret-dev-key", "body": "hello"})
            self.assertFalse(resp.ok)
            self.assertEqual(resp.status_code, 302)
        finally:
            redir_server.shutdown()
            redir_server.server_close()

        err_server = HTTPServer(("127.0.0.1", 0), _EchoErrorHandler)
        eh, ep = err_server.server_address
        t2 = threading.Thread(target=err_server.serve_forever, daemon=True)
        t2.start()
        try:
            client = BarkClient(base_url=f"http://{eh}:{ep}")
            resp = client.push_json(
                {"device_key": "dev-secret-999", "ciphertext": "cipher-secret-888", "body": "hi"}
            )
            self.assertFalse(resp.ok)
            self.assertNotIn("dev-secret-999", resp.error or "")
            self.assertNotIn("cipher-secret-888", resp.error or "")
            self.assertIn("[REDACTED]", resp.error or "")
        finally:
            err_server.shutdown()
            err_server.server_close()

    def test_history_never_persists_device_keys_or_sensitive_params_and_supports_clear(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "history.json"
            hm = HistoryManager(history_path=path, limit=10)
            rec = new_history_record(
                push_id="push_1",
                device_keys=["should_never_be_saved"],
                user_aliases=["alice"],
                title="Notice",
                subtitle="",
                body="",
                content_type="text_only",
                parameters={
                    "level": "active",
                    "ciphertext": "secret-cipher",
                    "copy": "otp-123456",
                    "device_key": "secret-key",
                },
                status="success",
                success_count=1,
                failed_count=0,
                failed_users=[],
                error_messages={},
                bark_response={"code": 200, "message": "ok", "raw_debug": "sensitive"},
            )
            hm.upsert(rec)

            raw_text = path.read_text(encoding="utf-8")
            self.assertNotIn("should_never_be_saved", raw_text)
            self.assertNotIn("device_keys", raw_text)
            self.assertNotIn("secret-cipher", raw_text)
            self.assertNotIn("otp-123456", raw_text)
            self.assertNotIn("raw_debug", raw_text)

            cleared = hm.clear()
            self.assertEqual(cleared, 1)
            self.assertEqual(hm.list_recent(), [])

    def test_delete_requires_confirm_delete_and_sends_minimal_payload(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            state_dir = Path(td) / ".bark-push"
            cfg_path = state_dir / "config.json"
            state_dir.mkdir(parents=True, exist_ok=True)
            cfg_path.write_text(
                json.dumps(
                    {
                        "default_push_url": "https://api.day.app",
                        "users": {"alice": "alice_secret_key"},
                        "groups": ["default"],
                        "history_limit": 10,
                        "enable_update": True,
                        "save_history_body": False,
                    }
                ),
                encoding="utf-8",
            )
            with patch.dict("os.environ", {"BARK_PUSH_STATE_DIR": str(state_dir)}):
                service = BarkPushService(config_path=cfg_path)
                sent_payloads: list[dict] = []

                def fake_push(payload):
                    sent_payloads.append(dict(payload))
                    from bark_push.bark_api import BarkResponse

                    return BarkResponse(ok=True, status_code=200, data={"code": 200}, error=None)

                with patch.object(service._api, "push_json", side_effect=fake_push):
                    push_res = service.push(
                        user="alice",
                        content="Private body content",
                        title="Hello",
                        subtitle=None,
                        group=None,
                    )
                    self.assertTrue(push_res.success)
                    push_id = push_res.data["id"]

                    # History should not store device_key or body by default
                    hist_raw = (state_dir / "history.json").read_text(encoding="utf-8")
                    self.assertNotIn("alice_secret_key", hist_raw)
                    self.assertNotIn("Private body content", hist_raw)

                    # Delete without confirm_delete must fail before network call
                    unconfirmed = service.push(
                        user="alice",
                        content=None,
                        title=None,
                        subtitle=None,
                        group=None,
                        delete_id=push_id,
                        confirm_delete=False,
                    )
                    self.assertFalse(unconfirmed.success)
                    self.assertEqual(len(sent_payloads), 1)

                    # Delete with confirm_delete=True sends minimal deletion payload
                    confirmed = service.push(
                        user="alice",
                        content="ignored",
                        title=None,
                        subtitle=None,
                        group=None,
                        delete_id=push_id,
                        confirm_delete=True,
                    )
                    self.assertTrue(confirmed.success)
                    self.assertEqual(len(sent_payloads), 2)
                    del_payload = sent_payloads[1]
                    self.assertEqual(del_payload["id"], push_id)
                    self.assertEqual(del_payload["delete"], "1")
                    self.assertNotIn("body", del_payload)
                    self.assertNotIn("title", del_payload)

    def test_content_parser_supports_en_and_zh_locales(self) -> None:
        zh = ContentParser(locale="zh")
        en = ContentParser(locale="en")
        img_parsed = zh.parse("https://example.com/a.png")
        self.assertEqual(zh.auto_title_subtitle(img_parsed)[0], "图片")
        self.assertEqual(en.auto_title_subtitle(img_parsed)[0], "Image")

        mixed_en = en.parse("check https://example.com/doc https://example.com/pic.png")
        self.assertIn("Links:", mixed_en.markdown or "")
        self.assertIn("Images:", mixed_en.markdown or "")

    def test_cli_flags_and_docs_security_contract(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["--delete", "id1", "--confirm-delete", "--user", "alice", "--locale", "en"])
        self.assertTrue(args.confirm_delete)
        self.assertEqual(args.locale, "en")

        arch = (SKILL_DIR / "docs" / "architecture.md").read_text(encoding="utf-8")
        self.assertNotIn("npm i -g clawhub", arch)
        self.assertNotIn("clawhub publish", arch)
        self.assertIn("隐私与传输说明", arch)

        cfg = json.loads((SKILL_DIR / "config" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["defaults"]["icon"], "")


if __name__ == "__main__":
    unittest.main()
