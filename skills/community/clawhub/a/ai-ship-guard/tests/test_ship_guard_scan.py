#!/usr/bin/env python3
"""ai-ship-guard 自动化测试与商业发布合规门禁套件。"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
SCAN_SCRIPT = PACKAGE_ROOT / "scripts" / "ship_guard_scan.py"
RULES_PATH = PACKAGE_ROOT / "rules" / "safety_rules_v1.json"
MANIFEST_PATH = PACKAGE_ROOT / "manifest.json"
DEMO_REPO = PACKAGE_ROOT / "examples" / "demo_vulnerable_app"
DEMO_DIFF = PACKAGE_ROOT / "examples" / "sample_ai_fake_green.patch.txt"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    """以子进程方式调用扫描 CLI（纯本地、无 shell=True）。"""
    return subprocess.run(
        [sys.executable, str(SCAN_SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestShipGuardRulesAndManifest(unittest.TestCase):
    """校验规则库完整性、manifest 契约、零联网权限与全包脱敏边界。"""

    def test_ruleset_integrity(self) -> None:
        data = json.loads(RULES_PATH.read_text(encoding="utf-8"))
        rules = data["rules"]
        self.assertGreaterEqual(len(rules), 30, "规则库至少应包含 30 条核心规则")
        categories = {r["category"] for r in rules}
        self.assertEqual(
            categories,
            {"secret_leak", "fake_green_test", "destructive_ops", "auth_backdoor"},
        )
        seen_ids: set[str] = set()
        for r in rules:
            self.assertNotIn(r["id"], seen_ids, f"重复规则 ID: {r['id']}")
            seen_ids.add(r["id"])
            re.compile(r["pattern"])
            self.assertTrue(r["fix_prompt"].strip(), f"缺少修复指令模板: {r['id']}")

    def test_manifest_offline_and_compatibility_contract(self) -> None:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertEqual(manifest["id"], "ai-ship-guard")
        self.assertEqual(manifest["version"], "1.0.0")
        self.assertTrue(manifest["runtime"]["offline_only"])
        self.assertEqual(manifest["runtime"]["dependencies"], [])
        perms = manifest["permissions"]
        self.assertFalse(perms["network"])
        self.assertFalse(perms["external_api_keys"])
        self.assertFalse(perms["telemetry"])
        self.assertTrue(perms["offline_only"])
        for platform in ("workbuddy", "skillhub", "red-skill", "clawhub", "agent-skills-v1"):
            self.assertIn(platform, manifest["compatibility"])

    def test_zero_network_imports_in_scanner(self) -> None:
        tree = ast.parse(SCAN_SCRIPT.read_text(encoding="utf-8"))
        forbidden = {"urllib", "http", "socket", "requests", "httpx", "aiohttp", "ftplib", "smtplib"}
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertEqual(imported & forbidden, set(), f"检测到禁止的网络模块导入: {imported & forbidden}")

    def test_package_sanitization_and_no_absolute_claims(self) -> None:
        # 使用分段拼接构造敏感模式，避免测试文件自身包含真实敏感字面量
        private_path_re = re.compile("/" + "Users/[A-Za-z0-9_.-]+")
        banned_claims = [
            "100% " + "过审",
            "100%" + "过审",
            "100% " + "无漏洞",
            "100%" + "无漏洞",
            "保证" + "爆款",
        ]
        for path in PACKAGE_ROOT.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.resolve() == Path(__file__).resolve():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            self.assertIsNone(private_path_re.search(text), f"发现私有本机路径泄露: {path}")
            for claim in banned_claims:
                self.assertNotIn(claim, text, f"发现禁止的绝对化承诺 '{claim}': {path}")


class TestShipGuardScannerBehavior(unittest.TestCase):
    """校验四维漏洞召回、密钥打码、降误报白名单、真实 Git Diff 假绿捕获与退出码。"""

    def test_demo_repo_and_diff_full_recall_and_redaction(self) -> None:
        proc = run_cli(
            "--repo",
            str(DEMO_REPO),
            "--diff-file",
            str(DEMO_DIFF),
            "--format",
            "json",
            "--fail-on",
            "blocker",
        )
        self.assertEqual(proc.returncode, 2, f"存在红灯时应返回退出码 2，实际 stderr={proc.stderr}")
        report = json.loads(proc.stdout)
        self.assertEqual(report["verdict"], "BLOCKED")

        rule_ids = {f["rule_id"] for f in report["findings"]}
        expected_ids = {"SEC-001", "SEC-008", "DST-001", "DST-003", "DST-005", "AUTH-001", "AUTH-002", "FGT-001", "FGT-002", "FGT-003", "FGT-005"}
        self.assertTrue(expected_ids.issubset(rule_ids), f"缺失预期规则命中: {expected_ids - rule_ids}")

        # 确认疑似密钥已中段打码，绝不在输出中回显完整明文
        self.assertNotIn("REDACTED-SECRET", proc.stdout)
        self.assertIn("***REDACTED***", proc.stdout)

        # 确认带 requireAdmin 的安全路由未被误报
        auth2_lines = [f["line"] for f in report["findings"] if f["rule_id"] == "AUTH-002"]
        self.assertEqual(auth2_lines, [13], "仅第 13 行裸路由应报警，第 19 行带 requireAdmin 路由不得误报")

    def test_placeholder_whitelist_no_false_positive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "safe_app.py").write_text(
                "\n".join(
                    [
                        'import os',
                        'OPENAI_KEY = os.environ.get("OPENAI_API_KEY", "YOUR_OPENAI_API_KEY")',
                        'DB_URL = "postgresql://user:REPLACE_ME@localhost:5432/demo"',
                        'EXAMPLE_SECRET = "EXAMPLE_KEY_1234567890abcdef"',
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            proc = run_cli("--repo", str(root), "--format", "json", "--fail-on", "warning")
            self.assertEqual(proc.returncode, 0, f"纯安全代码不应误报，输出: {proc.stdout}")
            report = json.loads(proc.stdout)
            self.assertEqual(report["verdict"], "PASS")
            self.assertEqual(report["summary"]["total_findings"], 0)

    def test_real_git_diff_catches_deleted_test_and_dropped_assertion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "tester@example.invalid"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Tester"], cwd=repo, check=True)

            tests_dir = repo / "tests"
            tests_dir.mkdir()
            t1 = tests_dir / "test_billing.py"
            t2 = tests_dir / "test_auth.py"
            t1.write_text("def test_charge():\n    assert 10 + 5 == 15\n", encoding="utf-8")
            t2.write_text("def test_admin_only():\n    assert 403 == 403\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)

            # 模拟 AI 删掉一个测试文件，并把另一个测试的断言改成注释
            t2.unlink()
            t1.write_text("def test_charge():\n    # assert 10 + 5 == 15\n    pass\n", encoding="utf-8")

            proc = run_cli("--repo", str(repo), "--git-diff", "--format", "json", "--fail-on", "blocker")
            self.assertEqual(proc.returncode, 2)
            report = json.loads(proc.stdout)
            rule_ids = {f["rule_id"] for f in report["findings"]}
            self.assertIn("FGT-001", rule_ids, "应捕获 git diff 中删除测试文件")
            self.assertIn("FGT-002", rule_ids, "应捕获 git diff 中删除/注释断言")

    def test_inline_ignore_marker_is_counted_and_safe_guard_downgrades_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "cleanup.py").write_text(
                "\n".join(
                    [
                        "import shutil",
                        "def safe_clean(path, dry_run=True):",
                        "    if not dry_run and confirm_action():",
                        "        shutil.rmtree(path)",
                        "DEBUG = True  # ship-guard: ignore",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            proc = run_cli("--repo", str(root), "--format", "json", "--fail-on", "blocker")
            self.assertEqual(proc.returncode, 0, "仅含黄灯时 --fail-on blocker 应返回 0")
            report = json.loads(proc.stdout)
            self.assertEqual(report["verdict"], "WARNING")
            self.assertEqual(report["summary"]["inline_ignore_markers"], 1)
            self.assertEqual(report["summary"]["warning_count"], 1)
            self.assertEqual(report["findings"][0]["rule_id"], "DST-001")
            self.assertEqual(report["findings"][0]["severity"], "warning")


if __name__ == "__main__":
    unittest.main(verbosity=2)
