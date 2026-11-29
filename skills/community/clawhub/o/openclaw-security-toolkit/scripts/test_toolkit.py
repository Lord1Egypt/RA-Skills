#!/usr/bin/env python3
"""OpenClaw Security Toolkit 单元测试（全部隔离，不碰真实 ~/.openclaw）。

运行：python3 -m unittest test_toolkit -v
覆盖：配置读取失败可见性、原子写入与备份、密钥掩码、评分、
      扫描去重与明文泄露、令牌轮换回滚、CLI 退出码与 JSON 纯净度。
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import utils as U  # noqa: E402
import scanner as SC  # noqa: E402
import token_manager as TK  # noqa: E402
import recovery as RC  # noqa: E402


class UtilsTest(unittest.TestCase):
    def test_mask_secret_never_returns_full_value(self):
        secret = "REDACTED-SECRET"
        masked = U.mask_secret(secret)
        self.assertNotIn(secret, masked)
        self.assertTrue(masked.startswith("sk-a"))
        self.assertEqual(U.mask_secret("ab"), "**")

    def test_load_config_ex_reports_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "nope.json"
            data, error = U.load_config_ex(missing)
            self.assertEqual(data, {})
            self.assertIsNotNone(error)

    def test_load_config_ex_reports_corrupt_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "openclaw.json"
            path.write_text("{ bad json", encoding="utf-8")
            data, error = U.load_config_ex(path)
            self.assertEqual(data, {})
            self.assertIn("解析失败", error)

    def test_load_config_ex_rejects_non_object_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "openclaw.json"
            path.write_text("[1,2,3]", encoding="utf-8")
            _, error = U.load_config_ex(path)
            self.assertIsNotNone(error)

    def test_atomic_write_backs_up_and_sets_0600(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "openclaw.json"
            path.write_text('{"a": 1}', encoding="utf-8")
            backup = U.atomic_write_json(path, {"a": 2}, backup=True)
            self.assertIsNotNone(backup)
            self.assertEqual(json.loads(path.read_text()), {"a": 2})
            self.assertEqual(json.loads(backup.read_text()), {"a": 1})
            self.assertEqual(oct(path.stat().st_mode & 0o777), "0o600")

    def test_incomplete_check_is_flagged(self):
        item = U.make_incomplete_check("X001", "测试", "文件不存在")
        self.assertTrue(item["incomplete"])
        self.assertTrue(U.has_incomplete([item]))

    def test_score_dedupes_same_rule_id(self):
        findings = [
            {"id": "X", "severity": "high"},
            {"id": "X", "severity": "high"},
            {"id": "Y", "severity": "low"},
        ]
        weights = {"high": 15, "low": 3}
        self.assertEqual(U.calculate_score(findings, weights), 82)


class ScannerTest(unittest.TestCase):
    def test_scan_never_emits_full_secret(self):
        secret = "REDACTED-SECRET"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.env"
            path.write_text(f"OPENAI_KEY={secret}\n", encoding="utf-8")
            result = SC.scan_secrets(paths=[path], custom_patterns=None,
                                     deep=False, quiet=True)
        dumped = json.dumps(result, ensure_ascii=False)
        self.assertNotIn(secret, dumped)
        self.assertTrue(result["findings"])

    def test_scan_reports_incomplete_on_missing_path(self):
        result = SC.scan_secrets(paths=[Path("/definitely/not/here")],
                                 custom_patterns=None, deep=False, quiet=True)
        self.assertTrue(result["summary"].get("incomplete"))
        self.assertTrue(any(f.get("incomplete") for f in result["findings"]))

    def test_custom_pattern_is_applied(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "custom.txt"
            path.write_text("MYTOKEN=ZEEP-123456-ABCDEF\n", encoding="utf-8")
            custom = [{"id": "CUS999", "name": "custom", "severity": "high",
                       "pattern": r"ZEEP-[0-9]{6}-[A-Z]{6}",
                       "description": "test"}]
            result = SC.scan_secrets(paths=[path], custom_patterns=custom,
                                     deep=False, quiet=True)
        self.assertTrue(any(f["id"] == "CUS999" for f in result["findings"]))


class TokenTest(unittest.TestCase):
    def test_rotate_creates_backup_and_masks_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "openclaw.json"
            original = {"gateway": {"auth": {"mode": "none", "token": "oldtoken"}}}
            config.write_text(json.dumps(original), encoding="utf-8")
            with mock.patch.object(U, "CONFIG_FILE", config), \
                 mock.patch.object(TK, "CONFIG_FILE", config):
                result = TK.rotate_token(length=32)
            self.assertTrue(result["success"])
            self.assertNotIn("new_token", result)
            self.assertIn("new_token_masked", result)
            self.assertIsNotNone(result["backup_path"])
            self.assertEqual(
                json.loads(Path(result["backup_path"]).read_text()), original)


class RecoveryTest(unittest.TestCase):
    def test_restore_uses_latest_backup_and_keeps_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "openclaw.json"
            config.write_text('{"gateway":{"auth":{"token":"current"}}}', encoding="utf-8")
            backup = Path(tmp) / "openclaw.json.bak-20260101000000000000"
            backup.write_text('{"gateway":{"auth":{"token":"old"}}}', encoding="utf-8")
            with mock.patch.object(RC, "CONFIG_FILE", config), \
                 mock.patch.object(RC, "OPENCLAW_DIR", Path(tmp)):
                result = RC.restore_config(latest=True)
            self.assertTrue(result["success"])
            self.assertEqual(
                json.loads(config.read_text())["gateway"]["auth"]["token"], "old")
            self.assertIsNotNone(result["safety_backup"])

    def test_restore_rejects_path_traversal(self):
        with mock.patch.object(RC, "OPENCLAW_DIR", Path("/tmp")):
            result = RC.restore_config(name="../../etc/passwd")
        self.assertFalse(result["success"])
        self.assertIn("路径", result["error"])

    def test_doctor_returns_structured_checks(self):
        result = RC.doctor()
        self.assertIn("checks", result)
        self.assertIn("failed", result)
        self.assertIsInstance(result["ok"], bool)


class CliTest(unittest.TestCase):
    def run_cli(self, args, home):
        env = dict(os.environ)
        env["HOME"] = str(home)
        return subprocess.run([sys.executable, str(SCRIPTS / "main.py")] + args,
                              capture_output=True, text=True, env=env)

    def test_documented_json_flag_position(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".openclaw").mkdir()
            (home / ".openclaw" / "openclaw.json").write_text(
                '{"gateway":{"bind":"0.0.0.0","auth":{"mode":"none"}}}',
                encoding="utf-8")
            proc = self.run_cli(["audit", "--format", "json"], home)
            self.assertIn(proc.returncode, (0, 1, 2))
            parsed = json.loads(proc.stdout)  # stdout 必须是纯 JSON
            self.assertIn("findings", parsed)

    def test_json_flag_before_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            proc = self.run_cli(["--format", "json", "status"], home)
            self.assertEqual(proc.returncode, 3)
            payload = json.loads(proc.stdout)  # 配置错误也要给机器可读的 JSON
            self.assertTrue("error" in payload or "status" in payload)

    def test_invalid_flag_exits_usage_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = self.run_cli(["audit", "--not-a-flag"], Path(tmp))
            self.assertEqual(proc.returncode, 4)

    def test_doctor_json_is_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = self.run_cli(["doctor", "--format", "json"], Path(tmp))
            payload = json.loads(proc.stdout)
            self.assertIn("summary", payload)


if __name__ == "__main__":
    unittest.main()
