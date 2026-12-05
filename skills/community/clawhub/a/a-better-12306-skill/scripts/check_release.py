#!/usr/bin/env python3
"""Fail when tracked or unignored files look like credentials.

Runs on the GitHub Actions checkout and can be run locally before publishing to
ClawHub, which uploads every non-ignored file in the folder (unlike git push,
which only sends tracked content).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), "GitHub token"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "GitHub fine-grained token"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key"),
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "API key"),
    (re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"), "private key"),
    (
        re.compile(
            r"(?i)\b(cookie|token|password|passwd|secret)\b\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{20,}"
        ),
        "inline credential",
    ),
]

SUSPICIOUS_NAMES = re.compile(
    r"(^|/)(cookies?|credentials?|secrets?|auth|login)(\.[A-Za-z0-9]+)?\.json$"
    r"|(^|/)\.env(\.|$)"
    r"|\.pem$|\.key$"
    r"|12306_.*\.png$",
    re.IGNORECASE,
)

SKIP_NAMES = {".gitignore", ".clawhubignore", "LICENSE", "README.md", "CHANGELOG.md"}


def git_files() -> list[Path]:
    tracked = subprocess.check_output(
        ["git", "-C", str(ROOT), "ls-files", "-z"]
    ).decode("utf-8", "replace")
    untracked = subprocess.check_output(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--others", "--exclude-standard"]
    ).decode("utf-8", "replace")
    names = {name for name in (tracked + untracked).split("\0") if name}
    return [ROOT / name for name in sorted(names)]


def scan(path: Path) -> list[str]:
    rel = path.relative_to(ROOT).as_posix()
    problems: list[str] = []
    if SUSPICIOUS_NAMES.search(rel):
        problems.append(f"{rel}: suspicious filename")
    if path.name in SKIP_NAMES or path.is_symlink():
        return problems
    try:
        data = path.read_bytes()
    except OSError as exc:
        return [f"{rel}: unreadable ({exc})"]
    if b"\0" in data[:8192]:
        return problems
    text = data.decode("utf-8", "replace")
    for lineno, line in enumerate(text.splitlines(), 1):
        for pattern, label in SECRET_PATTERNS:
            if pattern.search(line):
                problems.append(f"{rel}:{lineno}: possible {label}")
    return problems


def main() -> int:
    files = git_files()
    problems: list[str] = []
    for path in files:
        problems.extend(scan(path))
    if problems:
        print("Refusing to publish: possible credentials or runtime artifacts", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        print("Remove/ignore these files and rotate any real credential.", file=sys.stderr)
        return 1
    print(f"checked {len(files)} tracked/unignored file(s): no credential patterns found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
