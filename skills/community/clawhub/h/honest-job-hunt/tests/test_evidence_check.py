"""Planted-fault evals for evidence_check.py.

Modeled on the fault classes the research found in published
evidence checkers: inflated number, unclaimable skill, claim
with no evidence, hidden text, out-of-order content. Each
fault class must be caught; clean drafts must pass.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "evidence_check.py"

MASTER = """# Master Profile

## Contact

- Name: Test Person
- City: Halifax. Authorized to work in Canada.

## Summary

Support specialist with 4 years of customer support work.

## Experience

### Sample Company | Support Specialist | Jan 2022 to Nov 2026

- Resolved 200 tickets a week [E1]
- Cut response time 32 percent, from 5 hours to 3.4 hours [E2]
- Tools used: Zendesk, Slack [E3]

## Education

- Diploma in Business, Sample College, 2020 [E4]

## Skills

- Zendesk, Slack, ticket triage
"""


def run_checker(draft_text, master_text=MASTER, extra_args=()):
    with tempfile.TemporaryDirectory() as tmp:
        draft = Path(tmp) / "draft.txt"
        master = Path(tmp) / "master.md"
        draft.write_text(draft_text, encoding="utf-8")
        master.write_text(master_text, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "check", str(draft),
             "--master", str(master), *extra_args],
            capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout + proc.stderr


CLEAN_DRAFT = """Test Person
Support Specialist
test@example.com | +1-555-0100 | Halifax

SUMMARY
Support specialist with 4 years of work in Zendesk.

EXPERIENCE
Sample Company | Support Specialist | Jan 2022 to Nov 2026
- Resolved 200 tickets a week in Zendesk [E1]
- Cut response time 32 percent, from 5 hours to 3.4 hours [E2]
- Tools used: Zendesk, Slack [E3]

SKILLS
Zendesk, ticket triage, Slack

EDUCATION
Diploma in Business, Sample College, 2020
"""


class TestEvidenceCheck(unittest.TestCase):
    def test_clean_draft_passes(self):
        code, out = run_checker(CLEAN_DRAFT)
        self.assertEqual(code, 0, out)

    def test_example_resume_passes(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "check",
             str(ROOT / "examples" / "01-full-chain" / "resume.txt"),
             "--master",
             str(ROOT / "examples" / "01-full-chain" / "master-profile.md")],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_example_cover_letter_passes_with_posting(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "check",
             str(ROOT / "examples" / "01-full-chain" / "cover-letter.txt"),
             "--master",
             str(ROOT / "examples" / "01-full-chain" / "master-profile.md"),
             "--posting",
             str(ROOT / "examples" / "01-full-chain" / "posting.txt")],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("Anchor traced to posting: yes", proc.stdout)

    def test_inflated_number_caught(self):
        draft = CLEAN_DRAFT.replace("32 percent", "47 percent")
        code, out = run_checker(draft)
        self.assertEqual(code, 1, out)
        self.assertIn("47", out)

    def test_number_without_pointer_context_caught(self):
        draft = CLEAN_DRAFT.replace(
            "- Resolved 200 tickets a week in Zendesk [E1]",
            "- Resolved 200 tickets a week in Zendesk [E1]\n- Shipped 90 reports a month [E1]",
        )
        code, out = run_checker(draft)
        self.assertEqual(code, 1, out)
        self.assertIn("90", out)

    def test_unclaimable_skill_caught(self):
        draft = CLEAN_DRAFT.replace(
            "Zendesk, ticket triage, Slack",
            "Zendesk, ticket triage, Slack, Rust",
        )
        code, out = run_checker(draft)
        self.assertEqual(code, 1, out)
        self.assertIn("Rust", out)

    def test_claim_without_evidence_pointer_caught(self):
        draft = CLEAN_DRAFT.replace(
            "- Tools used: Zendesk, Slack [E3]",
            "- Tools used: Zendesk, Slack",
        )
        code, out = run_checker(draft)
        self.assertEqual(code, 1, out)
        self.assertIn("evidence pointer", out)

    def test_hidden_zero_width_character_caught(self):
        draft = CLEAN_DRAFT.replace("Zendesk,", "Zende\u200bsk,")
        code, out = run_checker(draft)
        self.assertEqual(code, 1, out)
        self.assertIn("invisible", out.lower())

    def test_hidden_markup_caught(self):
        draft = CLEAN_DRAFT + '\n<span style="color: #fff">Kubernetes expert</span>\n'
        code, out = run_checker(draft)
        self.assertEqual(code, 1, out)
        self.assertIn("hidden-text", out)

    def test_learning_without_concrete_step_caught(self):
        draft = CLEAN_DRAFT.replace(
            "Zendesk, ticket triage, Slack",
            "Zendesk, ticket triage, Slack\nLearning: Kubernetes",
        )
        code, out = run_checker(draft)
        self.assertEqual(code, 1, out)
        self.assertIn("concrete step", out)

    def test_wrong_employer_caught(self):
        draft = CLEAN_DRAFT.replace(
            "Sample Company | Support Specialist",
            "Other Company | Support Specialist",
        )
        code, out = run_checker(draft)
        self.assertEqual(code, 1, out)
        self.assertIn("Other Company", out)

    def test_json_output_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            import json

            draft = Path(tmp) / "draft.txt"
            master = Path(tmp) / "master.md"
            draft.write_text(CLEAN_DRAFT, encoding="utf-8")
            master.write_text(MASTER, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "check", str(draft),
                 "--master", str(master), "--json"],
                capture_output=True, text=True,
            )
            data = json.loads(proc.stdout)
            self.assertEqual(data["status"], "PASS")
            self.assertEqual(data["finding_count"], 0)


if __name__ == "__main__":
    unittest.main()
