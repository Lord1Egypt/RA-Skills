#!/usr/bin/env python3
"""multiplatform-rsi-sanitize-kit 自动化测试与商业发布合规门禁套件。"""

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
SANITIZE_SCRIPT = PACKAGE_ROOT / "scripts" / "publish_sanitize_gate.py"
RSI_SCRIPT = PACKAGE_ROOT / "scripts" / "rsi_72h_judge.py"
MANIFEST_PATH = PACKAGE_ROOT / "manifest.json"
DIRTY_DRAFT = PACKAGE_ROOT / "examples" / "sample_dirty_draft.md"
SAMPLE_CSV = PACKAGE_ROOT / "examples" / "sample_rsi_metrics.csv"


def run_py(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestKitComplianceAndManifest(unittest.TestCase):
    """校验 manifest 契约、AST 零联网模块与全包脱敏边界。"""

    def test_manifest_contract(self) -> None:
        m = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertEqual(m["id"], "multiplatform-rsi-sanitize-kit")
        self.assertEqual(m["version"], "1.0.0")
        self.assertTrue(m["runtime"]["offline_only"])
        self.assertEqual(m["runtime"]["dependencies"], [])
        perms = m["permissions"]
        self.assertFalse(perms["network"])
        self.assertFalse(perms["external_api_keys"])
        self.assertFalse(perms["telemetry"])
        for plat in ("workbuddy", "skillhub", "red-skill", "clawhub", "agent-skills-v1"):
            self.assertIn(plat, m["compatibility"])

    def test_zero_network_imports_both_scripts(self) -> None:
        forbidden = {"urllib", "http", "socket", "requests", "httpx", "aiohttp", "ftplib", "smtplib"}
        for script in (SANITIZE_SCRIPT, RSI_SCRIPT):
            tree = ast.parse(script.read_text(encoding="utf-8"))
            imported: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imported.add(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported.add(node.module.split(".")[0])
            self.assertEqual(imported & forbidden, set(), f"{script.name} 包含禁止的网络导入")

    def test_package_sanitization_and_no_absolute_claims(self) -> None:
        mac_private_re = re.compile("/" + "Users/[A-Za-z0-9_.-]+")
        banned_claims = ["保证" + "爆款", "100% " + "涨粉", "100%" + "爆款"]
        for path in PACKAGE_ROOT.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.resolve() == Path(__file__).resolve():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            self.assertIsNone(mac_private_re.search(text), f"发现私有 macOS 路径: {path}")
            for claim in banned_claims:
                self.assertNotIn(claim, text, f"发现绝对化禁止承诺 '{claim}': {path}")


class TestSanitizeGate(unittest.TestCase):
    """校验发稿前脱敏阻断、密钥打码、公报味评分、无源裸数字与自定义词表。"""

    def test_dirty_draft_blocked_and_redacted(self) -> None:
        proc = run_py(SANITIZE_SCRIPT, "--input", str(DIRTY_DRAFT), "--format", "json", "--fail-on", "blocker")
        self.assertEqual(proc.returncode, 2)
        report = json.loads(proc.stdout)
        self.assertEqual(report["verdict"], "BLOCKED")
        rule_ids = {x["rule_id"] for x in report["security_issues"]}
        self.assertTrue({"SAN-PATH-001", "SAN-NET-001", "SAN-KEY-001", "SAN-PII-001"}.issubset(rule_ids))
        # 确保明文密钥在报告中自动打码
        self.assertNotIn("REDACTED-SECRET", proc.stdout)
        self.assertIn("***REDACTED***", proc.stdout)
        # 确保公报黑话和无源裸数字都被捕获
        self.assertGreaterEqual(report["summary"]["total_jargon_hits"], 6)
        self.assertGreaterEqual(report["summary"]["unsourced_number_count"], 1)

    def test_clean_draft_passes_and_custom_deny_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "clean.md"
            draft.write_text(
                "# 2026年12月实测：开启缓存后接口账单变化\n\n"
                "在 2026 年本地 50 次测试样本里，开启缓存后单次请求费用从 0.20 元降到 0.08 元。\n"
                "示例占位配置：YOUR_API_KEY，测试域名：api.example.invalid。\n",
                encoding="utf-8",
            )
            proc = run_py(SANITIZE_SCRIPT, "--input", str(draft), "--format", "json", "--fail-on", "warning")
            self.assertEqual(proc.returncode, 0, f"干净硬核草稿不应误报: {proc.stdout}")
            self.assertEqual(json.loads(proc.stdout)["verdict"], "PASS")

            # 追加用户自定义敏感词后应阻断
            deny_file = root / "deny.txt"
            deny_file.write_text("ProjectSecretCode\n", encoding="utf-8")
            draft.write_text(draft.read_text(encoding="utf-8") + "内部代号 ProjectSecretCode。\n", encoding="utf-8")
            proc2 = run_py(
                SANITIZE_SCRIPT,
                "--input",
                str(draft),
                "--custom-deny",
                str(deny_file),
                "--format",
                "json",
                "--fail-on",
                "blocker",
            )
            self.assertEqual(proc2.returncode, 2)
            r2 = json.loads(proc2.stdout)
            self.assertEqual(r2["verdict"], "BLOCKED")
            self.assertIn("SAN-CUSTOM-001", {x["rule_id"] for x in r2["security_issues"]})


class TestRsi72hJudge(unittest.TestCase):
    """校验 72h RSI 分轨裁定、渠道别名归一化与幂等去重入账。"""

    def test_multiplatform_verdicts_and_idempotent_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.jsonl"

            # 第 1 次导入：全部新增
            p1 = run_py(RSI_SCRIPT, "--input", str(SAMPLE_CSV), "--ledger", str(ledger), "--format", "json")
            self.assertEqual(p1.returncode, 0, p1.stderr)
            r1 = json.loads(p1.stdout)
            self.assertEqual(r1["summary"]["added_rows"], 6)
            self.assertEqual(r1["summary"]["skipped_duplicates"], 0)
            self.assertEqual(r1["summary"]["total_records"], 6)

            verdicts_by_id = {x["content_id"]: x["verdict"] for x in r1["judged_records"]}
            self.assertEqual(verdicts_by_id["dy-20261201-01"], "SCALE")
            self.assertEqual(verdicts_by_id["xhs-20261202-01"], "SCALE")
            self.assertEqual(verdicts_by_id["sku-demo-01"], "SCALE")
            self.assertEqual(verdicts_by_id["wx-20261203-01"], "KILL")
            self.assertEqual(verdicts_by_id["bili-20261205-01"], "KILL")
            self.assertEqual(verdicts_by_id["x-20261204-01"], "OBSERVING_24H")

            # 第 2 次重复导入同文件：必须幂等 100% 跳过，不重复膨胀账本
            p2 = run_py(RSI_SCRIPT, "--input", str(SAMPLE_CSV), "--ledger", str(ledger), "--format", "json")
            self.assertEqual(p2.returncode, 0)
            r2 = json.loads(p2.stdout)
            self.assertEqual(r2["summary"]["added_rows"], 0)
            self.assertEqual(r2["summary"]["skipped_duplicates"], 6)
            self.assertEqual(r2["summary"]["total_records"], 6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
