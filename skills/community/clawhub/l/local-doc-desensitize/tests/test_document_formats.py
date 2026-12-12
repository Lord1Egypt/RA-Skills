import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "scripts" / "run.py"
HAS_DOC_DEPS = all(
    importlib.util.find_spec(name) is not None
    for name in ("docx", "pptx", "pymupdf")
)
HAS_OCR = all(
    importlib.util.find_spec(name) is not None
    for name in ("rapidocr", "onnxruntime", "PIL")
)


@unittest.skipUnless(HAS_DOC_DEPS, "optional document dependencies are not installed")
class DocumentFormatTests(unittest.TestCase):
    def _run_pipeline(self, source, backend="none", include=""):
        detection = source.with_name(source.stem + "_detection.json")
        subprocess.run(
            [
                sys.executable, str(RUN), "detect", str(source), "--no-llm",
                "--ocr-backend", backend, "--ocr-min-score", "0",
                "-o", str(detection),
            ],
            check=True,
        )
        subprocess.run(
            [
                sys.executable, str(RUN), "apply", str(source), str(detection),
                "--ocr-backend", backend, "--include", include,
            ],
            check=True,
        )
        output = source.with_name(source.stem + "_脱敏" + source.suffix)
        report = source.with_name(source.stem + "_脱敏报告.md")
        self.assertTrue(output.exists())
        self.assertIn("- 状态: `pass`", report.read_text(encoding="utf-8"))

    def test_docx_pptx_pdf_text_layers(self):
        import docx
        import pymupdf
        from pptx import Presentation

        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            docx_path = temp / "sample.docx"
            document = docx.Document()
            document.add_paragraph("Phone 13812345678 and email a@example.com")
            document.save(docx_path)

            pptx_path = temp / "sample.pptx"
            presentation = Presentation()
            slide = presentation.slides.add_slide(presentation.slide_layouts[6])
            box = slide.shapes.add_textbox(0, 0, 5000000, 1000000)
            box.text_frame.text = "Phone 13812345678 and email a@example.com"
            presentation.save(pptx_path)

            pdf_path = temp / "sample.pdf"
            pdf = pymupdf.open()
            page = pdf.new_page()
            page.insert_text((72, 72), "Phone 13812345678 and email a@example.com")
            pdf.save(pdf_path)
            pdf.close()

            for source in (docx_path, pptx_path, pdf_path):
                with self.subTest(format=source.suffix):
                    self._run_pipeline(source)

    @unittest.skipUnless(HAS_OCR, "optional OCR dependencies are not installed")
    def test_docx_image_pixels_are_removed_and_reverified(self):
        import docx
        from PIL import Image, ImageDraw, ImageFont

        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            image_path = temp / "pii.png"
            image = Image.new("RGB", (1400, 300), "white")
            draw = ImageDraw.Draw(image)
            font = None
            for candidate in (
                "/System/Library/Fonts/Supplemental/Arial.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "C:/Windows/Fonts/arial.ttf",
            ):
                try:
                    font = ImageFont.truetype(candidate, 120)
                    break
                except OSError:
                    continue
            draw.text(
                (40, 70), "PHONE 13812345678", fill="black",
                font=font or ImageFont.load_default(),
            )
            image.save(image_path)

            docx_path = temp / "image-sample.docx"
            document = docx.Document()
            document.add_picture(str(image_path))
            document.save(docx_path)
            self._run_pipeline(docx_path, backend="onnx", include="all")


if __name__ == "__main__":
    unittest.main()
