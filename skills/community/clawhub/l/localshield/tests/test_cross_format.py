"""Behavioural regressions for equivalent quotation tables and fail-closed rechecks."""
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import pymupdf as fitz
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import localshield_core as core


class CrossFormatTests(unittest.TestCase):
    def inspect(self, path, output):
        return core.inspect_request({
            "input_path": str(path), "output_dir": str(output),
            "action": "send", "destination": "external_partner",
            "mode": "sanitize", "policy": "workbuddy_contract_policy",
            "generate_sanitized": True,
        }, ROOT)

    def make_pair(self, folder, plain=False):
        amounts = ["8,800.00", "3,600.00", "4,200.00", "2,800.00", "9.50"]
        money = lambda value: value if plain else "RMB " + value
        tables = [
            [["数量", "单价", "金额"]] + [["2", money(v), money(v)] for v in amounts],
            [["未税小计", money("21,000.00")], ["增值税（6%）", money("1,260.00")],
             ["含税合计", money("22,260.00")]],
            [["有效期", "报价有效期至 2026年10月5日"]],
        ]
        docx = Document()
        pdf = fitz.open()
        page = pdf.new_page(width=620, height=820)
        top = 40
        for matrix in tables:
            table = docx.add_table(rows=len(matrix), cols=len(matrix[0]))
            width = 540 / len(matrix[0])
            for r, row in enumerate(matrix):
                for c, value in enumerate(row):
                    table.cell(r, c).text = value
                    rect = fitz.Rect(40 + c * width, top + r * 30,
                                     40 + (c + 1) * width, top + (r + 1) * 30)
                    page.draw_rect(rect, color=(0, 0, 0), width=0.5)
                    page.insert_text((rect.x0 + 4, rect.y0 + 19), value,
                                     fontname="china-s", fontsize=10)
            top += 30 * len(matrix) + 25
        docx.add_paragraph("9999")
        page.insert_text((420, top + 20), "9999", fontsize=10)
        paths = [folder / "quote.docx", folder / "quote.pdf"]
        docx.save(paths[0])
        pdf.save(paths[1])
        pdf.close()
        return paths

    def check_pair(self, plain):
        with tempfile.TemporaryDirectory() as temp:
            paths = self.make_pair(Path(temp), plain)
            counts = []
            for path in paths:
                before = path.read_bytes()
                result = self.inspect(path, temp)
                types = Counter(f["type"] for f in result["findings"])
                counts.append(types)
                self.assertEqual(types["FINANCIAL_AMOUNT"], 13)
                self.assertEqual(types["SENSITIVE_DATE"], 1)
                self.assertNotIn("CONFIDENTIAL_CONTEXT", types)
                output = core.extract_content(result["artifacts"]["sanitized_file"], None)
                text = "\n".join(output.lines)
                for raw in ["8,800.00", "3,600.00", "4,200.00", "2,800.00", "9.50",
                            "21,000.00", "1,260.00", "22,260.00", "2026年10月5日"]:
                    self.assertNotIn(raw, text)
                for retained in ["数量", "单价", "金额", "增值税（6%）", "报价有效期至", "9999"]:
                    self.assertIn(retained, text)
                self.assertIn("2", output.lines)
                self.assertTrue(result["artifacts"]["sanitized_recheck"]["usable"])
                self.assertEqual(before, path.read_bytes())
            self.assertEqual(counts[0], counts[1])

    def test_currency_table_cross_format(self):
        self.check_pair(plain=False)

    def test_plain_amount_columns_cross_format_and_bounded_context(self):
        self.check_pair(plain=True)

    def test_multiple_inline_amounts_keep_labels_and_spacing(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "money.txt"
            raw = "实付¥1,260.00，退款￥9.50；付款100元整\n"
            path.write_text(raw, encoding="utf-8")
            result = self.inspect(path, temp)
            self.assertEqual(Counter(f["type"] for f in result["findings"])["FINANCIAL_AMOUNT"], 3)
            output = Path(result["artifacts"]["sanitized_file"]).read_text(encoding="utf-8")
            self.assertEqual(len(raw), len(output))
            self.assertEqual(output, "实付*********，退款*****；付款****整\n")

    def test_independent_recheck_catches_primary_detector_omission(self):
        original_scan = core.scan_content

        def omit_money(*args, **kwargs):
            findings, trace = original_scan(*args, **kwargs)
            return [f for f in findings if f.finding_type != "FINANCIAL_AMOUNT"], trace

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "missed.txt"
            path.write_text("电话 13800138000\nRMB 1260.00\n", encoding="utf-8")
            with patch.object(core, "scan_content", side_effect=omit_money):
                result = self.inspect(path, temp)
            recheck = result["artifacts"]["sanitized_recheck"]
            self.assertFalse(recheck["usable"])
            self.assertEqual(recheck["decision"], "REVIEW_REQUIRED")
            self.assertEqual(result["effective_decision"], "REVIEW_REQUIRED")
            self.assertEqual(recheck["residual_currency_check"]["finding_count"], 1)
            self.assertEqual(recheck["post_sanitization_finding_count"], 1)


if __name__ == "__main__":
    unittest.main()
