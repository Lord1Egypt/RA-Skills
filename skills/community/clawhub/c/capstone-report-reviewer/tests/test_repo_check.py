#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for repo_check.py (stdlib only, temp files inside tests/ and cleaned at exit)."""
import atexit
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout, redirect_stderr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import repo_check as rc_mod


def _cleanup_tmp():
    # 清理 tests/ 下本次及历史遗留的所有 _ut_ 目录（Windows 文件锁/扫描瞬时占用时退避重试）
    import stat as _stat
    for _attempt in range(20):
        names = [d for d in os.listdir(HERE) if d.startswith("_ut_") and os.path.isdir(os.path.join(HERE, d))]
        if not names:
            return
        for nm in names:
            d = os.path.join(HERE, nm)
            def _onerr(func, p, _e):
                try:
                    os.chmod(p, _stat.S_IWRITE)
                    func(p)
                except OSError:
                    pass
            try:
                shutil.rmtree(d, onerror=_onerr)
            except OSError:
                pass
        if not any(d.startswith("_ut_") for d in os.listdir(HERE)):
            return
        time.sleep(0.2)


_TMP_ROOT = tempfile.mkdtemp(prefix="_ut_", dir=HERE)
atexit.register(_cleanup_tmp)


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = rc_mod.main(argv)
    return code, out.getvalue(), err.getvalue()


class RepoCheckTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="repo_", dir=_TMP_ROOT)

    def _write(self, rel, text):
        p = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return p

    def _good_base(self):
        self._write("README.md", "# Project\n\n## Install\nRun `pip install -r requirements.txt`.\n\n## Usage\nRun `python main.py`.\n")
        self._write("requirements.txt", "numpy>=1.24\n")
        self._write(".gitignore", "venv/\n.env\n__pycache__/\n")

    def test_demo_rc0_and_clean_en_output(self):
        c, out, _ = run_cli(["--demo", "--lang", "en"])
        self.assertEqual(c, 0, out)
        self.assertIn("FAIL 0 / WARN 0", out)
        self.assertNotRegex(out, r"[一-龥]")

    def test_secret_leak_fails_and_placeholder_allowed(self):
        self._good_base()
        self._write("config.py", 'API_KEY = "9f8e7d6c5b4a3210abcd"\nAWS = "' + "AKIA" + '1234567890ABCDEF"\n')
        self._write("other.py", 'password = "your_password_here"\n')
        c, out, _ = run_cli([self.dir, "--lang", "en", "--format", "json"])
        self.assertEqual(c, 1, out)
        data = json.loads(out)
        codes = [i["code"] for i in data["issues"]]
        self.assertIn("REPO_SECRET_LEAK", codes)
        # placeholder password line must NOT be flagged: only 2 secret lines reported
        sec = [i for i in data["issues"] if i["code"] == "REPO_SECRET_LEAK"][0]
        self.assertTrue(all("config.py" in d for d in sec["detail"]), sec["detail"])
        self.assertNotRegex(out, r"[一-龥]")

    def test_missing_readme_deps_gitignore_warn_only_default(self):
        self._write("app.py", "print('ok')\n")
        c, out, _ = run_cli([self.dir, "--lang", "en"])
        self.assertEqual(c, 0, out)  # WARN only returns 0 without --strict
        for code in ("REPO_NO_README", "REPO_NO_DEP_MANIFEST", "REPO_NO_GITIGNORE"):
            self.assertIn(code, out)
        self.assertEqual(run_cli([self.dir, "--strict"])[0], 1)

    def test_hardcoded_home_path_detected_and_node_modules_skipped(self):
        self._good_base()
        self._write("main.py", 'DATA = "' + "C:" + chr(92) + "Users" + chr(92) + "zhangsan" + chr(92) + "Desktop" + chr(92) + "data.csv" + '"\n')
        self._write("node_modules/bad/index.js", 'const k = "' + "ghp_" + '12345678901234567890123456789012"\n')
        c, out, _ = run_cli([self.dir, "--lang", "zh", "--format", "json"])
        self.assertEqual(c, 0, out)  # local path is WARN not FAIL
        data = json.loads(out)
        codes = [i["code"] for i in data["issues"]]
        self.assertIn("REPO_LOCAL_ABS_PATH", codes)
        self.assertNotIn("REPO_SECRET_LEAK", codes)  # node_modules must be ignored

    def test_missing_dir_returns_rc2_no_traceback(self):
        c, _o, err = run_cli([os.path.join(self.dir, "nonexistent"), "--lang", "en"])
        self.assertEqual(c, 2)
        self.assertIn("[ERROR]", err)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main(verbosity=2)
