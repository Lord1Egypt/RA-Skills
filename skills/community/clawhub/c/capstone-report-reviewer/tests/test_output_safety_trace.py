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
import trace_check as m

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


    def test_baseline_and_report_cannot_overwrite_input_or_each_other(self):
        src = self._write("trace.csv", "ID,Priority,Target,Measured\nR1,Must,<=2%,1.6%\n")
        s0 = self._read(src)
        rc1, _o1, e1 = run_cli([src, "--export-baseline", src, "--force"])
        self.assertEqual((rc1, "[out_source]" in e1), (2, True), e1)
        rc2, _o2, e2 = run_cli([src, "--out", src])
        self.assertEqual((rc2, "[out_source]" in e2), (2, True), e2)
        self.assertEqual(self._read(src), s0)
        both = os.path.join(self.dir, "same.json")
        rc3, _o3, e3 = run_cli(["--demo", "--out", both, "--export-baseline", both])
        self.assertEqual((rc3, "[out_source]" in e3), (2, True), e3)
        self.assertFalse(os.path.exists(both))

    def test_baseline_export_and_report_normal(self):
        bp = os.path.join(self.dir, "baseline.json")
        op = os.path.join(self.dir, "report.json")
        rc, _o, e = run_cli(["--demo", "--lang", "en", "--export-baseline", bp, "--out", op, "--format", "json"])
        self.assertEqual(rc, 0, e)
        self.assertTrue(os.path.isfile(bp) and os.path.isfile(op))

    def test_existing_baseline_file_requires_explicit_force(self):
        bp = self._write("base.json", "OLD-BASELINE")
        rc1, _o1, e1 = run_cli(["--demo", "--export-baseline", bp])
        self.assertEqual(rc1, 2)
        self.assertIn("[out_exists]", e1, e1)
        self.assertEqual(self._read(bp), "OLD-BASELINE")
        rc2, _o2, e2 = run_cli(["--demo", "--export-baseline", bp, "--force"])
        self.assertEqual(rc2, 0, e2)
        self.assertNotEqual(self._read(bp), "OLD-BASELINE")


if __name__ == '__main__':
    unittest.main(verbosity=2)
