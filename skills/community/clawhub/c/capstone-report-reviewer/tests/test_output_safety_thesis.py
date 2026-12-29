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
import thesis_check as m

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


    def test_out_cannot_overwrite_thesis_template_baseline_or_autobib(self):
        tex = self._write("main.tex", r"\documentclass{article}\begin{document}\cite{a}\end{document}" + "\n")
        bib = self._write("refs.bib", "@article{a,author={A},title={T},year={2020}}\n")
        tpl = self._write("tpl.md", "# 绪论\n")
        bl = self._write("baseline.json", '{"schema":"capstone-metric-baseline/v1","metrics":[]}')
        snap = {p: self._read(p) for p in (tex, bib, tpl, bl)}
        for target in (tex, bib, tpl, bl):
            rc, _o, e = run_cli([tex, "--template", tpl, "--baseline", bl, "--out", target, "--force"])
            self.assertEqual(rc, 2, target)
            self.assertIn("[out_source]", e, e)
        for p, old in snap.items():
            self.assertEqual(self._read(p), old)

    def test_no_greek_literal_and_existing_out_policy(self):
        with open(os.path.join(os.path.dirname(m.__file__), "thesis_check.py"), encoding="utf-8") as f:
            self.assertNotIn("\u03bc", f.read())
        out = self._write("r.json", "OLD")
        rc, _o, e = run_cli(["--demo", "--format", "json", "--out", out])
        self.assertEqual(rc, 2)
        self.assertIn("[out_exists]", e)
        self.assertEqual(self._read(out), "OLD")
        rc2, _o2, e2 = run_cli(["--demo", "--format", "json", "--out", out, "--force"])
        self.assertEqual(rc2, 0, e2)
        self.assertNotEqual(self._read(out), "OLD")


if __name__ == '__main__':
    unittest.main(verbosity=2)
