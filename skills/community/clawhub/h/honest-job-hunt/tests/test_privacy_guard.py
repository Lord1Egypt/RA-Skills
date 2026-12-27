"""Behavior checks for privacy_guard.py: git remotes, gitignore, salary."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "privacy_guard.py"

PROFILE = """# Master Profile

## Contact

- Name: Test Person
- City: Halifax.
"""


def run_guard(profile_path, extra_args=()):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "check", "--profile", str(profile_path),
         "--json", *extra_args],
        capture_output=True, text=True,
    )
    return proc.returncode, json.loads(proc.stdout), proc.stdout + proc.stderr


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=True)


class TestPrivacyGuard(unittest.TestCase):
    def test_outside_any_repo_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "master-profile.md"
            profile.write_text(PROFILE, encoding="utf-8")
            code, data, _ = run_guard(profile)
            self.assertEqual(code, 0, data)
            self.assertEqual(data["status"], "PASS")

    def test_git_remote_blocks_without_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            git("init", cwd=tmp)
            git("remote", "add", "origin", "https://github.com/example/test.git", cwd=tmp)
            profile = Path(tmp) / "master-profile.md"
            profile.write_text(PROFILE, encoding="utf-8")
            code, data, _ = run_guard(profile)
            self.assertEqual(code, 1, data)
            self.assertTrue(
                any(f["kind"] == "git-remote" for f in data["findings"]), data
            )

    def test_confirm_private_plus_gitignore_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            git("init", cwd=tmp)
            git("remote", "add", "origin", "https://github.com/example/test.git", cwd=tmp)
            Path(tmp, ".gitignore").write_text("master-profile.md\n", encoding="utf-8")
            profile = Path(tmp) / "master-profile.md"
            profile.write_text(PROFILE, encoding="utf-8")
            code, data, _ = run_guard(profile, ("--confirm-private",))
            self.assertEqual(code, 0, data)

    def test_missing_gitignore_is_a_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            git("init", cwd=tmp)
            git("remote", "add", "origin", "https://github.com/example/test.git", cwd=tmp)
            profile = Path(tmp) / "master-profile.md"
            profile.write_text(PROFILE, encoding="utf-8")
            code, data, _ = run_guard(profile, ("--confirm-private",))
            self.assertEqual(code, 1, data)
            self.assertTrue(
                any(f["kind"] == "gitignore" for f in data["findings"]), data
            )

    def test_salary_details_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "master-profile.md"
            profile.write_text(
                PROFILE + "\nSalary expectations: $80,000.\n", encoding="utf-8"
            )
            code, data, _ = run_guard(profile)
            self.assertEqual(code, 1, data)
            self.assertTrue(
                any(f["kind"] == "salary-details" for f in data["findings"]), data
            )

    def test_missing_file_checks_location_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp) / "not-yet-written.md"
            code, data, _ = run_guard(profile)
            self.assertEqual(code, 0, data)
            self.assertTrue(
                any("does not exist yet" in n for n in data["notes"]), data
            )


if __name__ == "__main__":
    unittest.main()
