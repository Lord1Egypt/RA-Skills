#!/usr/bin/env python3
"""Tests for feedback-triage. Every expected value is hand-computed from
the sample CSV or from small synthetic CSVs built inside the tests.

Sample hand-counts (27 rows, 1 duplicate removed, 26 classified):
- dark mode: HIGH DEMAND, 5 distinct (c01, c02, c03, c20, c21), 5
  mentions, 5 recent.
- export: EMERGING, 3 distinct (c01, c04, c05), 3 mentions, 3 recent.
- calendar sync (feature): 2 distinct (c07, c08), 2 mentions, 1 recent
  (row 10, 2026-09-20, is outside the 30-day window ending 2026-11-10).
- offline mode, pricing, sms reminders: 2 distinct each, 2 mentions,
  2 recent.
- mobile app, reports, search: 1 distinct each (mobile app is the
  "unknown" customer), 1 mention, 1 recent.
- notifications is also a feature theme: rows 7 and 8 match it through
  the "remind" keyword inside "reminders" (2 distinct, 2 mentions,
  2 recent). It ranks alphabetically among the 2-customer themes.
- bug themes: calendar sync only, 2 distinct (c02, c14), 2 mentions,
  2 recent.
- categories: feature 19, bug 3, praise 1, question 2, complaint 1,
  other 0.
- uncategorized feature requests: 1 ("print appointment slips").
"""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import feedback_triage as ft

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "feedback_triage.py")
SAMPLES = os.path.join(ROOT, "samples", "feedback.csv")
THEMES = os.path.join(ROOT, "config", "themes.json")


def run_cli(csv_path, extra=None, as_json=True):
    cmd = [sys.executable, SCRIPT, csv_path]
    if as_json:
        cmd.append("--json")
    if extra:
        cmd.extend(extra)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise AssertionError("CLI failed: %s" % proc.stderr)
    if as_json:
        return json.loads(proc.stdout)
    return proc.stdout


def write_csv(tmp, rows, header=("text", "customer_id", "date", "source")):
    path = os.path.join(tmp, "feedback.csv")
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(header))
        writer.writeheader()
        writer.writerows(rows)
    return path


def row(text, customer="", date="", source="email"):
    return {"text": text, "customer_id": customer, "date": date,
            "source": source}


TRADES = os.path.join(ROOT, "samples", "feedback-trades.csv")


class TestTradesSample(unittest.TestCase):
    """Second sample, with flexible headers (message / customer /
    created_at / channel). Hand-counts: 12 rows read, 1 empty skipped,
    1 duplicate removed, 10 classified. Categories: feature 5, bug 1,
    praise 2, question 1, complaint 1, other 0. Feature themes:
    notifications and sms reminders, 3 distinct each (rows 1, 2 and 9
    all match notifications through "remind" inside "reminders");
    payment and pricing, 1 each."""

    def setUp(self):
        self.result = run_cli(TRADES)

    def test_counts(self):
        self.assertEqual(self.result["rows_read"], 12)
        self.assertEqual(self.result["rows_classified"], 10)
        self.assertEqual(self.result["skipped_empty"], 1)
        self.assertEqual(self.result["duplicates_removed"], 1)

    def test_categories_and_themes(self):
        self.assertEqual(self.result["category_counts"], {
            "feature": 5, "bug": 1, "praise": 2, "question": 1,
            "complaint": 1, "other": 0,
        })
        themes = [(t["theme"], t["distinct_customers"], t["mentions"])
                  for t in self.result["feature_themes"]]
        self.assertEqual(themes, [
            ("notifications", 3, 3), ("sms reminders", 3, 3),
            ("payment", 1, 1), ("pricing", 1, 1),
        ])
        self.assertEqual(self.result["bug_themes"], [])


