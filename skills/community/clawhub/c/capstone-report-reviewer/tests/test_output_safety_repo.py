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
import repo_check as m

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


    def test_report_never_written_inside_inspected_repo(self):
        repo = os.path.join(self.dir, "repo")
        os.makedirs(repo)
        self._write(os.path.join("repo", "README.md"), "install: pip install -r requirements.txt\nrun: python app.py\n")
        self._write(os.path.join("repo", "requirements.txt"), "")
        target = os.path.join(repo, "report.md")
        rc, _o, e = run_cli([repo, "--out", target, "--lang", "en", "--force"])
        self.assertEqual(rc, 2)
        self.assertIn("[out_source]", e, e)
        self.assertFalse(os.path.exists(target))
        outside = os.path.join(self.dir, "outside.md")
        rc2, _o2, e2 = run_cli([repo, "--out", outside, "--lang", "en"])
        self.assertEqual(rc2, 0, e2)
        self.assertTrue(os.path.isfile(outside))

    def test_env_files_are_not_read(self):
        self.assertFalse(m._is_text_file(".env"))
        self.assertFalse(m._is_text_file(".env.local"))
        self.assertTrue(m._is_text_file("main.py"))


if __name__ == '__main__':
    unittest.main(verbosity=2)
