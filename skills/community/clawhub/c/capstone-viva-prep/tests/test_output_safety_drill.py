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
import drill_tracker as m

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


    def test_out_cannot_overwrite_log_before_add_or_from_refs(self):
        log = self._write("log.csv", "q,r\nQ1,1\n")
        l0 = self._read(log)
        for extra in (["--add", "Q2", "--round", "1", "--scores", "4,4,5"], []):
            rc, _o, e = run_cli([log, "--out", log, "--force"] + extra)
            self.assertEqual(rc, 2)
            self.assertIn("[out_source]", e, e)
            self.assertEqual(self._read(log), l0)
        refs = self._write("paper.md", "[1] Author. Title. 2020.\n")
        rc2, _o2, e2 = run_cli(["--from-refs", refs, "--out", refs])
        self.assertEqual((rc2, "[out_source]" in e2), (2, True), e2)
        self.assertEqual(self._read(refs), "[1] Author. Title. 2020.\n")


if __name__ == '__main__':
    unittest.main(verbosity=2)
