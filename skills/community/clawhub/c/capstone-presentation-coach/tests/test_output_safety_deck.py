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
import deck_check as m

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


    def test_out_cannot_overwrite_slides_thesis_or_baseline(self):
        deck = self._write("deck.md", "# Design\n\n- overview\n")
        th = self._write("thesis.md", "正文转速误差 1.6%。\n")
        bl = self._write("bl.json", "{}")
        for p in (deck, th, bl):
            snap = self._read(p)
            rc, _o, e = run_cli([deck, "--thesis", th, "--baseline", bl, "--out", p, "--force"])
            self.assertEqual(rc, 2)
            self.assertIn("[out_source]", e, e)
            self.assertEqual(self._read(p), snap)


if __name__ == '__main__':
    unittest.main(verbosity=2)
