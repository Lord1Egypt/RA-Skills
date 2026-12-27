#!/usr/bin/env python3
"""Tests for freelancer-contract-review (sample v0.1.0). Stdlib unittest only.

Run from the skill folder:
    python3 -m unittest tests.test_contract_scan -v
Every test drives the real CLI through `subprocess` against the sample
contracts, so a finding is only real if the shipped script produces it.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "contract_scan.py")
SAFE = os.path.join(ROOT, "samples", "safe-contract.md")
ABUSIVE = os.path.join(ROOT, "samples", "abusive-contract.md")


class ContractScanCase(unittest.TestCase):
    def cli(self, *args, expect=None):
        proc = subprocess.run(
            [sys.executable, SCRIPT, *args],
            capture_output=True, text=True)
        if expect is not None:
            self.assertEqual(proc.returncode, expect,
                             "cmd %r rc=%d: %s %s" % (args, proc.returncode,
                                                     proc.stdout, proc.stderr))
        return proc

    def scan_json(self, path, doc_type="contract"):
        proc = self.cli("scan", path, "--type", doc_type, "--json")
        return json.loads(proc.stdout)

    def test_safe_contract_is_clean(self):
        proc = self.cli("scan", SAFE, expect=0)
        self.assertIn("No flags found", proc.stdout)
        data = self.scan_json(SAFE)
        self.assertEqual(data["findings"], [])

    def test_abusive_contract_finds_seventeen(self):
        proc = self.cli("scan", ABUSIVE, expect=1)
        data = self.scan_json(ABUSIVE)
        ids = [f["id"] for f in data["findings"]]
        self.assertEqual(len(ids), 17)
        walk = [f for f in data["findings"] if f["severity"] == "walk-away"]
        self.assertEqual(len(walk), 7)
        self.assertIn("Findings: 17 (7 walk-away, 10 fixable)", proc.stdout)

    def test_walk_away_ids_present(self):
        data = self.scan_json(ABUSIVE)
        ids = set(f["id"] for f in data["findings"])
        for wanted in ("PAY-DISCRETION", "IP-EARLY", "IP-GRAB", "WFH-GRAB",
                       "EXIT-ONE-SIDED", "NONCOMPETE-BROAD", "INDEMNITY-NO-CAP"):
            self.assertIn(wanted, ids)

    def test_every_finding_carries_a_verbatim_quote(self):
        with open(ABUSIVE, encoding="utf-8") as fh:
            text = fh.read()
        data = self.scan_json(ABUSIVE)
        quoted = [f for f in data["findings"] if f["quote"]]
        self.assertEqual(len(quoted), 12)  # 12 pattern rules, 5 missing checks
        for f in quoted:
            self.assertIn(f["quote"], text,
                          "quote not verbatim for %s: %r" % (f["id"], f["quote"]))

    def test_discretion_quote_is_exact(self):
        data = self.scan_json(ABUSIVE)
        f = [x for x in data["findings"] if x["id"] == "PAY-DISCRETION"][0]
        self.assertIn("sole discretion", f["quote"])

    def test_kill_fee_missing_is_flagged(self):
        data = self.scan_json(ABUSIVE)
        ids = [f["id"] for f in data["findings"]]
        self.assertIn("M-KILLFEE", ids)

    def test_net_90_is_flagged(self):
        data = self.scan_json(ABUSIVE)
        ids = [f["id"] for f in data["findings"]]
        self.assertIn("PAY-LONG", ids)

    def test_ip_before_payment_is_flagged(self):
        data = self.scan_json(ABUSIVE)
        ids = [f["id"] for f in data["findings"]]
        self.assertIn("IP-EARLY", ids)

    def test_missing_clauses_flagged_on_tiny_contract(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            fh.write("Scope of work: build a landing page.\n")
            path = fh.name
        try:
            data = self.scan_json(path)
            ids = [f["id"] for f in data["findings"]]
            for wanted in ("M-PAYMENT", "M-IP", "M-KILLFEE", "M-TERMINATION"):
                self.assertIn(wanted, ids)
        finally:
            os.unlink(path)

    def test_report_header_carries_the_boundary(self):
        proc = self.cli("scan", ABUSIVE, expect=1)
        self.assertIn("NOT LEGAL ADVICE", proc.stdout)

    def test_json_output_shape(self):
        data = self.scan_json(ABUSIVE)
        self.assertEqual(data["type"], "contract")
        self.assertIn("NOT LEGAL ADVICE", data["disclaimer"])
        for f in data["findings"]:
            self.assertIn(f["severity"], ("walk-away", "fixable"))
            self.assertTrue(f["title"])
            self.assertTrue(f["ask"])

    def test_nda_generation_and_clean_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "nda.md")
            proc = self.cli("nda", "--output", out, expect=0)
            self.assertIn("wrote mutual NDA template", proc.stdout)
            with open(out, encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("NOT LEGAL ADVICE", text)
            self.assertIn("Two (2) years", text)
            self.assertIn("portfolio", text)
            self.assertNotIn("non-compete", text.lower())
            clean = self.cli("scan", out, "--type", "nda", expect=0)
            self.assertIn("No flags found", clean.stdout)

    def test_checklist_prints_twelve_flags_and_eight_clauses(self):
        proc = self.cli("checklist", expect=0)
        self.assertIn("12 RED FLAGS", proc.stdout)
        self.assertIn("8 CLAUSES", proc.stdout)
        self.assertIn("NOT LEGAL ADVICE", proc.stdout)

    def test_missing_file_is_usage_error(self):
        self.cli("scan", "/nonexistent/contract.md", expect=2)

    def test_walk_away_sorting_comes_first(self):
        data = self.scan_json(ABUSIVE)
        severities = [f["severity"] for f in data["findings"]]
        self.assertEqual(severities, sorted(severities, key=lambda s: 0 if s == "walk-away" else 1))


if __name__ == "__main__":
    unittest.main()