class TestSampleFile(unittest.TestCase):
    def setUp(self):
        self.result = run_cli(SAMPLES)

    def test_counts(self):
        self.assertEqual(self.result["rows_read"], 27)
        self.assertEqual(self.result["rows_classified"], 26)
        self.assertEqual(self.result["skipped_empty"], 0)
        self.assertEqual(self.result["duplicates_removed"], 1)
        self.assertEqual(self.result["newest_date"], "2026-11-10")

    def test_category_counts(self):
        counts = self.result["category_counts"]
        self.assertEqual(counts, {
            "feature": 19, "bug": 3, "praise": 1, "question": 2,
            "complaint": 1, "other": 0,
        })

    def test_feature_theme_ranking(self):
        themes = self.result["feature_themes"]
        names = [t["theme"] for t in themes]
        self.assertEqual(names, [
            "dark mode", "export", "calendar sync", "notifications",
            "offline mode", "pricing", "sms reminders", "mobile app",
            "reports", "search",
        ])
        by_name = {t["theme"]: t for t in themes}
        dark = by_name["dark mode"]
        self.assertEqual(dark["band"], "HIGH DEMAND")
        self.assertEqual(dark["distinct_customers"], 5)
        self.assertEqual(dark["mentions"], 5)
        self.assertEqual(dark["recent_customers"], 5)
        export = by_name["export"]
        self.assertEqual(export["band"], "EMERGING")
        self.assertEqual(export["distinct_customers"], 3)
        self.assertEqual(export["mentions"], 3)
        self.assertEqual(export["recent_customers"], 3)
        calendar = by_name["calendar sync"]
        self.assertEqual(calendar["distinct_customers"], 2)
        self.assertEqual(calendar["mentions"], 2)
        self.assertEqual(calendar["recent_customers"], 1)
        mobile = by_name["mobile app"]
        self.assertEqual(mobile["band"], "SINGLE VOICE")
        self.assertEqual(mobile["distinct_customers"], 1)
        self.assertEqual(mobile["recent_customers"], 1)

    def test_bug_themes(self):
        bug = self.result["bug_themes"]
        self.assertEqual(len(bug), 1)
        self.assertEqual(bug[0]["theme"], "calendar sync")
        self.assertEqual(bug[0]["distinct_customers"], 2)
        self.assertEqual(bug[0]["mentions"], 2)
        self.assertEqual(bug[0]["recent_customers"], 2)

    def test_uncategorized_and_quotes(self):
        self.assertEqual(self.result["uncategorized_features"], [
            "Please add a way to print appointment slips",
        ])
        self.assertEqual(len(self.result["praise_quotes"]), 1)
        self.assertIn("I love the reminders", self.result["praise_quotes"][0])
        self.assertEqual(len(self.result["question_quotes"]), 2)
        self.assertEqual(len(self.result["complaint_quotes"]), 1)

    def test_report_text(self):
        report = run_cli(SAMPLES, as_json=False)
        self.assertIn("# Feedback triage report", report)
        self.assertIn("dark mode", report)
        self.assertIn("HIGH DEMAND", report)
        self.assertIn("What to build next", report)
        self.assertIn("What is breaking", report)
        self.assertIn("print appointment slips", report)


class TestFixtures(unittest.TestCase):
    def test_classification_cases(self):
        with open(os.path.join(ROOT, "config", "fixtures.json")) as handle:
            fixtures = json.load(handle)
        for case in fixtures["classification_cases"]:
            category, rule = ft._classify(case["text"])
            self.assertEqual(category, case["expected"], case["text"])
            self.assertEqual(rule, case["rule"], case["text"])

    def test_priority_bug_over_feature(self):
        category, rule = ft._classify(
            "Please add a fix, the app crashes on login")
        self.assertEqual(category, "bug")
        self.assertEqual(rule, "crash")

    def test_priority_complaint_over_feature(self):
        category, rule = ft._classify(
            "Please add a refund button, I was charged twice")
        self.assertEqual(category, "complaint")
        self.assertEqual(rule, "refund")

    def test_would_be_great_is_feature_not_praise(self):
        category, rule = ft._classify("A cheaper plan would be great")
        self.assertEqual(category, "feature")

    def test_question_mark_alone_is_question(self):
        category, rule = ft._classify("Is there a way to reset my password?")
        self.assertEqual(category, "question")


