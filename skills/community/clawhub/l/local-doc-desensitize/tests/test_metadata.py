"""Guards for the official AIPC local-skill metadata contract."""
import json
import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ocr_engine  # noqa: E402

SKILL_NAME = "local-doc-desensitize"


class MetadataSchemaTests(unittest.TestCase):
    def test_info_json_matches_official_fields(self):
        info = json.loads((ROOT / "info.json").read_text(encoding="utf-8"))
        for field in ("venv_name", "python_version", "mem_need_gb",
                      "server_alive_timeout", "models"):
            self.assertIn(field, info)
        self.assertEqual(info["venv_name"], SKILL_NAME)
        self.assertIsInstance(info["mem_need_gb"], int)
        self.assertGreater(info["mem_need_gb"], 0)
        for model in info["models"]:
            for field in ("model_id", "dir_name", "required_files"):
                self.assertIn(field, model)

    def test_meta_json_matches_official_fields(self):
        meta = json.loads((ROOT / "meta.json").read_text(encoding="utf-8"))
        for field in ("display_name", "display_description", "detail_describe",
                      "name", "icon", "use_cases", "author", "version"):
            self.assertIn(field, meta)
        self.assertEqual(meta["name"], SKILL_NAME)
        self.assertTrue(meta["use_cases"])
        self.assertTrue((ROOT / meta["icon"]).exists())

    def test_skill_md_frontmatter_is_routable(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        match = re.search(r"^---\n(.*?)\n---", text, re.S)
        self.assertIsNotNone(match)
        name = re.search(r"^name:\s*(\S+)", match.group(1), re.M).group(1)
        self.assertEqual(name, SKILL_NAME)
        self.assertEqual(ROOT.name, SKILL_NAME)
        description = re.search(r"^description:\s*(.*)$", match.group(1), re.M).group(1)
        self.assertLessEqual(len(description), 1024)
        self.assertRegex(description, "[\u4e00-\u9fff]")
        self.assertRegex(description, "[a-zA-Z]")

    def test_doctor_and_evals_use_skill_name(self):
        doctor = (ROOT / "scripts" / "doctor.py").read_text(encoding="utf-8")
        self.assertIn('"skill": "%s"' % SKILL_NAME, doctor)
        evals = json.loads((ROOT / "evals" / "evals.json").read_text(encoding="utf-8"))
        self.assertEqual(evals["skill_name"], SKILL_NAME)


class DeviceSelectionTests(unittest.TestCase):
    def test_cli_aliases_map_to_openvino_devices(self):
        self.assertEqual(ocr_engine._openvino_device_name("auto"), "AUTO")
        self.assertEqual(ocr_engine._openvino_device_name("npu"), "NPU")
        self.assertEqual(ocr_engine._openvino_device_name("gpu"), "GPU")
        self.assertEqual(ocr_engine._openvino_device_name("cpu"), "CPU")
        self.assertEqual(ocr_engine._openvino_device_name("junk"), "")

    def test_openvino_engine_retries_without_device(self):
        keys = ocr_engine._candidate_keys("rapidocr-openvino", "npu")
        self.assertEqual(keys, [("rapidocr-openvino", "NPU"),
                                ("rapidocr-openvino", "")])
        # Non-OpenVINO backends never take a device parameter.
        self.assertEqual(ocr_engine._candidate_keys("rapidocr-onnx", "npu"),
                         [("rapidocr-onnx", "")])

    def test_backend_info_records_device_evidence(self):
        info = ocr_engine.get_backend_info()
        for field in ("device_requested", "device", "devices_available"):
            self.assertIn(field, info)


if __name__ == "__main__":
    unittest.main()
