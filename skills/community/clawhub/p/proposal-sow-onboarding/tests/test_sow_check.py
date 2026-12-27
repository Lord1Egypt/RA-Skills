"""Tests for scripts/sow_check.py. Stdlib only. Planted-fault style."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "sow_check.py"

CLEAN_SOW = """# Statement of Work: Test Project

STATUS: DRAFT

> NOT LEGAL ADVICE. Starting point only.

## 1. Background

Client needs a booking page (discovery notes, 2026-11-10).

## 2. Objectives

Visitors can request a booking without calling.

## 3. Scope

| # | Deliverable | Format | Acceptance check |
|---|-------------|--------|------------------|
| 1 | Booking page | Web page | Form submits and confirms by email |

## 4. Out of scope

Any work not listed in section 3 is excluded, including logo
redesign. Out-of-scope requests go through change control.

## 5. Timeline

| Milestone | Date | Depends on |
|-----------|------|------------|
| Delivery | 2026-12-01 | Content, due 2026-11-20 |

## 6. Client responsibilities

- Content, due 2026-11-20.
- One consolidated written feedback list per round.

## 7. Assumptions

- Revision rounds: up to two (2) rounds per deliverable.

## 8. Fees and payment schedule

Math: 16 hrs x $150 = $2,400 (rates file).
Deposit $1,200 on signature, balance $1,200 on delivery.
Deemed acceptance: ten business days after delivery unless
the client gives written notice of specific defects.

## 9. Change control

Any request outside scope goes through a written Change
Order: request, estimate, written approval, then work.

## 10. Revision policy

Two (2) rounds of consolidated revisions per deliverable.
Corrections to errors are not revisions and carry no charge.

## 11. Clauses

Intellectual property: upon full payment, the freelancer
assigns all rights in the deliverables. Until full payment,
the freelancer retains all rights.
Termination: 10 days written notice, payment for work
performed. Confidentiality and liability cap apply.

## Signatures

Client: ____ Date: ____
Freelancer: ____ Date: ____
"""

CLEAN_PROPOSAL = """# Proposal: Test Project

STATUS: DRAFT

> Not legal advice. Prices come from the rates file.

## The problem, in your words

> "We answer the same question all day." (discovery notes)

## Recommended approach

One page, one form, one confirmation email.

## Options

Core: $2,400. Math: 16 hrs x $150 (rates file).
Starter: $900. Math: 6 hrs x $150 (rates file).

## Open questions

1. Who supplies the content? Owner: client.

## Next step

Reply with the chosen option by 2026-11-20.
"""

CLEAN_CHANGE_ORDER = """# Change Order: 01 for SOW v1.0

STATUS: DRAFT

> NOT LEGAL ADVICE. No work starts until written approval.

## Original scope line

"Booking page" in section 3 of SOW v1.0.

## Request

"Add a blog." (client email, 2026-11-26)

## Category

[x] Change Order (expands scope, priced, approval required)

## New scope

Blog index plus three starter posts, with acceptance checks.

## Fee impact

Math: 4 hrs x $150 = $600 (rates file). Fee delta $600.

## Timeline impact

Three days added. New delivery date 2026-12-04.

## Approval

Client: ____ Date: ____
"""


def run_check(text, doc_type=None, extra_args=()):
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "draft.md"
        target.write_text(text, encoding="utf-8")
        cmd = [sys.executable, str(SCRIPT), "check", str(target)]
        if doc_type:
            cmd += ["--type", doc_type]
        cmd += list(extra_args)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return proc


class TestSowCheck(unittest.TestCase):
    def test_clean_sow_passes(self):
        proc = run_check(CLEAN_SOW, "sow")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_clean_proposal_passes(self):
        proc = run_check(CLEAN_PROPOSAL, "proposal")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_clean_change_order_passes(self):
        proc = run_check(CLEAN_CHANGE_ORDER, "change-order")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_missing_section_fails(self):
        broken = CLEAN_SOW.replace("## 6. Client responsibilities\n", "")
        proc = run_check(broken, "sow")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("client responsibilities", proc.stdout)

    def test_placeholder_price_fails(self):
        broken = CLEAN_SOW.replace("$2,400", "$XXX")
        proc = run_check(broken, "sow")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("placeholder", proc.stdout)

    def test_todo_marker_fails(self):
        broken = CLEAN_SOW.replace("Booking page", "Booking page TODO")
        proc = run_check(broken, "sow")
        self.assertEqual(proc.returncode, 1)

    def test_confirm_price_warns(self):
        marked = CLEAN_SOW.replace(
            "Math: 16 hrs x $150 = $2,400 (rates file).",
            "Math: 16 hrs x $150 = $2,400 CONFIRM.",
        )
        proc = run_check(marked, "sow")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("unconfirmed", proc.stdout)

    def test_no_pricing_basis_warns(self):
        bare = CLEAN_SOW.replace("(rates file)", "").replace("$150", "$150")
        bare = bare.replace("rates file", "")
        proc = run_check(bare, "sow")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("pricing basis", proc.stdout)

    def test_revision_cap_missing_fails(self):
        broken = CLEAN_SOW.replace("two (2) rounds", "several rounds")
        broken = broken.replace("Two (2) rounds", "Several rounds")
        proc = run_check(broken, "sow")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("revision cap", proc.stdout)

    def test_ip_on_payment_missing_fails(self):
        broken = CLEAN_SOW.replace("upon full payment", "upon delivery")
        broken = broken.replace("Until full payment", "Until delivery")
        proc = run_check(broken, "sow")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("full payment", proc.stdout)

    def test_missing_disclaimer_fails(self):
        broken = CLEAN_SOW.replace("NOT LEGAL ADVICE", "READ THIS")
        proc = run_check(broken, "sow")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("disclaimer", proc.stdout)

    def test_signed_is_info_not_failure(self):
        signed = CLEAN_SOW.replace("STATUS: DRAFT", "STATUS: SIGNED")
        proc = run_check(signed, "sow")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("SIGNED", proc.stdout)

    def test_type_detection(self):
        proc = run_check(CLEAN_SOW)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("[sow]", proc.stdout)

    def test_missing_file_is_usage_error(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "check", "/nonexistent/draft.md"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 2)

    def test_json_output_shape(self):
        proc = run_check(CLEAN_SOW, "sow", ["--json"])
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual(
            set(data),
            {"file", "type", "ok", "unconfirmed_prices", "errors",
             "warnings", "info"},
        )
        self.assertTrue(data["ok"])
        self.assertEqual(data["unconfirmed_prices"], 0)

    def test_rates_file_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "draft.md"
            target.write_text(CLEAN_SOW, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "check", str(target),
                 "--rates", str(Path(tmp) / "missing-rates.md")],
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("rates file not found", proc.stdout)

    def test_shipped_example_sow_passes(self):
        example = ROOT / "examples" / "01-full-chain" / "sow.md"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "check", str(example)],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_shipped_example_proposal_passes(self):
        example = ROOT / "examples" / "01-full-chain" / "proposal.md"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "check", str(example)],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
