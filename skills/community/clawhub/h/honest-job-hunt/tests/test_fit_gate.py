"""Behavior checks for fit_gate.py: verdicts, knockouts, overrides."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "fit_gate.py"

PROFILE = """# Master Profile

## Contact

- Name: Test Person
- City: Halifax, Nova Scotia. Authorized to work in Canada.

## Experience

### Sample Company | Support Specialist | Jan 2022 to Nov 2026

- Resolved 200 tickets a week in Zendesk [E1]
- Wrote 40 help center articles [E2]
- Tools used: Zendesk, Slack [E3]

## Education

- Diploma in Business, Sample College, 2020 [E4]

## Certifications and Training

- Zendesk Support Administrator, 2023 [E5]

## Skills

- Zendesk, Slack, ticket triage, written communication
"""

JD_PROCEED = """Support Specialist
Harbor Help Inc
Onsite in Halifax. Must be authorized to work in Canada.

Requirements:

- Zendesk experience, including ticket triage
- Strong written communication skills
- Experience writing help center articles

Nice to have:

- Slack experience
"""


def run_gate(profile_text, jd_text, extra_args=()):
    with tempfile.TemporaryDirectory() as tmp:
        profile = Path(tmp) / "profile.md"
        jd = Path(tmp) / "posting.txt"
        profile.write_text(profile_text, encoding="utf-8")
        jd.write_text(jd_text, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "gate", "--master", str(profile),
             "--jd", str(jd), "--json", *extra_args],
            capture_output=True, text=True,
        )
        return proc.returncode, json.loads(proc.stdout), proc.stdout + proc.stderr


class TestFitGate(unittest.TestCase):
    def test_proceed_when_covered(self):
        code, data, _ = run_gate(PROFILE, JD_PROCEED)
        self.assertEqual(code, 0)
        self.assertEqual(data["verdict"], "PROCEED")
        self.assertEqual(data["knockouts"], [])

    def test_credential_knockout_holds(self):
        jd = JD_PROCEED.replace(
            "Strong written communication skills",
            "CKA certification required",
        )
        code, data, _ = run_gate(PROFILE, jd)
        self.assertEqual(data["verdict"], "HOLD")
        self.assertTrue(
            any(k["kind"] == "credential" and "CKA" in k["detail"]
                for k in data["knockouts"]),
            data["knockouts"],
        )

    def test_degree_knockout_holds(self):
        jd = JD_PROCEED.replace(
            "Strong written communication skills",
            "Bachelor degree required",
        )
        code, data, _ = run_gate(PROFILE, jd)
        self.assertEqual(data["verdict"], "HOLD")
        self.assertTrue(
            any(k["kind"] == "degree" for k in data["knockouts"]),
            data["knockouts"],
        )

    def test_location_mismatch_holds(self):
        jd = JD_PROCEED.replace("Onsite in Halifax", "Onsite in Toronto")
        code, data, _ = run_gate(PROFILE, jd)
        self.assertEqual(data["verdict"], "HOLD")
        self.assertTrue(
            any(k["kind"] == "location" for k in data["knockouts"]),
            data["knockouts"],
        )

    def test_authorization_unconfirmed_holds(self):
        profile = PROFILE.replace("Authorized to work in Canada.", "")
        code, data, _ = run_gate(profile, JD_PROCEED)
        self.assertEqual(data["verdict"], "HOLD")
        self.assertTrue(
            any(k["kind"] == "authorization" for k in data["knockouts"]),
            data["knockouts"],
        )

    def test_stretch_when_coverage_low_no_knockout(self):
        jd = "Requirements:\n- Rust systems programming\n- Linux kernel debugging\n"
        profile = PROFILE.replace(
            "Must be authorized to work in Canada.", ""
        ).replace("Onsite in Halifax", "")
        code, data, _ = run_gate(profile, jd)
        self.assertEqual(data["verdict"], "STRETCH")

    def test_override_recorded_and_logged(self):
        jd = JD_PROCEED.replace(
            "Strong written communication skills",
            "CKA certification required",
        )
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "notes.md"
            log.write_text("# Notes\n", encoding="utf-8")
            code, data, _ = run_gate(
                PROFILE, jd,
                ("--override", "Applying anyway: exam booked",
                 "--append-log", str(log)),
            )
            self.assertEqual(data["verdict"], "HOLD")
            self.assertEqual(data["override"], "Applying anyway: exam booked")
            self.assertIn("Applying anyway: exam booked", log.read_text(encoding="utf-8"))

    def test_example_gap_verdict_holds(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "gate", "--master",
             str(ROOT / "examples" / "02-gap-verdict" / "master-profile.md"),
             "--jd",
             str(ROOT / "examples" / "02-gap-verdict" / "posting.txt"),
             "--json"],
            capture_output=True, text=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["verdict"], "HOLD")


if __name__ == "__main__":
    unittest.main()
