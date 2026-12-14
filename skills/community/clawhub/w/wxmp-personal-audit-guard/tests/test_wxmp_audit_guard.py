#!/usr/bin/env python3
"""wxmp-personal-audit-guard 自动化测试与商业发布合规门禁套件。"""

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
SCAN_SCRIPT = PACKAGE_ROOT / "scripts" / "wxmp_audit_guard.py"
RULES_DIR = PACKAGE_ROOT / "rules"
MANIFEST_PATH = PACKAGE_ROOT / "manifest.json"
DEMO_PROJECT = PACKAGE_ROOT / "examples" / "demo_risky_miniprogram"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCAN_SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestWxmpRulesAndCompliance(unittest.TestCase):
    """校验 3 份规则 JSON、manifest 契约、零联网模块及全包脱敏边界。"""

    def test_rules_files_valid(self) -> None:
        cats = json.loads((RULES_DIR / "personal_categories_2026.json").read_text(encoding="utf-8"))
        words = json.loads((RULES_DIR / "sensitive_words_replace.json").read_text(encoding="utf-8"))
        privacy = json.loads((RULES_DIR / "wx_privacy_api_map.json").read_text(encoding="utf-8"))

        self.assertGreaterEqual(len(cats["recommended_free_categories"]), 5)
        self.assertGreaterEqual(len(cats["blocked_for_personal_subject"]), 4)
        self.assertGreaterEqual(len(words["word_rules"]), 6)
        for r in words["word_rules"]:
            re.compile(r["pattern"])
        self.assertGreaterEqual(len(privacy["privacy_apis"]), 20)

    def test_manifest_contract(self) -> None:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertEqual(manifest["id"], "wxmp-personal-audit-guard")
        self.assertEqual(manifest["version"], "1.0.0")
        self.assertTrue(manifest["runtime"]["offline_only"])
        self.assertEqual(manifest["runtime"]["dependencies"], [])
        perms = manifest["permissions"]
        self.assertFalse(perms["network"])
        self.assertFalse(perms["external_api_keys"])
        self.assertFalse(perms["telemetry"])
        for plat in ("workbuddy", "skillhub", "red-skill", "clawhub", "agent-skills-v1"):
            self.assertIn(plat, manifest["compatibility"])

    def test_zero_network_imports(self) -> None:
        tree = ast.parse(SCAN_SCRIPT.read_text(encoding="utf-8"))
        forbidden = {"urllib", "http", "socket", "requests", "httpx", "aiohttp", "ftplib", "smtplib"}
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertEqual(imported & forbidden, set())

    def test_package_sanitization_no_real_appid_or_private_path(self) -> None:
        private_path_re = re.compile("/" + "Users/[A-Za-z0-9_.-]+")
        real_appid_re = re.compile(r"\bwx[0-9a-f]{16}\b")
        banned_claims = [
            "100% " + "过审",
            "100%" + "过审",
            "100% " + "必过",
            "保证" + "过审",
        ]
        for path in PACKAGE_ROOT.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.resolve() == Path(__file__).resolve():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            self.assertIsNone(private_path_re.search(text), f"发现私有路径: {path}")
            self.assertIsNone(real_appid_re.search(text), f"发现疑似真实微信 AppID: {path}")
            for claim in banned_claims:
                self.assertNotIn(claim, text, f"发现禁止绝对化承诺 '{claim}': {path}")


class TestWxmpScannerBehavior(unittest.TestCase):
    """校验高危 Demo 召回、隐私反推准确性、合规纯本地工程零误报与孤儿页检查。"""

    def test_risky_demo_full_recall_and_privacy_reverse_map(self) -> None:
        proc = run_cli("--project", str(DEMO_PROJECT), "--format", "json", "--fail-on", "blocker")
        self.assertEqual(proc.returncode, 2)
        report = json.loads(proc.stdout)
        self.assertEqual(report["verdict"], "BLOCKED")
        self.assertTrue(report["estimated_has_ai"])

        rule_ids = {f["rule_id"] for f in report["findings"]}
        expected = {"CFG-001", "CFG-002", "WX-AI-001", "WX-AI-002", "WX-AI-003", "WX-PAY-001", "WX-PRV-001", "WX-UX-001", "WX-NET-001", "WX-NET-002"}
        self.assertTrue(expected.issubset(rule_ids), f"缺失规则命中: {expected - rule_ids}")

        must_apis = {x["api"] for x in report["privacy_guide_reverse_map"]["must_check_in_mp_console"]}
        self.assertEqual(must_apis, {"wx.setClipboardData", "wx.saveImageToPhotosAlbum", "wx.getPhoneNumber"})
        self.assertIn("位置信息", report["privacy_guide_reverse_map"]["do_not_check_unused"])

    def test_clean_offline_tool_miniprogram_passes_with_exact_privacy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.config.json").write_text(
                json.dumps(
                    {
                        "appid": "wx_demo_placeholder_id",
                        "packOptions": {
                            "ignore": [
                                {"type": "folder", "value": "tests"},
                                {"type": "glob", "value": "**/*.md"},
                            ]
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (root / "app.json").write_text(
                json.dumps(
                    {
                        "pages": ["pages/calc/calc"],
                        "window": {"navigationBarTitleText": "日常费用离线计算器"},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (root / "README.md").write_text("# 内部文档已由 packOptions.ignore 排除\n", encoding="utf-8")
            calc_dir = root / "pages" / "calc"
            calc_dir.mkdir(parents=True)
            (calc_dir / "calc.wxml").write_text("<view>纯本地费用测算与核对表</view>\n", encoding="utf-8")
            (calc_dir / "calc.js").write_text(
                "\n".join(
                    [
                        "Page({",
                        "  onCopy() { wx.setClipboardData({ data: '结果摘要' }); },",
                        "  onSharePoster(path) { wx.showShareImageMenu({ path }); }",
                        "});",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            proc = run_cli("--project", str(root), "--format", "json", "--fail-on", "warning")
            self.assertEqual(proc.returncode, 0, f"合规纯本地工具不应误报: {proc.stdout}")
            report = json.loads(proc.stdout)
            self.assertEqual(report["verdict"], "PASS")
            self.assertFalse(report["estimated_has_ai"])
            self.assertEqual(report["summary"]["total_findings"], 0)
            must_items = report["privacy_guide_reverse_map"]["must_check_in_mp_console"]
            self.assertEqual(len(must_items), 1)
            self.assertEqual(must_items[0]["api"], "wx.setClipboardData")

    def test_orphan_and_missing_page_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.config.json").write_text(json.dumps({"appid": "wx_demo_placeholder"}), encoding="utf-8")
            (root / "app.json").write_text(json.dumps({"pages": ["pages/missing/missing"]}), encoding="utf-8")
            orphan = root / "pages" / "legacy"
            orphan.mkdir(parents=True)
            (orphan / "legacy.wxml").write_text("<view>旧页面</view>", encoding="utf-8")

            proc = run_cli("--project", str(root), "--format", "json", "--fail-on", "blocker")
            self.assertEqual(proc.returncode, 2)
            rule_ids = {f["rule_id"] for f in json.loads(proc.stdout)["findings"]}
            self.assertIn("CFG-003", rule_ids)
            self.assertIn("CFG-004", rule_ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)
