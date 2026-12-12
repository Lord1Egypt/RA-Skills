import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from render_result import render_result_html, write_result_panel  # noqa: E402


class ResultPanelTests(unittest.TestCase):
    def sample(self):
        return {
            "product": "LocalShield", "request_id": "abc123", "created_at": "2026-09-05T00:00:00Z",
            "request": {"host_profile": "workbuddy", "action": "send", "destination": "external_partner", "mode": "gate"},
            "input": {"name": "contract.md", "format": "md", "line_count": 3, "sha256": "0123456789abcdef0123456789abcdef"},
            "model": {"backend": "openvino-linear", "requested_device": "AUTO", "selected_device": "CPU", "available_devices": ["CPU", "GPU"]},
            "privacy": {"network_calls": 0, "original_overwritten": False},
            "artifacts": {"sanitized_file": "C:\\safe\\copy.md", "audit_file": "C:\\safe\\audit.json", "sanitized_recheck": {"decision": "PASS", "usable": True}},
            "findings": [{"type": "CN_PHONE", "category": "personal", "severity": "high", "location": {"line": 2, "part": "body.table1.row2.cell2.paragraph1"}, "evidence_preview": "13*******00"}],
            "coverage": {"deterministic_findings": 1, "semantic_findings": 0, "auto_redaction_findings": 1, "manual_review_findings": 0, "unscanned_or_limited": ["complex_embedded_objects"], "note": "PASS 仅表示当前检测规则范围内复检通过。"},
            "decision": "BLOCK", "effective_decision": "BLOCK", "risk_level": "high", "risk_score": 8.5,
            "next_action": "use_sanitized_copy_or_request_policy_exception", "warnings": [],
        }

    def test_render_contains_summary_and_escapes_untrusted_text(self):
        result = self.sample()
        result["warnings"] = ["<script>alert('x')</script>"]
        rendered = render_result_html(result)
        self.assertIn("BLOCK", rendered)
        self.assertIn("CN_PHONE", rendered)
        self.assertIn("13*******00", rendered)
        self.assertIn("&lt;script&gt;alert(&#x27;x&#x27;)&lt;/script&gt;", rendered)
        self.assertNotIn("<script>alert", rendered)
        self.assertNotIn("13800138000", rendered)

    def test_render_shows_precise_part_and_coverage_labels(self):
        rendered = render_result_html(self.sample())
        self.assertIn("body.table1.row2.cell2.paragraph1", rendered)
        self.assertIn("中国大陆手机号", rendered)
        self.assertIn("扫描覆盖", rendered)
        self.assertIn("当前检测规则范围内复检通过", rendered)
        self.assertNotIn("['CPU']", rendered)

    def test_write_panel_is_self_contained(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "decision_result.html"
            path = write_result_panel(self.sample(), output)
            self.assertEqual(path, output.resolve())
            content = output.read_text(encoding="utf-8")
            self.assertIn("Content-Security-Policy", content)
            self.assertTrue(content.startswith("<!DOCTYPE html>"))

    def test_fixed_entry_renders_real_result(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        environment = os.environ.copy()
        environment["LOCALSHIELD_PYTHON"] = sys.executable
        environment["LOCALSHIELD_SERVER_URL"] = f"http://127.0.0.1:{port}"
        process = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "scripts" / "run.ps1"),
             "-InputPath", str(ROOT / "examples" / "risky_contract.md"), "-Action", "send", "-Destination", "external_partner",
             "-Mode", "gate", "-Policy", "workbuddy_contract_policy", "-Device", "AUTO", "-RenderHtml", "-Compact", "-SkipEnvironmentInstall"],
            cwd=str(ROOT), env=environment, capture_output=True, text=True, encoding="utf-8", timeout=45,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        result = json.loads(process.stdout)
        panel = Path(result["artifacts"]["result_panel_html"])
        self.assertTrue(panel.exists())
        self.assertIn("LocalShield 决策结果面板", panel.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
