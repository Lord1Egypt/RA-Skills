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
import access as AC  # noqa: E402
import audit as AUDIT  # noqa: E402
import main as M  # noqa: E402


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
            # 契约：2 = 用法/输入错误；4 = 检查不完整（不可混用）。
            self.assertEqual(proc.returncode, 2)

    def test_doctor_json_is_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = self.run_cli(["doctor", "--format", "json"], Path(tmp))
            payload = json.loads(proc.stdout)
            self.assertIn("summary", payload)


class ExitContractTest(unittest.TestCase):
    def test_high_score_with_high_finding_is_not_zero(self):
        high = {"id": "X1", "severity": "high", "title": "高危项"}
        # 核心回归：分数 95 也可能存在 critical/high，不能返回 0。
        self.assertEqual(M._exit_for({"score": 95, "findings": [high]}), M.EXIT_FINDINGS)
        critical = {"id": "X2", "severity": "critical", "title": "严重项"}
        self.assertEqual(M._exit_for({"score": 90, "findings": [critical]}), M.EXIT_FINDINGS)
        # report 结构（findings 在 audit_findings / secrets_findings 下）同样生效。
        self.assertEqual(M._exit_for({"score": 95, "audit_findings": [high]}), M.EXIT_FINDINGS)

    def test_only_info_or_clean_gets_zero(self):
        info = {"id": "I1", "severity": "info"}
        self.assertEqual(M._exit_for({"score": 95, "findings": [info]}), M.EXIT_OK)
        self.assertEqual(M._exit_for({"score": 100, "findings": []}), M.EXIT_OK)

    def test_incomplete_outranks_findings(self):
        item = U.make_incomplete_check("X0", "测试", "读取失败")
        self.assertEqual(M._exit_for({"score": 30, "findings": [item]}), M.EXIT_INCOMPLETE)
        self.assertEqual(M.EXIT_USAGE_ERROR, 2)
        self.assertEqual(M.EXIT_INCOMPLETE, 4)


