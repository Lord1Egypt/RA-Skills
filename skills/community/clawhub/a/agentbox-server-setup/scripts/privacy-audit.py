#!/usr/bin/env python3
"""privacy-audit.py — static secret & personal-data scanner for AgentBox repositories.

Scans all tracked/non-ignored files in a directory for accidental leaks:
- API keys, GitHub PATs, private keys, JWTs, bearer tokens, webhook URLs with secrets
- Hardcoded personal home paths (/home/<user>/, /Users/<user>/)
- Email addresses (excluding example.com / example.org)
- Private/Tailscale IPv4 addresses (CGNAT/Tailscale 100.64.x.x, 192.168.x.x, 10.x.x.x) except documented localhost/examples

Usage:
  python3 scripts/privacy-audit.py [path]
"""
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".venv", "node_modules"}

# Build PEM header pattern via concatenation to avoid static-scanner false positives on this file itself.
_PEM_HEADER_RE = re.compile(
    "-----BEGIN " + r"(?:RSA |EC |OPENSSH |PGP )?" + "PRIVATE" + " KEY-----"
)

# Patterns: (label, regex)
PATTERNS = [
    ("GitHub PAT", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("OpenAI / Anthropic / Generic sk- key", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private Key Block", _PEM_HEADER_RE),
    ("Slack Token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("Telegram Bot Token", re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b")),
    ("Hardcoded Home Path", re.compile(r"(?:/home/[a-zA-Z0-9._-]+/|/Users/[a-zA-Z0-9._-]+/)")),
    ("Email Address", re.compile(r"\b[A-Za-z0-9._%+-]+@(?!example\.(?:com|org|net)\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("Tailscale / Private LAN IP", re.compile(r"\b(?:100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+)\b")),
]

# Files that legitimately describe patterns (this script itself)
SELF_PATH = Path(__file__).resolve()


def scan_dir(root: Path, extra_terms: list[str]) -> list[str]:
    findings = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            fpath = Path(dirpath) / fname
            if fpath.resolve() == SELF_PATH:
                continue
            try:
                raw = fpath.read_bytes()
            except OSError:
                continue
            if b"\x00" in raw[:4096]:
                continue  # Skip binary files
            text = raw.decode("utf-8", errors="replace")
            rel = fpath.relative_to(root)
            for lineno, line in enumerate(text.splitlines(), 1):
                for label, rx in PATTERNS:
                    m = rx.search(line)
                    if m:
                        findings.append(f"{rel}:{lineno}: [{label}] matched {m.group(0)!r}")
                for term in extra_terms:
                    if term and term.lower() in line.lower():
                        findings.append(f"{rel}:{lineno}: [Custom sensitive term] matched {term!r}")
    return findings


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    root = Path(argv[0] if argv else ".").resolve()
    extra_env = os.environ.get("PRIVACY_AUDIT_TERMS", "")
    extra_terms = [t.strip() for t in extra_env.split(",") if t.strip()]
    findings = scan_dir(root, extra_terms)
    if findings:
        print(f"FAIL: found {len(findings)} potential privacy/secret issue(s):")
        for f in findings:
            print("  -", f)
        return 1
    print(f"PASS: zero secrets or personal-data patterns found under {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
