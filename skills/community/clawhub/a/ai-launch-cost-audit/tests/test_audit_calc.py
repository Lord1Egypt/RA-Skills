#!/usr/bin/env python3
"""ai-launch-cost-audit 确定性算账与验收门禁单元测试。"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import audit_calc  # noqa: E402


class TestAuditCalc(unittest.TestCase):
    def test_case_01_high_rework_triggers_conditional(self):
        cfg = json.loads((ROOT / "examples" / "case_01_agent_routing.json").read_text(encoding="utf-8"))
        res = audit_calc.evaluate_project(cfg)
        self.assertEqual(res["audit_summary"]["score"], 93)
        self.assertEqual(res["audit_summary"]["blockers_failed"], [])
        # 虽然 4 项红线全过，但人工返工占比超过 40%，应精准落入 CONDITIONAL 提醒
        self.assertGreater(res["cost_summary"]["rework_share_pct"], 40.0)
        self.assertEqual(res["audit_summary"]["verdict"], "CONDITIONAL")

    def test_case_02_missing_blockers_triggers_blocked(self):
        cfg = json.loads((ROOT / "examples" / "case_02_lowcode_exit.json").read_text(encoding="utf-8"))
        res = audit_calc.evaluate_project(cfg)
        self.assertEqual(res["audit_summary"]["verdict"], "BLOCKED")
        self.assertEqual(len(res["audit_summary"]["blockers_failed"]), 4)
        self.assertGreater(res["cost_summary"]["monthly_rework_cost"], res["cost_summary"]["monthly_token_cost"])

    def test_ready_project_passes_all_gates(self):
        cfg = {
            "project_name": "高合格率文档提取",
            "currency": "CNY",
            "daily_requests": 5000,
            "avg_input_tokens": 2000,
            "avg_output_tokens": 400,
            "cache_hit_rate": 0.6,
            "retry_multiplier": 1.05,
            "input_price_per_1m": 4.0,
            "output_price_per_1m": 16.0,
            "cached_input_price_per_1m": 1.0,
            "pass_rate": 0.995,
            "human_rework_cost_per_fail": 1.0,
            "checklist": {k: True for k, _, _, _ in audit_calc.CHECKLIST_SPEC},
        }
        res = audit_calc.evaluate_project(cfg)
        self.assertEqual(res["audit_summary"]["score"], 100)
        self.assertEqual(res["audit_summary"]["verdict"], "READY")
        self.assertLess(res["cost_summary"]["rework_share_pct"], 40.0)

    def test_markdown_rendering(self):
        cfg = json.loads((ROOT / "examples" / "case_01_agent_routing.json").read_text(encoding="utf-8"))
        md = audit_calc.render_markdown(audit_calc.evaluate_project(cfg))
        self.assertIn("每合格产出真实单价", md)
        self.assertIn("隐性返工预警", md)

    def test_manifest_compatibility_version_and_security_audit(self):
        """校验 manifest.json 合法性、与 SKILL.md 版本一致性、零联网权限声明及脱敏/防黑话安检。"""
        import importlib.util
        import re

        manifest_path = ROOT / "manifest.json"
        skill_path = ROOT / "SKILL.md"
        self.assertTrue(manifest_path.exists(), "缺少 manifest.json")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        skill_text = skill_path.read_text(encoding="utf-8")

        # 1. 必填字段与生态兼容声明
        for field in ("id", "name", "version", "author", "description", "triggers", "permissions", "entry", "scripts"):
            self.assertIn(field, manifest, f"manifest.json 缺少字段: {field}")
            self.assertTrue(manifest[field], f"manifest.json 字段为空: {field}")

        for eco in ("red-skill", "workbuddy", "skillhub", "clawhub"):
            self.assertIn(eco, manifest.get("compatibility", []), f"未声明兼容生态: {eco}")

        # 2. 与 SKILL.md frontmatter 的 name / version 精确一致
        fm_match = re.match(r"^---\n(.*?)\n---", skill_text, re.DOTALL)
        self.assertIsNotNone(fm_match, "SKILL.md 缺少 YAML frontmatter")
        fm = fm_match.group(1)
        self.assertIn(f"name: {manifest['id']}", fm)
        self.assertIn(f"version: {manifest['version']}", fm)

        # 3. 入口、脚本与示例路径全部真实存在
        self.assertTrue((ROOT / manifest["entry"]).exists())
        for sc in manifest["scripts"]:
            self.assertTrue((ROOT / sc["path"]).exists(), f"脚本不存在: {sc['path']}")
        for ex in manifest.get("examples", []):
            self.assertTrue((ROOT / ex).exists(), f"示例不存在: {ex}")

        # 4. 权限零联网/零外部密钥/零遥测硬约束
        perms = manifest["permissions"]
        self.assertIs(perms.get("network"), False)
        self.assertIs(perms.get("external_api_keys"), False)
        self.assertIs(perms.get("telemetry"), False)

        # 5. 调用统一脱敏与防内部黑话扫描器全包校验
        orch_path = ROOT.parents[2] / "tools" / "multi-platform-orchestrator.py"
        spec = importlib.util.spec_from_file_location("_skill_test_orch", orch_path)
        orch = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(orch)

        texts = {
            "manifest_json": manifest_path.read_text(encoding="utf-8"),
            "skill_md": skill_text,
        }
        self.assertEqual(orch.sanitize_audit(texts), [], "Skill 包命中隐私/凭据脱敏规则")
        self.assertEqual(orch.jargon_lint(texts), [], "Skill 包命中内部公报黑话")


if __name__ == "__main__":
    unittest.main()