class RulesConfigTest(unittest.TestCase):
    def test_rules_file_is_loaded_and_merged(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules_file = Path(tmp) / "rules.json"
            rules_file.write_text(json.dumps({
                "version": "1.2.2",
                "rules": {"secrets": [
                    {"id": "SEC001", "severity": "low"},  # 覆盖级别，其余键由内置补齐
                    {"id": "CUS777", "name": "custom", "pattern": "CUSTOM-[0-9]+",
                     "severity": "high", "description": "test"},  # 新增规则
                ]},
            }, ensure_ascii=False), encoding="utf-8")
            with mock.patch.object(SC, "RULES_FILE", rules_file):
                rules, error = SC.load_rules()
        self.assertIsNone(error)
        self.assertEqual(len(rules), 18)
        sec001 = next(r for r in rules if r["id"] == "SEC001")
        self.assertEqual(sec001["severity"], "low")
        self.assertIn("sk-", sec001["pattern"])  # 缺键补齐
        self.assertEqual(sec001["source"], "builtin+config/rules.json")
        custom = next(r for r in rules if r["id"] == "CUS777")
        self.assertEqual(custom["source"], "config/rules.json")

    def test_missing_rules_file_falls_back_to_builtin(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(SC, "RULES_FILE", Path(tmp) / "missing.json"):
                rules, error = SC.load_rules()
        self.assertIsNotNone(error)
        self.assertEqual(len(rules), 17)
        self.assertTrue(all(r["source"] == "builtin" for r in rules))


class ScanLimitsTest(unittest.TestCase):
    def test_max_files_marks_skipped_and_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "scan"
            d.mkdir()
            for i in range(3):
                (d / f"f{i}.env").write_text("SOME=value\n", encoding="utf-8")
            result = SC.scan_secrets(paths=[d], max_files=1, deep=False, quiet=True)
        self.assertEqual(len(result["skipped"]), 2)
        self.assertEqual(result["summary"]["skipped"], 2)
        self.assertTrue(result["summary"]["incomplete"])
        self.assertTrue(any(f.get("incomplete") for f in result["findings"]))

    def test_max_file_size_skips_oversized_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            big = Path(tmp) / "big.env"
            big.write_text("A" * 1000, encoding="utf-8")
            result = SC.scan_secrets(paths=[big], max_file_size=10,
                                     deep=False, quiet=True)
        self.assertTrue(any(s["type"] == "file_too_large" for s in result["skipped"]))
        self.assertTrue(result["summary"]["incomplete"])


class LifecycleCheckTest(unittest.TestCase):
    def test_plaintext_credentials_are_flagged(self):
        config = {
            "gateway": {"bind": "loopback", "auth": {"mode": "token", "token": "x" * 40}},
            "models": {"providers": {"openai": {
                "apiKey": "REDACTED-SECRET", "models": []}}},
            "channels": {"feishu": {"enabled": True,
                                    "accounts": {"default": {"token": "cli-secret-123456"}}}},
        }
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(AUDIT, "OPENCLAW_DIR", Path(tmp)), \
                 mock.patch.object(AUDIT, "CONFIG_FILE", Path(tmp) / "openclaw.json"), \
                 mock.patch.object(AUDIT, "load_config_ex", return_value=(config, None)), \
                 mock.patch.object(AUDIT, "load_skill_config_ex", return_value=({}, None)):
                result = AUDIT.run_audit()
        by_id = {f["id"]: f for f in result["findings"]}
        self.assertEqual(by_id["CFG007"]["severity"], "high")
        self.assertEqual(by_id["ACC004"]["severity"], "high")
        self.assertNotIn("REDACTED-SECRET", json.dumps(result, ensure_ascii=False))

    def test_unreadable_config_marks_not_covered(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(AUDIT, "OPENCLAW_DIR", Path(tmp)), \
                 mock.patch.object(AUDIT, "CONFIG_FILE", Path(tmp) / "openclaw.json"), \
                 mock.patch.object(AUDIT, "load_config_ex",
                                   return_value=({}, "配置文件不存在")), \
                 mock.patch.object(AUDIT, "load_skill_config_ex", return_value=({}, None)):
                result = AUDIT.run_audit()
        not_covered = [f for f in result["findings"] if f.get("coverage") == "not_covered"]
        self.assertEqual(len(not_covered), 2)
        self.assertTrue(all("未覆盖" in f["title"] for f in not_covered))


class CliRegressionTest(unittest.TestCase):
    def run_cli(self, args, home):
        env = dict(os.environ)
        env["HOME"] = str(home)
        return subprocess.run([sys.executable, str(SCRIPTS / "main.py")] + args,
                              capture_output=True, text=True, env=env)

    def _home_with_config(self, root):
        home = Path(root)
        (home / ".openclaw").mkdir(parents=True)
        (home / ".openclaw" / "openclaw.json").write_text(
            '{"gateway":{"bind":"loopback","auth":{"mode":"token","token":"'
            + "x" * 40 + '"}}}', encoding="utf-8")
        return home

    def test_scan_list_rules_is_registered(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = self.run_cli(["scan", "--list-rules", "--format", "json"], Path(tmp))
        self.assertEqual(proc.returncode, 0)
        rules = json.loads(proc.stdout)
        self.assertEqual(len(rules), 17)
        self.assertTrue(all("source" in r for r in rules))

    def test_access_devices_and_users_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = self._home_with_config(tmp)
            (home / ".openclaw" / "devices").mkdir()
            (home / ".openclaw" / "devices" / "paired.json").write_text(
                '{"dev1":{"clientId":"client-1","platform":"ios"}}', encoding="utf-8")
            (home / ".openclaw" / "credentials").mkdir()
            (home / ".openclaw" / "credentials" / "feishu-default-allowFrom.json").write_text(
                '{"allowFrom":["ou_1"]}', encoding="utf-8")

            devices = self.run_cli(["access", "devices", "--format", "json"], home)
            self.assertEqual(devices.returncode, 0)
            data = json.loads(devices.stdout)
            self.assertIn("devices", data)
            self.assertNotIn("channels", data)
            self.assertEqual(data["summary"]["total_devices"], 1)

            users = self.run_cli(["access", "users", "--format", "json"], home)
            self.assertEqual(users.returncode, 0)
            data = json.loads(users.stdout)
            self.assertIn("channels", data)
            self.assertNotIn("devices", data)
            self.assertEqual(data["summary"]["total_channels"], 1)

            both = self.run_cli(["access", "list", "--format", "json"], home)
            data = json.loads(both.stdout)
            self.assertIn("devices", data)
            self.assertIn("channels", data)

    def test_access_read_failure_returns_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = self._home_with_config(tmp)
            (home / ".openclaw" / "devices").mkdir()
            (home / ".openclaw" / "devices" / "paired.json").write_text(
                '{"dev1":{"clientId":"client-1","platform":"ios"}}', encoding="utf-8")
            (home / ".openclaw" / "devices" / "pending.json").write_text(
                "{ bad json", encoding="utf-8")
            proc = self.run_cli(["access", "devices", "--format", "json"], home)
        self.assertEqual(proc.returncode, 4)
        data = json.loads(proc.stdout)
        self.assertTrue(data["incomplete"])
        self.assertTrue(data["errors"])

    def test_token_rotate_rejects_short_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = self._home_with_config(tmp)
            config_path = home / ".openclaw" / "openclaw.json"
            before = config_path.read_text(encoding="utf-8")
            for bad in ("0", "-5", "3"):
                proc = self.run_cli(["token", "rotate", "--yes", "--length", bad], home)
                self.assertEqual(proc.returncode, 2, bad)
                self.assertEqual(proc.stdout.strip(), "")
            self.assertEqual(config_path.read_text(encoding="utf-8"), before)

    def test_lang_affects_audit_scan_and_report_titles(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = self._home_with_config(tmp)
            en = self.run_cli(["audit", "--lang", "en"], home)
            zh = self.run_cli(["audit", "--lang", "zh"], home)
            self.assertIn("Security Audit", en.stdout)
            self.assertIn("Security Score", en.stdout)
            self.assertIn("安全审计", zh.stdout)
            self.assertIn("安全评分", zh.stdout)
            scan_en = self.run_cli(["scan", "--lang", "en"], home)
            self.assertIn("Secret Scan Results", scan_en.stdout)
            report_zh = self.run_cli(["report", "--lang", "zh"], home)
            self.assertIn("OpenClaw 安全报告", report_zh.stdout)


if __name__ == "__main__":
    unittest.main()
