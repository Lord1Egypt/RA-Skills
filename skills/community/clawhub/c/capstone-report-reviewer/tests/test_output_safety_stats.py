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
import stats_chart as m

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


    def test_svg_and_report_cannot_overwrite_input_csv_or_collide(self):
        csvp = self._write("data.csv", "scheme,val\nA,1\nB,2\n")
        c0 = self._read(csvp)
        rc1, _o1, e1 = run_cli([csvp, "--out", csvp, "--force"])
        self.assertEqual((rc1, "[out_source]" in e1), (2, True), e1)
        rc2, _o2, e2 = run_cli([csvp, "--svg-out", csvp, "--force"])
        self.assertEqual((rc2, "[out_source]" in e2), (2, True), e2)
        both = os.path.join(self.dir, "both.out")
        rc3, _o3, e3 = run_cli([csvp, "--out", both, "--svg-out", both])
        self.assertEqual((rc3, "[out_source]" in e3), (2, True), e3)
        self.assertFalse(os.path.exists(both))
        self.assertEqual(self._read(csvp), c0)

    def test_demo_svg_has_synthetic_label_en(self):
        svgp = os.path.join(self.dir, "demo.svg")
        rc, _o, e = run_cli(["--demo", "--lang", "en", "--svg-out", svgp])
        self.assertEqual(rc, 0, e)
        self.assertIn("Synthetic demo", self._read(svgp))

    def test_custom_title_still_marks_demo_synthetic(self):
        import json as _json
        svgp = os.path.join(self.dir, "custom.svg")
        rc, out, e = run_cli(["--demo", "--lang", "en", "--title", "My Real Experiment Title", "--svg-out", svgp, "--format", "json"])
        self.assertEqual(rc, 0, e)
        self.assertIn("Synthetic demo data", self._read(svgp))
        d = _json.loads(out)
        self.assertTrue(d.get("syntheticDemo"), d.keys())
        _rc2, out2, _e2 = run_cli(["--demo", "--lang", "en", "--title", "Custom"])
        self.assertIn("Synthetic demo data", out2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
