from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.engine import (
    MAX_FINDINGS,
    MAX_LINE_CHARS,
    MAX_POLICY_BYTES,
    Finding,
    GuardianError,
    SensitiveDetector,
    TextBlock,
    _markdown_report,
    _validate_pdf_render_size,
    _verify_image,
    luhn_valid,
    redact_document,
    scan_document,
    validate_cn_id,
    validate_input,
)
from scripts.protocol import (
    MAX_MESSAGE_BYTES,
    ProtocolError,
    decode_message,
    encode_message,
)
from scripts.server import GuardianServer

ROOT = Path(__file__).resolve().parents[1]
TEST_OUTPUT = ROOT / "tests" / ".tmp"
POLICY = ROOT / "config" / "policy.default.json"


class DetectorTests(unittest.TestCase):
    def test_cn_id_checksum_and_date(self) -> None:
        self.assertTrue(validate_cn_id("11010519491231002X"))
        self.assertFalse(validate_cn_id("110105194912310020"))
        self.assertFalse(validate_cn_id("11010519991331002X"))

    def test_luhn_card(self) -> None:
        self.assertTrue(luhn_valid("4532015112830366"))
        self.assertFalse(luhn_valid("4532015112830367"))

    def test_detector_skips_invalid_card_and_masks_values(self) -> None:
        blocks = [
            TextBlock(
                index=0,
                page=1,
                text=(
                    "身份证 11010519491231002X 手机 13800138000 "
                    "邮箱 li.ming@example.com 卡 4532015112830366 "
                    "REDACTED-SECRET"
                ),
            )
        ]
        findings = SensitiveDetector({}).detect(blocks)
        kinds = {finding.kind for finding in findings}
        self.assertIn("cn_id", kinds)
        self.assertIn("cn_mobile", kinds)
        self.assertIn("email", kinds)
        self.assertIn("bank_card", kinds)
        self.assertIn("api_token", kinds)
        self.assertNotIn("4532015112830367", " ".join(item.value for item in findings))
        public = [item.public_dict() for item in findings]
        serialized = json.dumps(public, ensure_ascii=False)
        self.assertNotIn("11010519491231002X", serialized)
        self.assertNotIn("13800138000", serialized)
        self.assertIn("138****8000", serialized)

    def test_detector_catches_modern_access_tokens(self) -> None:
        blocks = [
            TextBlock(
                index=0,
                page=1,
                text=(
                    "ghp_1234567890abcdefghijklmnop bearer "
                    "Bearer abcdefghijklmnopqrstuvwxyz0123456789 "
                    "jwt eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.signaturevalue"
                ),
            )
        ]
        findings = SensitiveDetector({}).detect(blocks)
        kinds = {finding.kind for finding in findings}
        self.assertIn("github_token", kinds)
        self.assertIn("bearer_token", kinds)
        self.assertIn("jwt", kinds)
        serialized = json.dumps([item.public_dict() for item in findings], ensure_ascii=False)
        self.assertNotIn("ghp_1234567890abcdefghijklmnop", serialized)

    def test_policy_shape_and_match_limits(self) -> None:
        with self.assertRaisesRegex(GuardianError, "classification_keywords"):
            SensitiveDetector({"classification_keywords": {"high": "机密"}})
        with self.assertRaisesRegex(GuardianError, "空字符串"):
            SensitiveDetector({"custom_patterns": [{"pattern": "a*"}]})

        detector = SensitiveDetector({})
        blocks = [
            TextBlock(index=index, page=1, text="REDACTED-SECRET")
            for index in range(MAX_FINDINGS + 1)
        ]
        with self.assertRaisesRegex(GuardianError, str(MAX_FINDINGS)):
            detector.detect(blocks)

    def test_custom_regex_timeout_is_a_stable_error(self) -> None:
        class TimeoutPattern:
            def search(self, _text: str) -> None:
                return None

            def finditer(self, _text: str, timeout: float):
                raise TimeoutError(f"timeout={timeout}")

        with patch("regex.compile", return_value=TimeoutPattern()):
            detector = SensitiveDetector(
                {"custom_patterns": [{"pattern": "unsafe", "label": "慢规则"}]}
            )
        with self.assertRaisesRegex(GuardianError, "自定义正则执行超时"):
            detector.detect([TextBlock(index=0, page=1, text="unsafe")])


class ScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        TEST_OUTPUT.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(TEST_OUTPUT, ignore_errors=True)

    def test_text_scan_report_and_redaction(self) -> None:
        source = ROOT / "examples" / "sample-sensitive.txt"
        result = scan_document(
            input_path=str(source),
            output_dir=TEST_OUTPUT,
            policy_path=POLICY,
            redact=True,
            ocr=None,
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["risk"]["level"], "high")
        self.assertIn("recommended_action", result["risk"])
        self.assertTrue(result["source_unchanged"])
        self.assertTrue(result["redacted_sha256"])
        self.assertTrue(Path(result["report_json"]).is_file())
        self.assertTrue(Path(result["report_markdown"]).is_file())
        redacted = Path(result["redacted_output"])
        self.assertTrue(redacted.is_file())
        self.assertEqual(
            source.read_text(encoding="utf-8"),
            (ROOT / "examples" / "sample-sensitive.txt").read_text(encoding="utf-8"),
        )
        redacted_text = redacted.read_text(encoding="utf-8")
        self.assertNotIn("13800138000", redacted_text)
        self.assertNotIn("REDACTED-SECRET", redacted_text)
        report_text = Path(result["report_json"]).read_text(encoding="utf-8")
        self.assertNotIn("REDACTED-SECRET", report_text)

    def test_rejects_unsupported_and_missing_files(self) -> None:
        with self.assertRaises(GuardianError):
            validate_input(str(ROOT / "README.md.bak"))
        with self.assertRaises(GuardianError):
            validate_input(str(ROOT / "does-not-exist.pdf"))

    def test_rejects_extreme_text_line(self) -> None:
        source = TEST_OUTPUT / "long-line.txt"
        source.write_text("x" * (MAX_LINE_CHARS + 1), encoding="utf-8")
        with self.assertRaises(GuardianError):
            scan_document(
                input_path=str(source),
                output_dir=TEST_OUTPUT,
                policy_path=POLICY,
                ocr=None,
            )

    def test_rejects_large_image_and_pdf_before_render(self) -> None:
        class FakeImage:
            width = 5_001
            height = 5_000

            def __enter__(self):
                return self

            def __exit__(self, *_args) -> None:
                return None

            def verify(self) -> None:
                return None

        with (
            patch("PIL.Image.open", return_value=FakeImage()),
            self.assertRaisesRegex(GuardianError, "2,500 万"),
        ):
            _verify_image(ROOT / "examples" / "sample-sensitive.png")
        with self.assertRaisesRegex(GuardianError, "渲染尺寸过大"):
            _validate_pdf_render_size(10_000, 10_000)

    def test_rejects_oversized_policy_before_json_parsing(self) -> None:
        policy = TEST_OUTPUT / "oversized-policy.json"
        policy.write_bytes(b"{" + b" " * MAX_POLICY_BYTES + b"}")
        with self.assertRaisesRegex(GuardianError, "1 MiB"):
            scan_document(
                input_path=str(ROOT / "examples" / "sample-sensitive.txt"),
                output_dir=TEST_OUTPUT,
                policy_path=policy,
                ocr=None,
            )

    def test_rejects_pdf_that_exceeds_total_render_budget(self) -> None:
        with (
            patch("scripts.engine.MAX_TOTAL_RENDER_PIXELS", 1),
            self.assertRaisesRegex(GuardianError, "累计渲染像素"),
        ):
            scan_document(
                input_path=str(ROOT / "examples" / "sample-sensitive.pdf"),
                output_dir=TEST_OUTPUT,
                policy_path=POLICY,
                ocr=object(),
            )

    def test_scan_passes_request_confidence_to_ocr(self) -> None:
        class RecordingOcr:
            device = "TEST"

            def __init__(self) -> None:
                self.min_confidence: float | None = None

            def recognize(
                self,
                _image: str | bytes,
                page: int,
                render_scale: float = 1.0,
                min_confidence: float | None = None,
            ) -> list[TextBlock]:
                self.min_confidence = min_confidence
                return []

        ocr = RecordingOcr()
        result = scan_document(
            input_path=str(ROOT / "examples" / "sample-sensitive.png"),
            output_dir=TEST_OUTPUT,
            policy_path=POLICY,
            min_confidence=0.83,
            ocr=ocr,
        )
        self.assertTrue(result["ok"])
        self.assertEqual(ocr.min_confidence, 0.83)

    def test_image_and_pdf_redaction_remove_marked_regions(self) -> None:
        import fitz
        from PIL import Image

        image_source = TEST_OUTPUT / "redaction-source.png"
        Image.new("RGB", (40, 40), "white").save(image_source)
        image_output = TEST_OUTPUT / "redaction-output.png"
        image_block = TextBlock(
            index=0,
            page=1,
            text="13800138000",
            box=[[5, 5], [25, 5], [25, 25], [5, 25]],
        )
        finding = Finding(
            kind="cn_mobile", label="手机号", severity="medium", value="13800138000"
        )
        redact_document(
            image_source, [image_block], [finding], image_output, {"kind": "image"}
        )
        with Image.open(image_output) as redacted:
            self.assertEqual(redacted.getpixel((10, 10)), (0, 0, 0))
        with Image.open(image_source) as original:
            self.assertEqual(original.getpixel((10, 10)), (255, 255, 255))

        pdf_source = TEST_OUTPUT / "redaction-source.pdf"
        document = fitz.open()
        page = document.new_page(width=300, height=200)
        page.insert_text((72, 72), "secret-value")
        document.save(pdf_source)
        document.close()
        pdf_output = TEST_OUTPUT / "redaction-output.pdf"
        pdf_block = TextBlock(
            index=0,
            page=1,
            text="secret-value",
            box=[[140, 110], [310, 110], [310, 155], [140, 155]],
            render_scale=2.0,
        )
        pdf_finding = Finding(
            kind="credential", label="凭据", severity="high", value="secret-value"
        )
        redact_document(
            pdf_source, [pdf_block], [pdf_finding], pdf_output, {"kind": "pdf"}
        )
        with fitz.open(pdf_source) as original_pdf:
            self.assertIn("secret-value", original_pdf[0].get_text())
        with fitz.open(pdf_output) as redacted_pdf:
            self.assertNotIn("secret-value", redacted_pdf[0].get_text())

    def test_markdown_report_escapes_custom_fields(self) -> None:
        report = {
            "input": {"name": "report`name.txt", "sha256": "abc"},
            "processing": {"device": "rules-only", "elapsed_ms": 1},
            "risk": {"level": "medium", "score": 10, "total": 1},
            "findings": [
                {
                    "severity": "medium",
                    "label": "自定义|标签",
                    "masked_value": "x`y",
                    "page": 1,
                    "reason": "第一行\n第二行",
                }
            ],
            "redacted_output": None,
        }
        markdown = _markdown_report(report)
        self.assertIn("自定义\\|标签", markdown)
        self.assertIn("第一行 第二行", markdown)
        self.assertIn("report\\`name.txt", markdown)


class ProtocolTests(unittest.TestCase):
    def test_json_protocol_rejects_pickle_and_oversized_messages(self) -> None:
        with self.assertRaisesRegex(ProtocolError, "UTF-8 JSON"):
            decode_message(b"\x80\x04}q\x00.")
        with self.assertRaisesRegex(ProtocolError, "2 MiB"):
            encode_message({"value": "x" * MAX_MESSAGE_BYTES})

    def test_server_validates_pipe_request_types(self) -> None:
        server = GuardianServer()
        self.assertEqual(
            server._scan({"input": "file.txt", "redact": "false"})["error"],
            "redact 必须是布尔值",
        )
        self.assertEqual(
            server._scan({"input": "file.txt", "output_dir": 7})["error"],
            "输出目录路径无效",
        )
        self.assertEqual(
            server._scan({"input": "file.txt", "min_confidence": "0.5"})["error"],
            "OCR 置信度必须是数字",
        )


if __name__ == "__main__":
    unittest.main()
