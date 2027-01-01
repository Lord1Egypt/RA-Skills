"""Exercise the CLI in temporary directories. No learner collection is used."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "export_anki.py"


class ExportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source = Path(folder.name) / "测试 cards.json"
        self.out = Path(folder.name) / "notes.txt"

    def run_export(self, notes, mode="basic", *, valid=True):
        self.source.write_text(json.dumps(notes, ensure_ascii=False), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(self.source), str(self.out), "--mode", mode],
            capture_output=True, encoding="utf-8", errors="replace",
        )
        if valid:
            self.assertEqual(result.returncode, 0, result.stderr)
            return self.out.read_text(encoding="utf-8")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def test_utf8_escaping_headers_and_row_count(self):
        notes = json.loads((ROOT / "evals/fixtures/cards.json").read_text(encoding="utf-8"))
        notes.append({"front": 'a\t"q"', "back": "<b> & 'x'\r\nnew"})
        text = self.run_export(notes)
        for header in ["#separator:Tab", "#html:true", "#notetype:Basic", "#tags column:3"]:
            self.assertIn(header, text.splitlines())
        data = [line for line in text.splitlines() if not line.startswith("#")]
        rows = list(csv.reader(data, delimiter="\t"))
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(len(row) == 3 for row in rows))
        self.assertIn("<br>", rows[0][1])
        self.assertEqual(rows[0][2], "math::symbols review")
        self.assertEqual(rows[1][1], "知道，明白。")
        self.assertIn("&lt;vector&gt;", rows[2][0])
        self.assertNotIn("<b>", text)
        self.assertIn("&amp;", rows[3][1])
        self.assertNotIn("\r", text)

    def test_reverse(self):
        text = self.run_export([{"front": "red", "back": "rouge"}], "reverse")
        self.assertIn("#notetype:Basic (and reversed card)", text)

    def test_cloze(self):
        text = self.run_export([{"front": "A {{c1::triangle}} has {{c2::three::count}} sides."}], "cloze")
        self.assertIn("#notetype:Cloze", text)
        self.assertIn("{{c2::three::count}}", text)
        self.assertIn("#columns:Text\tBack Extra\tTags", text)

    def test_reject_invalid_cloze(self):
        for front in ["plain text", "{{c0::bad}}", "{{c1::}}", "{{c1::  }}", "{{c1::ok}} {{c2::"]:
            with self.subTest(front=front):
                self.run_export([{"front": front}], "cloze", valid=False)
                self.assertFalse(self.out.exists())

    def test_invalid_rows_leave_no_files(self):
        for bad in [[], {}, [42], [{"front":"x"}], [{"front":"x","back":" "}],
                    [{"front":"a", "back":"b", "tgas":[]}],
                    [{"front":"x","back":"y","tags":"tag"}],
                    [{"front":"x","back":"y","tags":["two words"]}]]:
            with self.subTest(bad=bad):
                self.run_export(bad, valid=False)
                self.assertFalse(self.out.exists())

    def test_duplicate_first_field(self):
        error = self.run_export([{"front":"café","back":"a"},
                                 {"front":" cafe\u0301 ","back":"b"}], valid=False)
        self.assertIn("duplicate", error.lower())
        self.assertFalse(self.out.exists())

    def test_unpaired_unicode_leaves_no_output(self):
        self.source.write_text(r'[{"front":"x","back":"\ud800"}]', encoding="ascii")
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.source), str(self.out)],
                                capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.out.exists())

    def test_no_overwrite(self):
        self.out.write_text("keep", encoding="utf-8")
        self.run_export([{"front":"a", "back":"b"}], valid=False)
        self.assertEqual(self.out.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
