"""Privacy guard for the honest-job-hunt bundle.

Checks the location chosen for a master profile before personal
details are written into it:

1. If the path sits inside a git work tree with a remote, warn
   loudly and exit 1, unless --confirm-private is passed after
   the user verified the remote repository is private.
2. If the repository .gitignore does not cover the profile
   filename, report a finding.
3. If the profile file exists and holds salary expectations
   with numbers, warn that salary details stay local only.

The guard cannot verify privateness from the local machine.
A private repository can be made public later by one settings
change. Local only, outside any repository, is the safest
home, and the guard says so.

Usage:
    python3 scripts/privacy_guard.py check --profile ~/job-hunt/master-profile.md
    python3 scripts/privacy_guard.py check --profile ./master-profile.md --confirm-private --json

Exit codes: 0 = clean, 1 = findings, 2 = usage error.
"""

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys

SALARY_RE = re.compile(r"salary.{0,40}\d|expected.{0,20}salary|\$\s?\d[\d,]*", re.IGNORECASE)


def find_git_root(path):
    current = os.path.abspath(os.path.dirname(path))
    while True:
        if os.path.isdir(os.path.join(current, ".git")):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return None
        current = parent


def git_remote(root):
    try:
        out = subprocess.run(
            ["git", "config", "--get", "remote.origin.url"],
            cwd=root, capture_output=True, text=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    remote = out.stdout.strip()
    return remote or None


def gitignore_covers(root, profile_path):
    ignore_file = os.path.join(root, ".gitignore")
    if not os.path.exists(ignore_file):
        return False
    rel = os.path.relpath(os.path.abspath(profile_path), root)
    base = os.path.basename(profile_path)
    for line in open(ignore_file, encoding="utf-8").read().splitlines():
        pattern = line.strip()
        if not pattern or pattern.startswith("#"):
            continue
        if fnmatch.fnmatch(base, pattern) or fnmatch.fnmatch(rel, pattern):
            return True
        if pattern.endswith("/") and rel.startswith(pattern):
            return True
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Privacy guard for the master profile.")
    parser.add_argument("command", choices=["check"])
    parser.add_argument("--profile", required=True, help="Master profile path")
    parser.add_argument("--confirm-private", action="store_true",
                        help="User verified the remote repository is private")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    profile = os.path.abspath(os.path.expanduser(args.profile))
    findings = []
    notes = []

    root = find_git_root(profile)
    remote = git_remote(root) if root else None
    if root is None:
        notes.append("Profile path is not inside a git repository. This is the safest home.")
    else:
        notes.append("Profile path sits inside git work tree: %s" % root)
        if remote:
            if args.confirm_private:
                notes.append("Remote %s: user confirmed the repository is private." % remote)
            else:
                findings.append({
                    "kind": "git-remote",
                    "message": (
                        "STOP: the profile path is inside a git repository with remote %s. "
                        "A public fork publishes whatever is committed. Move the profile outside "
                        "any repository, or verify the remote is private and re-run with "
                        "--confirm-private." % remote
                    ),
                })
        if not gitignore_covers(root, profile):
            findings.append({
                "kind": "gitignore",
                "message": "The repository .gitignore does not cover %s. Add the filename before writing personal details." % os.path.basename(profile),
            })

    if os.path.exists(profile):
        text = open(profile, encoding="utf-8").read()
        if SALARY_RE.search(text):
            findings.append({
                "kind": "salary-details",
                "message": "The profile holds salary expectations with numbers. Keep them local only; they must never appear in a resume, letter, or shared note.",
            })
    else:
        notes.append("Profile file does not exist yet; location check only.")

    result = {"findings": findings, "notes": notes,
              "status": "PASS" if not findings else "FINDINGS"}
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        for note in notes:
            print("Note: %s" % note)
        for item in findings:
            print("FINDING: %s" % item["message"])
        print("PASS: no findings" if not findings else "FINDINGS: %d" % len(findings))
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
