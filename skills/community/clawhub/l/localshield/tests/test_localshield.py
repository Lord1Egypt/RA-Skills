import json
import sys
import tempfile
import unittest
from pathlib import Path

from docx import Document
import pymupdf as fitz


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from client import _validate_loopback_url  # noqa: E402
from localshield_core import (  # noqa: E402
    Finding,
    LocalShieldEngine,
    LocalShieldError,
    Location,
    error_result,
    evaluate_findings,
    inspect_request,
)
from device_probe import choose_openvino_device  # noqa: E402
from runtime_privacy import disable_openvino_telemetry  # noqa: E402


class LocalShieldCoreTests(unittest.TestCase):
    def request(self, **overrides):
        request = {
            "action": "upload",
            "destination": "external_partner",
            "mode": "gate",
            "policy": "default_policy",
            "generate_sanitized": False,
        }
        request.update(overrides)
        return request

    def test_secret_blocks_and_creates_sanitized_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "config.py"
            raw = "API_KEY = 'REDACTED-SECRET'\nprint('safe')\n"
            source.write_text(raw, encoding="utf-8")
            result = inspect_request(self.request(input_path=str(source), output_dir=temp, generate_sanitized=True), ROOT)
            self.assertEqual(result["decision"], "BLOCK")
            self.assertEqual(result["privacy"]["network_calls"], 0)
            self.assertFalse(result["privacy"]["original_overwritten"])
            self.assertTrue(result["findings"])
            sanitized = Path(result["artifacts"]["sanitized_file"])
            self.assertTrue(sanitized.exists())
            self.assertNotIn("REDACTED-SECRET", sanitized.read_text(encoding="utf-8"))
            self.assertEqual(result["artifacts"]["sanitized_recheck"]["decision"], "PASS")
            self.assertEqual(source.read_text(encoding="utf-8"), raw)
            audit = Path(result["artifacts"]["audit_file"])
            self.assertTrue(audit.exists())
            audit_payload = json.loads(audit.read_text(encoding="utf-8"))
            self.assertEqual(audit_payload["request_id"], result["request_id"])

    def test_text_redaction_uses_equal_length_asterisks(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "notes.md"
            raw = "联系人电话 13800138000\nAPI_KEY = 'REDACTED-SECRET'\n"
            source.write_text(raw, encoding="utf-8")
            result = inspect_request(self.request(input_path=str(source), output_dir=temp, generate_sanitized=True), ROOT)
            sanitized = Path(result["artifacts"]["sanitized_file"])
            original_lines = raw.splitlines()
            sanitized_lines = sanitized.read_text(encoding="utf-8").splitlines()
            self.assertEqual([len(line) for line in sanitized_lines], [len(line) for line in original_lines])
            self.assertIn("*" * 11, sanitized_lines[0])
            self.assertNotIn("13800138000", sanitized_lines[0])
            self.assertNotIn("REDACTED-SECRET", sanitized_lines[1])
            self.assertEqual(source.read_text(encoding="utf-8"), raw)

    def test_text_output_preserves_bom_and_crlf(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "config.txt"
            raw = "API_KEY=REDACTED-SECRET\r\n公开配置\r\n"
            source.write_bytes(raw.encode("utf-8-sig"))
            result = inspect_request(self.request(input_path=str(source), output_dir=temp, generate_sanitized=True), ROOT)
            sanitized = Path(result["artifacts"]["sanitized_file"])
            output = sanitized.read_bytes()
            self.assertTrue(output.startswith(b"\xef\xbb\xbf"))
            self.assertIn(b"\r\n", output)
            self.assertNotIn(b"REDACTED-SECRET", output)

    def test_clean_text_passes(self):
        result = inspect_request(self.request(text="公开产品介绍\n欢迎使用本地工具。"), ROOT)
        self.assertEqual(result["decision"], "PASS")
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["next_action"], "continue_with_original")
        self.assertIn(result["model"]["backend"], {"python-linear", "openvino-linear"})
        self.assertIn(result["model"]["selected_device"], {"AUTO", "CPU", "GPU", "NPU"})

    def test_audit_mode_does_not_enforce(self):
        result = inspect_request(self.request(text="客户名称：示例客户\n合同金额：人民币 120000 元", mode="audit"), ROOT)
        self.assertEqual(result["decision"], "BLOCK")
        self.assertEqual(result["effective_decision"], "AUDIT")

    def test_inline_personal_data_is_detected(self):
        result = inspect_request(self.request(text="联系人：李某，电话 13800138000", action="send"), ROOT)
        self.assertIn(result["decision"], {"WARN", "BLOCK"})
        types = {finding["type"] for finding in result["findings"]}
        self.assertIn("CN_PHONE", types)

    def test_allowlist_does_not_skip_other_values_on_same_line(self):
        result = inspect_request(self.request(text="联系人 test@example.com，电话 13800138000", action="send"), ROOT)
        types = {finding["type"] for finding in result["findings"]}
        self.assertNotIn("EMAIL", types)
        self.assertIn("CN_PHONE", types)

    def test_allowlist_requires_exact_match(self):
        for text, finding_type in (
            ("contact attacker@example.com.evil", "EMAIL"),
            ("API_KEY=not_example_api_key_12345", "GENERIC_TOKEN"),
        ):
            result = inspect_request(self.request(text=text), ROOT)
            self.assertIn(finding_type, {finding["type"] for finding in result["findings"]})

    def test_destination_is_validated_in_core(self):
        with self.assertRaises(LocalShieldError) as context:
            inspect_request(self.request(text="内部项目：Aurora", destination="not-a-destination"), ROOT)
        self.assertEqual(context.exception.code, "INVALID_DESTINATION")

    def test_image_only_pdf_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "image-only.pdf"
            source_doc = fitz.open()
            source_page = source_doc.new_page(width=20, height=20)
            image = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 10, 10), 0).tobytes("png")
            source_page.insert_image(source_page.rect, stream=image)
            source_doc.save(source)
            source_doc.close()
            with self.assertRaises(LocalShieldError) as context:
                inspect_request(self.request(input_path=str(source)), ROOT)
            self.assertEqual(context.exception.code, "PDF_TEXT_UNAVAILABLE")

    def test_pdf_sanitization_preserves_pdf_format_and_pages(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "quotation.pdf"
            source_doc = fitz.open()
            first = source_doc.new_page(width=300, height=200)
            first.insert_text((40, 60), "Contact phone 13800138000", fontsize=12)
            second = source_doc.new_page(width=420, height=240)
            second.insert_text((40, 60), "Public quotation", fontsize=12)
            source_doc.save(source)
            source_doc.close()
            original_doc = fitz.open(source)
            original_sizes = [(page.rect.width, page.rect.height) for page in original_doc]
            original_bytes = source.read_bytes()
            original_doc.close()

            result = inspect_request(self.request(
                input_path=str(source),
                output_dir=temp,
                generate_sanitized=True,
                action="send",
                destination="external_partner",
            ), ROOT)
            sanitized = Path(result["artifacts"]["sanitized_file"])
            self.assertEqual(sanitized.suffix.lower(), ".pdf")
            self.assertEqual(result["artifacts"]["sanitized_artifact_kind"], "pdf")
            self.assertEqual(result["artifacts"]["sanitized_recheck"]["decision"], "PASS")
            sanitized_doc = fitz.open(sanitized)
            self.assertEqual(sanitized_doc.page_count, 2)
            self.assertEqual([(page.rect.width, page.rect.height) for page in sanitized_doc], original_sizes)
            sanitized_text = "\n".join(page.get_text("text") for page in sanitized_doc)
            sanitized_doc.close()
            self.assertNotIn("13800138000", sanitized_text)
            self.assertIn("*" * 11, sanitized_text)
            self.assertEqual(source.read_bytes(), original_bytes)

    def test_external_policy_path_is_rejected(self):
        with self.assertRaises(LocalShieldError) as context:
            inspect_request(self.request(text="公开内容", policy_path=str(Path(tempfile.gettempdir()) / "policy.json")), ROOT)
        self.assertEqual(context.exception.code, "POLICY_OUTSIDE_ROOT")

    def test_unsupported_format_returns_expected_error(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "archive.bin"
            source.write_bytes(b"not supported")
            with self.assertRaises(LocalShieldError) as context:
                inspect_request(self.request(input_path=str(source)), ROOT)
            self.assertEqual(context.exception.code, "UNSUPPORTED_FORMAT")

    def test_workbuddy_policy_blocks_bank_account(self):
        result = inspect_request(self.request(
            text="合同编号：WB-2026-001\n收款账户：6222021234567890123",
            policy="workbuddy_contract_policy",
            host_profile="workbuddy",
            action="send",
            destination="external_partner",
        ), ROOT)
        self.assertEqual(result["decision"], "BLOCK")
        self.assertEqual(result["request"]["host_profile"], "workbuddy")
        self.assertIn("BANK_ACCOUNT", {finding["type"] for finding in result["findings"]})

    def test_deterministic_identity_rules_and_metric_scopes(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "identity.docx"
            document = Document()
            table = document.add_table(rows=4, cols=2)
            for row_index, values in enumerate([
                ("供应商名称", "示例科技有限公司"),
                ("统一社会信用代码", "91500105MA7X8K2Q4T"),
                ("证书编号", "QX-2025-0416"),
                ("银行账号", "6222000000000001"),
            ]):
                table.cell(row_index, 0).text = values[0]
                table.cell(row_index, 1).text = values[1]
            document.save(source)
            result = inspect_request(self.request(
                input_path=str(source),
                output_dir=temp,
                policy="workbuddy_contract_policy",
                action="send",
                destination="external_partner",
                generate_sanitized=True,
            ), ROOT)
            finding_types = {item["type"] for item in result["findings"]}
            self.assertTrue({"BANK_ACCOUNT", "UNIFIED_SOCIAL_CREDIT_CODE", "CERTIFICATE_IDENTIFIER"} <= finding_types)
            self.assertEqual(result["analysis_metrics"]["input_finding_count"], len(result["findings"]))
            self.assertEqual(result["analysis_metrics"]["input_risk_score"], result["risk_score"])
            sanitized_doc = Document(result["artifacts"]["sanitized_file"])
            sanitized_rows = [[cell.text for cell in row.cells] for row in sanitized_doc.tables[0].rows]
            self.assertEqual([row[0] for row in sanitized_rows], ["供应商名称", "统一社会信用代码", "证书编号", "银行账号"])
            sanitized_text = " ".join(" ".join(row) for row in sanitized_rows)
            self.assertNotIn("91500105MA7X8K2Q4T", sanitized_text)
            self.assertNotIn("QX-2025-0416", sanitized_text)
            self.assertNotIn("6222000000000001", sanitized_text)
            recheck = result["artifacts"]["sanitized_recheck"]
            self.assertEqual(recheck["post_sanitization_finding_count"], 0)
            self.assertEqual(recheck["finding_output_consistency"]["status"], "PASS")
            self.assertEqual(recheck["failed_redaction_finding_count"], 0)

    def test_device_selection_falls_back_without_requested_npu(self):
        selection = choose_openvino_device("NPU", ["CPU", "GPU.0"])
        self.assertEqual(selection["compile_device"], "CPU")
        self.assertTrue(selection["fallback"])

    def test_auto_device_priority_uses_detected_accelerators(self):
        selection = choose_openvino_device("AUTO", ["CPU", "GPU.0", "NPU"])
        self.assertEqual(selection["compile_device"], "AUTO")
        self.assertEqual(selection["priority"], ["NPU", "GPU", "CPU"])

    def test_docx_table_and_header_are_detected_and_sanitized(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "contract.docx"
            document = Document()
            document.add_paragraph("公开合同封面")
            table = document.add_table(rows=1, cols=1)
            table.cell(0, 0).text = "收款账户：6222021234567890123"
            document.sections[0].header.paragraphs[0].text = "联系人电话 13800138000"
            document.save(source)
            original = source.read_bytes()

            result = inspect_request(self.request(
                input_path=str(source),
                output_dir=temp,
                generate_sanitized=True,
                policy="workbuddy_contract_policy",
                action="send",
            ), ROOT)
            self.assertEqual(result["decision"], "BLOCK")
            self.assertIn("BANK_ACCOUNT", {item["type"] for item in result["findings"]})
            self.assertIn("CN_PHONE", {item["type"] for item in result["findings"]})
            sanitized = Path(result["artifacts"]["sanitized_file"])
            sanitized_doc = Document(sanitized)
            sanitized_text = "\n".join(
                [paragraph.text for paragraph in sanitized_doc.paragraphs]
                + [cell.text for table in sanitized_doc.tables for row in table.rows for cell in row.cells]
                + [paragraph.text for paragraph in sanitized_doc.sections[0].header.paragraphs]
            )
            self.assertNotIn("6222021234567890123", sanitized_text)
            self.assertNotIn("13800138000", sanitized_text)
            self.assertEqual(len(sanitized_doc.tables[0].cell(0, 0).text), len("收款账户：6222021234567890123"))
            self.assertEqual(len(sanitized_doc.sections[0].header.paragraphs[0].text), len("联系人电话 13800138000"))
            self.assertEqual(result["artifacts"]["sanitized_recheck"]["decision"], "PASS")
            self.assertEqual(source.read_bytes(), original)

    def test_docx_table_context_detects_quote_fields_and_keeps_labels(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "quotation.docx"
            document = Document()
            table = document.add_table(rows=3, cols=4)
            values = [
                ["供应商", "重庆云盾智安科技有限公司", "客户", "重庆明川数字内容有限公司"],
                ["报价日期", "2026-09-05", "单价", "8800.00"],
                ["合同编号", "LS-20260905-001", "金额", "¥8,800.00"],
            ]
            for row_index, row in enumerate(values):
                for cell_index, value in enumerate(row):
                    table.cell(row_index, cell_index).text = value
            quote_table = document.add_table(rows=2, cols=4)
            for cell_index, value in enumerate(["服务名称", "数量", "单价", "金额"]):
                quote_table.cell(0, cell_index).text = value
            for cell_index, value in enumerate(["OpenVINO部署", "1", "8800.00", "8800.00"]):
                quote_table.cell(1, cell_index).text = value
            document.save(source)

            result = inspect_request(self.request(
                input_path=str(source), output_dir=temp, generate_sanitized=True,
                policy="workbuddy_contract_policy", action="send",
            ), ROOT)
            findings = result["findings"]
            finding_types = {item["type"] for item in findings}
            self.assertTrue({"ORGANIZATION", "FINANCIAL_AMOUNT", "CONTRACT_IDENTIFIER", "SENSITIVE_DATE"} <= finding_types)
            self.assertTrue(all(item["location"].get("part", "").startswith("body.table") for item in findings))
            sanitized_doc = Document(result["artifacts"]["sanitized_file"])
            sanitized_rows = [[cell.text for cell in row.cells] for row in sanitized_doc.tables[0].rows]
            self.assertEqual(sanitized_rows[0][0], "供应商")
            self.assertEqual(sanitized_rows[0][2], "客户")
            self.assertNotIn("云盾智安", " ".join(sum(sanitized_rows, [])))
            self.assertNotIn("8,800.00", " ".join(sum(sanitized_rows, [])))
            quote_rows = [[cell.text for cell in row.cells] for row in sanitized_doc.tables[1].rows]
            self.assertEqual(quote_rows[1][1], "1")
            self.assertEqual(quote_rows[1][2], "*******")
            self.assertEqual(quote_rows[1][3], "*******")
            self.assertEqual(result["artifacts"]["sanitized_recheck"]["decision"], "PASS")
            self.assertEqual(result["coverage"]["manual_review_findings"], 0)

    def test_policy_keyword_masks_only_keyword_span(self):
        with tempfile.TemporaryDirectory() as temp:
            result = inspect_request(self.request(
                text="说明：内部项目将在明日发布。",
                output_dir=temp,
                mode="sanitize",
                generate_sanitized=True,
            ), ROOT)
            sanitized = Path(result["artifacts"]["sanitized_file"])
            self.assertEqual(sanitized.read_text(encoding="utf-8"), "说明：****将在明日发布。")

    def test_semantic_only_risk_requires_manual_review(self):
        with tempfile.TemporaryDirectory() as temp:
            result = inspect_request(self.request(
                text="Confidential customer contract details for external partner",
                output_dir=temp,
                action="send",
                destination="external_partner",
                generate_sanitized=True,
            ), ROOT)
            self.assertIn("SEMANTIC_CONFIDENTIAL_CONTEXT", {item["type"] for item in result["findings"]})
            semantic = next(item for item in result["findings"] if item["type"] == "SEMANTIC_CONFIDENTIAL_CONTEXT")
            self.assertFalse(semantic["redaction_supported"])
            self.assertEqual(result["effective_decision"], "REVIEW_REQUIRED")
            self.assertFalse(result["artifacts"]["sanitized_recheck"]["usable"])
            self.assertTrue(result["artifacts"]["sanitized_recheck"]["manual_review_required"])
            self.assertEqual(result["coverage"]["manual_review_findings"], 1)

    def test_engine_keeps_model_warm(self):
        engine = LocalShieldEngine(ROOT)
        for _ in range(3):
            result = engine.inspect(self.request(text="公开产品介绍"))
            self.assertEqual(result["decision"], "PASS")
        health = engine.health()
        self.assertEqual(health["model_loads"], 1)
        self.assertEqual(health["requests"], 3)
        self.assertTrue(health["model_cached"])

    def test_medium_finding_can_return_warn(self):
        finding = Finding(
            finding_type="TEST_CONTEXT",
            category="confidential",
            severity="medium",
            confidence=0.9,
            location=Location(1),
            matched_text="测试上下文",
            reason="test",
            source="test",
        )
        policy = json.loads((ROOT / "config" / "default_policy.json").read_text(encoding="utf-8"))
        result = evaluate_findings([finding], {"action": "send", "destination": "unknown", "mode": "gate"}, policy)
        self.assertEqual(result["decision"], "WARN")

    def test_error_result_fails_closed(self):
        result = error_result(LocalShieldError("TEST_ERROR", "expected"))
        self.assertEqual(result["decision"], "REVIEW_REQUIRED")
        self.assertEqual(result["next_action"], "manual_review")

    def test_model_artifact_contains_training_provenance(self):
        payload = json.loads((ROOT / "models" / "context-risk-v2.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["feature_schema"], "word-char-ngram-v1")
        self.assertEqual(payload["training"]["eval_metrics"]["recall"], 1.0)
        self.assertGreaterEqual(payload["training"]["eval_metrics"]["f1"], 0.9)

    def test_client_rejects_non_loopback_server(self):
        self.assertEqual(_validate_loopback_url("http://127.0.0.1:8765"), "http://127.0.0.1:8765")
        with self.assertRaises(ValueError):
            _validate_loopback_url("https://example.com/inspect")

    def test_openvino_telemetry_is_disabled_without_global_consent_change(self):
        status = disable_openvino_telemetry(ROOT)
        self.assertTrue(status["disabled"])
        self.assertEqual(status["scope"], "process-local")
        self.assertTrue(status["user_global_consent_unchanged"])


if __name__ == "__main__":
    unittest.main()