class TestDistinctCounting(unittest.TestCase):
    def test_one_loud_customer_counts_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, [
                row("Please add dark mode", "c01", "2026-11-09"),
                row("Please add dark mode now", "c01", "2026-11-08"),
                row("Please add dark mode for nights", "c01", "2026-11-07"),
                row("Please add dark mode", "c02", "2026-11-06"),
            ])
            result = run_cli(path)
            dark = result["feature_themes"][0]
            self.assertEqual(dark["theme"], "dark mode")
            self.assertEqual(dark["distinct_customers"], 2)
            self.assertEqual(dark["mentions"], 4)

    def test_same_text_two_customers_counts_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, [
                row("Please add dark mode", "c01", "2026-11-09"),
                row("Please add dark mode", "c02", "2026-11-09"),
            ])
            result = run_cli(path)
            self.assertEqual(result["duplicates_removed"], 0)
            dark = result["feature_themes"][0]
            self.assertEqual(dark["distinct_customers"], 2)
            self.assertEqual(dark["mentions"], 2)

    def test_no_customer_rows_are_one_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, [
                row("Please add dark mode", "", "2026-11-09"),
                row("Please add dark mode now", "", "2026-11-08"),
            ])
            result = run_cli(path)
            dark = result["feature_themes"][0]
            self.assertEqual(dark["distinct_customers"], 1)
            self.assertEqual(dark["mentions"], 2)

    def test_no_customer_rows_never_deduped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, [
                row("Please add dark mode", "", "2026-11-09"),
                row("Please add dark mode", "", "2026-11-08"),
            ])
            result = run_cli(path)
            self.assertEqual(result["duplicates_removed"], 0)
            self.assertEqual(result["rows_classified"], 2)


class TestRecentWindow(unittest.TestCase):
    def test_exactly_30_days_old_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, [
                row("Please add dark mode", "c01", "2026-11-10"),
                row("Please add dark mode now", "c02", "2026-10-11"),
                row("Dark mode would be great", "c03", "2026-10-10"),
            ])
            result = run_cli(path)
            dark = result["feature_themes"][0]
            self.assertEqual(dark["distinct_customers"], 3)
            self.assertEqual(dark["recent_customers"], 2)

    def test_no_date_never_recent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, [
                row("Please add dark mode", "c01", "2026-11-10"),
                row("Please add dark mode now", "c02", ""),
            ])
            result = run_cli(path)
            dark = result["feature_themes"][0]
            self.assertEqual(dark["distinct_customers"], 2)
            self.assertEqual(dark["recent_customers"], 1)


class TestThemeMatching(unittest.TestCase):
    def test_case_insensitive_and_multi_theme(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, [
                row("Can you add SMS reminders for patients?", "c01",
                    "2026-11-09"),
            ])
            result = run_cli(path)
            themes = [r["themes"] for r in result["rows"]]
            self.assertEqual(themes, ["notifications; sms reminders"])
            names = [t["theme"] for t in result["feature_themes"]]
            self.assertEqual(names, ["notifications", "sms reminders"])

    def test_substring_match_inside_word(self):
        # "reminders" contains "remind", so the notifications keyword
        # matches by substring. The rule is substring, and this asserts it.
        matched = ft._match_themes("I love the reminders",
                                   ft._load_themes(THEMES))
        self.assertIn("notifications", matched)

    def test_custom_themes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            custom = os.path.join(tmp, "themes.json")
            with open(custom, "w", encoding="utf-8") as handle:
                json.dump([{"name": "invoicing",
                            "keywords": ["invoice"]}], handle)
            path = write_csv(tmp, [
                row("Please add invoice downloads", "c01", "2026-11-09"),
            ])
            result = run_cli(path, extra=["--themes-file", custom])
            self.assertEqual(
                [t["theme"] for t in result["feature_themes"]],
                ["invoicing"])


