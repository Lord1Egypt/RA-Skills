import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import apply_mask  # noqa: E402
import detect_sensitive  # noqa: E402
import ocr_engine  # noqa: E402


class RuleTests(unittest.TestCase):
    def test_validators_reduce_false_auto_redaction(self):
        text = (
            "身份证11010519491231002X，伪证号110105194912310021，"
            "银行卡4111111111111111，普通编号1234567890123456，手机号13812345678"
        )
        values = {item["value"] for item in detect_sensitive.rule_scan(text)}
        self.assertIn("11010519491231002X", values)
        self.assertIn("4111111111111111", values)
        self.assertIn("13812345678", values)
        self.assertNotIn("110105194912310021", values)
        self.assertNotIn("1234567890123456", values)

    def test_ocr_order_keeps_non_openvino_fallback(self):
        order = ocr_engine._backend_order("auto")
        self.assertEqual(order[0], "rapidocr-openvino")
        self.assertIn("rapidocr-onnx", order)
        self.assertEqual(ocr_engine._backend_order("none"), [])

    def test_replacement_mapping_is_category_scoped(self):
        mapper = apply_mask.ReplacementMapper()
        self.assertNotEqual(
            mapper.replacement("姓名", "华为"),
            mapper.replacement("机构名", "华为"),
        )


class EndToEndTextTests(unittest.TestCase):
    def test_text_only_path_needs_no_ocr_package(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            source = temp / "客户资料.txt"
            source.write_text(
                "手机13812345678，身份证11010519491231002X，"
                "银行卡4111111111111111，邮箱a@example.com。",
                encoding="utf-8",
            )
            detection = temp / "result.json"
            subprocess.run(
                [
                    sys.executable, str(SCRIPTS / "run.py"), "detect", str(source),
                    "--no-llm", "--ocr-backend", "none", "-o", str(detection),
                ],
                check=True,
            )
            data = json.loads(detection.read_text(encoding="utf-8"))
            self.assertEqual(data["ocr_engine"]["backend"], "none")
            self.assertTrue(data["coverage_complete"])
            subprocess.run(
                [
                    sys.executable, str(SCRIPTS / "run.py"), "apply",
                    str(source), str(detection), "--ocr-backend", "none",
                ],
                check=True,
            )
            output = temp / "客户资料_脱敏.txt"
            masked = output.read_text(encoding="utf-8")
            self.assertNotIn("13812345678", masked)
            self.assertNotIn("11010519491231002X", masked)
            report = (temp / "客户资料_脱敏报告.md").read_text(encoding="utf-8")
            self.assertIn("- 状态: `pass`", report)
            self.assertFalse(detection.exists())

    def test_detection_hash_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "a.txt"
            path.write_text("first", encoding="utf-8")
            detection = {
                "source": str(path),
                "source_sha256": hashlib.sha256(b"other").hexdigest(),
            }
            with self.assertRaises(ValueError):
                apply_mask.validate_detection_source(str(path), detection)


if __name__ == "__main__":
    unittest.main()
