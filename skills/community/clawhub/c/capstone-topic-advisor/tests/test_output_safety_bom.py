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
import bom_check as m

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


    def test_out_cannot_overwrite_bom_reuse_or_received(self):
        bom = self._write("bom.csv", "name,qty\nMCU,1\n")
        reuse = self._write("reuse.csv", "name,qty\nMCU,1\n")
        recv = self._write("recv.csv", "name,qty\nMCU,1\n")
        for p in (bom, reuse, recv):
            snap = self._read(p)
            rc, _o, e = run_cli([bom, "--reuse", reuse, "--received", recv, "--out", p, "--force"])
            self.assertEqual(rc, 2)
            self.assertIn("[out_source]", e, e)
            self.assertEqual(self._read(p), snap)
        rc2, _o2, e2 = run_cli(["--demo", "--lang", "en", "--out", os.path.join(self.dir, "ok.json"), "--format", "json"])
        self.assertEqual(rc2, 0, e2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
