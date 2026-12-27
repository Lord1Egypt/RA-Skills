"""Deterministic behavior checks for keyword_coverage.py."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "keyword_coverage.py"

JD = """Support Specialist
Harbor Help Inc

Requirements:

- Zendesk experience, including ticket triage
- Strong written communication skills
- Experience writing help center articles

Nice to have:

- Slack experience
- French language skills
"""

RESUME = """Test Person
Support Specialist

SUMMARY
Support specialist working in Zendesk, writing help center articles.

EXPERIENCE
Sample Company | Support Specialist | Jan 2022 to Nov 2026
- Resolved tickets in Zendesk [E1]
- Wrote help center articles [E2]

SKILLS
Zendesk, ticket triage, written communication, Slack
"""


def run_coverage(resume_text, jd_text, extra_args=()):
    with tempfile.TemporaryDirectory() as tmp:
        resume = Path(tmp) / "resume.txt"
        jd = Path(tmp) / "posting.txt"
        resume.write_text(resume_text, encoding="utf-8")
        jd.write_text(jd_text, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "check", str(resume),
             "--jd", str(jd), "--json", *extra_args],
            capture_output=True, text=True,
        )
        return proc.returncode, json.loads(proc.stdout), proc.stdout + proc.stderr


class TestKeywordCoverage(unittest.TestCase):
    def test_required_preferred_split(self):
        code, data, _ = run_coverage(RESUME, JD)
        self.assertEqual(code, 0)
        self.assertEqual(data["required"]["missing"], [])
        self.assertEqual(data["preferred"]["missing"], ["french", "language"])

    def test_missing_terms_listed_exactly(self):
        resume = RESUME.replace("Slack", "Email")
        code, data, _ = run_coverage(resume, JD)
        self.assertIn("slack", data["preferred"]["missing"])
        self.assertNotIn("zendesk", data["required"]["missing"])

    def test_label_present_in_text_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            resume = Path(tmp) / "resume.txt"
            jd = Path(tmp) / "posting.txt"
            resume.write_text(RESUME, encoding="utf-8")
            jd.write_text(JD, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "check", str(resume),
                 "--jd", str(jd)],
                capture_output=True, text=True,
            )
            self.assertIn("Labeled estimate", proc.stdout)
            self.assertIn("not how any", proc.stdout)

    def test_whole_word_matching_only(self):
        jd = "Requirements:\n- Art skills\n"
        resume = "Artist with a fresh start.\n"
        code, data, _ = run_coverage(resume, jd)
        self.assertIn("art", data["required"]["missing"])

    def test_synonyms_apply_only_when_confirmed(self):
        jd = "Requirements:\n- Kubernetes administration\n"
        resume = "Ran k8s clusters in a lab.\n"
        code, plain, _ = run_coverage(resume, jd)
        self.assertIn("kubernetes", plain["required"]["missing"])
        with tempfile.TemporaryDirectory() as tmp:
            syn = Path(tmp) / "synonyms.md"
            syn.write_text("kubernetes = k8s\n", encoding="utf-8")
            code, data, _ = run_coverage(resume, jd, ("--synonyms", str(syn)))
            self.assertNotIn("kubernetes", data["required"]["missing"])
            self.assertEqual(data["required"]["via_synonym"]["kubernetes"], "k8s")

    def test_wrapped_requirement_line_counts(self):
        jd = "Requirements:\n- Kubernetes administration in production, CKA\n  certification required\n"
        resume = "CKA certification holder.\n"
        code, data, _ = run_coverage(resume, jd)
        self.assertNotIn("certification", data["required"]["missing"])
        self.assertNotIn("cka", data["required"]["missing"])

    def test_top_keyword_marks(self):
        code, data, _ = run_coverage(RESUME, JD)
        marks = {item["term"]: item["mark"] for item in data["top_keywords"]}
        self.assertEqual(marks.get("zendesk"), "NAILED")
        self.assertLessEqual(len(data["top_keywords"]), 15)


if __name__ == "__main__":
    unittest.main()
