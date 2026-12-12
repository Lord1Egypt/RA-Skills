import importlib.util
import io
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ocr_engine  # noqa: E402


HAS_OCR = all(
    importlib.util.find_spec(name) is not None
    for name in ("rapidocr", "onnxruntime", "PIL")
)


@unittest.skipUnless(HAS_OCR, "optional OCR dependencies are not installed")
class OCRProfileTests(unittest.TestCase):
    @staticmethod
    def _test_image():
        from PIL import Image, ImageDraw, ImageFont

        image = Image.new("RGB", (1400, 300), "white")
        draw = ImageDraw.Draw(image)
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
        font = None
        for candidate in candidates:
            try:
                font = ImageFont.truetype(candidate, 120)
                break
            except OSError:
                continue
        if font is None:
            font = ImageFont.load_default()
        draw.text((40, 70), "PHONE 13812345678", fill="black", font=font)
        output = io.BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()

    def test_onnx_profile_recognizes_text(self):
        rows = ocr_engine.ocr_image(self._test_image(), backend="onnx")
        self.assertIsNotNone(rows)
        recognized = " ".join(row["text"] for row in rows)
        self.assertIn("13812345678", recognized.replace(" ", ""))
        self.assertEqual(ocr_engine.get_backend_info()["backend"], "rapidocr-onnx")

    @unittest.skipUnless(
        importlib.util.find_spec("openvino") is not None,
        "OpenVINO runtime is not installed",
    )
    def test_openvino_profile_initializes_and_processes_image(self):
        rows = ocr_engine.ocr_image(self._test_image(), backend="openvino")
        self.assertIsNotNone(rows)
        info = ocr_engine.get_backend_info()
        self.assertIn(info["backend"], ("rapidocr-openvino", "rapidocr-onnx"))
        if info["backend"] == "rapidocr-onnx":
            self.assertIn("quality fallback", info["detail"])


if __name__ == "__main__":
    unittest.main()
