"""Tests for scripts/anki_export.py.

Pure checks (CSV parsing, source refusal, GUID stability, dedupe,
report counts) run on the standard library only. The real .apkg
build test runs only when genanki is installed, and is skipped with
a clear message otherwise.
"""

import csv
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import anki_export

try:
    import genanki  # noqa: F401
except ImportError:
    genanki = None

HEADER = ["question", "answer", "source", "tags", "branch"]


def write_csv(directory, rows, header=HEADER):
    path = os.path.join(directory, "cards.csv")
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def good_rows():
    return [
        [
            "What does $json hold?",
            "The current input item only.",
            "n8n docs: Expressions",
            "branch:core-building subskill:expressions source:docs",
            "core-building",
        ],
        [
            "When do retries run?",
            "Only under Stop Workflow.",
            "n8n docs: Error handling",
            "branch:production-hardening subskill:error-handling source:docs",
            "production-hardening",
        ],
    ]


class TestValidation(unittest.TestCase):
    def test_valid_rows_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, good_rows())
            rows = anki_export.parse_csv(path)
            usable, skipped = anki_export.validate_rows(rows)
            self.assertEqual(len(usable), 2)
            self.assertEqual(skipped, [])

    def test_missing_source_refuses(self):
        rows = good_rows()
        rows[0][2] = ""
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, rows)
            parsed = anki_export.parse_csv(path)
            with self.assertRaises(anki_export.Refusal) as ctx:
                anki_export.validate_rows(parsed)
            self.assertIn("no source", str(ctx.exception).lower())

    def test_review_rows_skipped_not_built(self):
        rows = good_rows()
        rows.append(
            [
                "Unverified claim?",
                "An answer with no trusted source.",
                "REVIEW",
                "branch:foundations subskill:triggers source:docs",
                "foundations",
            ]
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, rows)
            parsed = anki_export.parse_csv(path)
            usable, skipped = anki_export.validate_rows(parsed)
            self.assertEqual(len(usable), 2)
            self.assertEqual(len(skipped), 1)

    def test_all_review_refuses(self):
        rows = [
            [
                "Q?",
                "A.",
                "REVIEW",
                "branch:foundations subskill:triggers source:docs",
                "foundations",
            ]
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, rows)
            parsed = anki_export.parse_csv(path)
            with self.assertRaises(anki_export.Refusal):
                anki_export.validate_rows(parsed)

    def test_unknown_branch_refuses(self):
        rows = good_rows()
        rows[0][4] = "side-quests"
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, rows)
            parsed = anki_export.parse_csv(path)
            with self.assertRaises(anki_export.Refusal):
                anki_export.validate_rows(parsed)

    def test_missing_column_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, good_rows(), header=["question", "answer"])
            with self.assertRaises(anki_export.Refusal):
                anki_export.parse_csv(path)

    def test_empty_question_refuses(self):
        rows = good_rows()
        rows[0][0] = ""
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, rows)
            parsed = anki_export.parse_csv(path)
            with self.assertRaises(anki_export.Refusal):
                anki_export.validate_rows(parsed)


class TestGuidsAndDedupe(unittest.TestCase):
    def test_guid_stable_and_bounded(self):
        first = anki_export.guid_for("n8n::Foundations", "What is a node?")
        second = anki_export.guid_for("n8n::Foundations", "What is a node?")
        self.assertEqual(first, second)
        self.assertLess(first, 1 << 63)
        self.assertGreater(first, 0)
        other = anki_export.guid_for("n8n::Foundations", "What is a trigger?")
        self.assertNotEqual(first, other)

    def test_dedupe_collapses_duplicate_questions(self):
        rows = good_rows()
        rows.append(list(rows[0]))
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, rows)
            parsed = anki_export.parse_csv(path)
            deduped = anki_export.dedupe_rows(parsed)
            self.assertEqual(len(deduped), 2)

    def test_model_and_deck_ids_stable(self):
        self.assertGreaterEqual(anki_export.MODEL_ID, 1 << 30)
        self.assertLess(anki_export.MODEL_ID, 1 << 31)
        ids = list(anki_export.DECK_IDS.values())
        self.assertEqual(len(ids), len(set(ids)))


class TestReport(unittest.TestCase):
    def test_report_counts(self):
        usable = [
            {
                "question": "Q1",
                "answer": "A1",
                "source": "docs",
                "tags": "subskill:expressions",
                "branch": "core-building",
                "lineno": 2,
            },
            {
                "question": "Q2",
                "answer": "A2",
                "source": "docs",
                "tags": "subskill:expressions",
                "branch": "core-building",
                "lineno": 3,
            },
        ]
        report = anki_export.build_report(usable, [], ["x.apkg"])
        self.assertIn("Cards built: 2", report)
        self.assertIn("core-building: 2", report)
        self.assertIn("core-building/expressions: 2", report)
        self.assertIn("REVIEW rows skipped: 0", report)


class TestMainRefusal(unittest.TestCase):
    def test_main_returns_2_and_writes_nothing(self):
        rows = good_rows()
        rows[0][2] = ""
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, rows)
            out_dir = os.path.join(tmp, "decks")
            code = anki_export.main([path, "--out-dir", out_dir])
            self.assertEqual(code, 2)
            self.assertFalse(os.path.exists(out_dir))


@unittest.skipUnless(genanki is not None, "genanki not installed")
class TestRealBuild(unittest.TestCase):
    def test_build_produces_apkg_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, good_rows())
            out_dir = os.path.join(tmp, "decks")
            code = anki_export.main([path, "--out-dir", out_dir])
            self.assertEqual(code, 0)
            for name in (
                "core-building.apkg",
                "production-hardening.apkg",
                "n8n-combined.apkg",
                "build-report.txt",
            ):
                full = os.path.join(out_dir, name)
                self.assertTrue(os.path.exists(full), name)
                self.assertGreater(os.path.getsize(full), 0, name)

    def test_rebuild_keeps_guids(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, good_rows())
            first = anki_export.guid_for("n8n::Core Building", "What does $json hold?")
            anki_export.main([path, "--out-dir", os.path.join(tmp, "a")])
            second = anki_export.guid_for("n8n::Core Building", "What does $json hold?")
            self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
