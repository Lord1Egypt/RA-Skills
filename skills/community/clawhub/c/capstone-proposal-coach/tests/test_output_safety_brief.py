#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Output-path safety regression tests (stdlib only; temp files inside tests/)."""
import atexit
import io
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import brief_check as m

_TMP_ROOT = tempfile.mkdtemp(prefix="_ut_", dir=HERE)
atexit.register(lambda: shutil.rmtree(_TMP_ROOT, ignore_errors=True))


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = m.main(argv)
    return code, out.getvalue(), err.getvalue()


class OutputSafetyTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="os_", dir=_TMP_ROOT)

    def _write(self, name, text):
        p = os.path.join(self.dir, name)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return p

    def _read(self, p):
        with open(p, "r", encoding="utf-8") as f:
            return f.read()


    def test_out_cannot_overwrite_brief_or_plan_even_with_force(self):
        brief = self._write("brief.md", "1. The thesis must cite at least 25 references.\n")
        plan = self._write("plan.md", "We will cite 30 references and submit a report.\n")
        b0, p0 = self._read(brief), self._read(plan)
        for argv in ([brief, "--plan", plan, "--out", brief],
                     [brief, "--plan", plan, "--out", brief, "--force"],
                     [brief, "--plan", plan, "--out", os.path.join(self.dir, ".", "plan.md"), "--force"]):
            rc, _o, e = run_cli(argv)
            self.assertEqual(rc, 2, e)
            self.assertIn("[out_source]", e, e)
        self.assertEqual(self._read(brief), b0)
        self.assertEqual(self._read(plan), p0)

    def test_ledger_out_collision_rejected(self):
        ledger = self._write("ledger.csv", "Task,Priority,Due,Status,Deliverable\nA,Must,2026-04-01,open,doc\n")
        l0 = self._read(ledger)
        rc, _o, e = run_cli(["--ledger", ledger, "--out", ledger, "--lang", "en"])
        self.assertEqual(rc, 2)
        self.assertIn("[out_source]", e)
        self.assertEqual(self._read(ledger), l0)

    def test_existing_unrelated_out_needs_force_and_leaves_no_tmp(self):
        brief = self._write("brief.md", "1. The thesis must cite at least 25 references.\n")
        out = self._write("report.md", "KEEP")
        rc, _o, e = run_cli([brief, "--out", out, "--lang", "en"])
        self.assertEqual(rc, 2)
        self.assertIn("[out_exists]", e, e)
        self.assertEqual(self._read(out), "KEEP")
        rc2, _o2, e2 = run_cli([brief, "--out", out, "--force", "--lang", "en"])
        self.assertEqual(rc2, 0, e2)
        self.assertNotEqual(self._read(out), "KEEP")
        self.assertFalse([n for n in os.listdir(self.dir) if n.endswith(".tmp") or n.startswith(".out-")])


if __name__ == '__main__':
    unittest.main(verbosity=2)