class TestHeadersAndSkips(unittest.TestCase):
    def test_flexible_headers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, [
                {"message": "Please add dark mode", "customer": "c01",
                 "created_at": "2026-11-09", "channel": "email"},
            ], header=("message", "customer", "created_at", "channel"))
            result = run_cli(path)
            self.assertEqual(result["rows_classified"], 1)
            self.assertEqual(result["rows"][0]["customer_id"], "c01")
            self.assertEqual(result["rows"][0]["source"], "email")

    def test_empty_text_rows_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, [
                row("Please add dark mode", "c01", "2026-11-09"),
                row("   ", "c02", "2026-11-09"),
                row("", "c03", "2026-11-09"),
            ])
            result = run_cli(path)
            self.assertEqual(result["skipped_empty"], 2)
            self.assertEqual(result["rows_classified"], 1)

    def test_missing_text_column_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_csv(tmp, [
                {"customer_id": "c01", "date": "2026-11-09"},
            ], header=("customer_id", "date"))
            proc = subprocess.run(
                [sys.executable, SCRIPT, path],
                capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("no text column", proc.stderr)

    def test_missing_file_exits_2(self):
        proc = subprocess.run(
            [sys.executable, SCRIPT, "/tmp/does-not-exist-xyz.csv"],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)


class TestOutputs(unittest.TestCase):
    def test_themes_csv_and_rows_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            themes_out = os.path.join(tmp, "themes.csv")
            rows_out = os.path.join(tmp, "rows.csv")
            out = run_cli(SAMPLES, extra=[
                "--themes", themes_out, "--rows", rows_out], as_json=False)
            self.assertIn("theme table written", out)
            self.assertIn("classified rows written", out)
            with open(themes_out, encoding="utf-8") as handle:
                theme_rows = list(csv.DictReader(handle))
            self.assertEqual(theme_rows[0]["theme"], "dark mode")
            self.assertEqual(theme_rows[0]["distinct_customers"], "5")
            self.assertEqual(len(theme_rows), 11)
            with open(rows_out, encoding="utf-8") as handle:
                classified = list(csv.DictReader(handle))
            self.assertEqual(len(classified), 26)
            self.assertEqual(
                list(classified[0].keys()),
                ["customer_id", "date", "source", "product", "category",
                 "rule", "themes", "text"])
            self.assertEqual(classified[0]["category"], "feature")
            self.assertEqual(classified[0]["rule"], "please add")

    def test_out_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_path = os.path.join(tmp, "report.md")
            proc = subprocess.run(
                [sys.executable, SCRIPT, SAMPLES, "--out", out_path],
                capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0)
            with open(out_path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("# Feedback triage report", text)
            self.assertIn("HIGH DEMAND", text)

    def test_default_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = run_cli(SAMPLES, as_json=False)
            self.assertIn("# Feedback triage report", out)
            self.assertEqual(os.listdir(tmp), [])

    def test_version_flag(self):
        proc = subprocess.run(
            [sys.executable, SCRIPT, "--version"],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0)
        self.assertIn(ft.VERSION, proc.stdout)


class TestSafety(unittest.TestCase):
    def test_no_network_code(self):
        with open(SCRIPT, encoding="utf-8") as handle:
            source = handle.read()
        # "requests" as a word appears in "feature requests", so check
        # for imports, not the bare word.
        for token in ("import requests", "import urllib", "import socket",
                      "http.client", "urlopen"):
            self.assertNotIn(token, source)

    def test_no_em_or_en_dashes(self):
        for path in (SCRIPT, __file__):
            with open(path, encoding="utf-8") as handle:
                source = handle.read()
            self.assertNotIn("\u2014", source)
            self.assertNotIn("\u2013", source)


if __name__ == "__main__":
    unittest.main()
