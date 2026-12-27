#!/usr/bin/env python3
"""
ShipSafe — Local-First Code Security & Pre-Deploy Secret Scanner (Zero Dependencies)

100% offline static scanner for Next.js, React, Node.js, Python, FastAPI, Django, and Docker repos.
Automatically redacts matched secret values so raw credentials are never printed.

Usage:
  python scripts/scan_repo.py --path .
  python scripts/scan_repo.py --path ./backend --fail-on high
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "out",
    ".turbo",
    ".cache",
    "coverage",
}

SCAN_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".json",
    ".yml",
    ".yaml",
    ".toml",
    ".sh",
    ".env",
    ".dockerfile",
}

MAX_FILE_BYTES = 512 * 1024

# (rule_id, severity, title, regex, fix, is_secret)
RULES: List[Tuple[str, str, str, re.Pattern, str, bool]] = [
    (
        "SEC-001",
        "CRITICAL",
        "AWS Access Key ID exposed",
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "Move AWS key to environment variables / IAM role and rotate immediately in AWS IAM.",
        True,
    ),
    (
        "SEC-002",
        "CRITICAL",
        "API Secret Key exposed (OpenAI / Stripe / Groq)",
        re.compile(r"\b(?:sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{20,}|sk_live_[A-Za-z0-9]{16,}|gsk_[A-Za-z0-9]{20,})\b"),
        "Remove hardcoded API key from source code, load via process.env / os.getenv, and revoke/rotate key.",
        True,
    ),
    (
        "SEC-003",
        "CRITICAL",
        "GitHub Personal Access Token exposed",
        re.compile(r"\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b"),
        "Revoke token in GitHub Settings -> Developer Settings and use GitHub Secrets / env vars.",
        True,
    ),
    (
        "SEC-004",
        "CRITICAL",
        "Google / Firebase API Key exposed",
        re.compile(r"\bAIza[0-9A-Za-z\-_]{30,}\b"),
        "Restrict key by HTTP referrer/IP or move to server-side env vars.",
        True,
    ),
    (
        "SEC-005",
        "CRITICAL",
        "Database Connection String with Password",
        re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^:\s'\"`]+:[^@\s'\"`]{4,}@[^\s'\"`]+"),
        "Store DATABASE_URL in .env / platform secrets and never commit credentials to git.",
        True,
    ),
    (
        "SEC-006",
        "CRITICAL",
        "Private Cryptographic Key material in source",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        "Remove private key from repository immediately and inject via secret manager.",
        True,
    ),
    (
        "OWASP-001",
        "HIGH",
        "Dynamic code execution via eval() or exec()",
        re.compile(r"\b(?:eval|exec)\s*\("),
        "Replace eval()/exec() with safe parsers (json.loads, ast.literal_eval, or explicit dispatch).",
        False,
    ),
    (
        "OWASP-002",
        "HIGH",
        "Command injection risk (subprocess shell=True)",
        re.compile(r"subprocess\.\w+\([^)]*shell\s*=\s*True"),
        "Pass command arguments as a list with shell=False to prevent shell injection.",
        False,
    ),
    (
        "OWASP-003",
        "HIGH",
        "Unsafe deserialization via pickle.loads()",
        re.compile(r"\bpickle\.loads?\s*\("),
        "Use JSON or a validated schema serializer instead of pickle for untrusted data.",
        False,
    ),
    (
        "OWASP-004",
        "HIGH",
        "Potential SQL Injection via formatted query string",
        re.compile(r"(?:execute|raw)\s*\(\s*f['\"`]\s*(?:SELECT|INSERT|UPDATE|DELETE)\b", re.IGNORECASE),
        "Use parameterized SQL queries / ORM bound parameters instead of f-strings.",
        False,
    ),
    (
        "OWASP-005",
        "HIGH",
        "XSS risk via dangerouslySetInnerHTML or innerHTML",
        re.compile(r"(?:dangerouslySetInnerHTML|\.innerHTML\s*=)"),
        "Render plain React text nodes or sanitize HTML with DOMPurify before rendering.",
        False,
    ),
    (
        "OWASP-006",
        "HIGH",
        "TLS certificate verification disabled (verify=False)",
        re.compile(r"\bverify\s*=\s*False\b"),
        "Remove verify=False so HTTPS certificates are strictly validated.",
        False,
    ),
    (
        "CFG-001",
        "MEDIUM",
        "Overly permissive wildcard CORS (*)",
        re.compile(r"(?:allow_origins\s*=\s*\[\s*['\"]\*['\"]\s*\]|Access-Control-Allow-Origin['\"]?\s*[:=]\s*['\"]\*['\"])"),
        "Restrict CORS origins to your explicit production and localhost frontend URLs.",
        False,
    ),
    (
        "CFG-002",
        "MEDIUM",
        "Hardcoded weak JWT or App Secret fallback",
        re.compile(r"(?:JWT_SECRET|SECRET_KEY)\s*=\s*['\"](?:secret|changeme|dev-secret|123456|password)['\"]", re.IGNORECASE),
        "Require a strong random 32+ byte secret via environment variable in production.",
        False,
    ),
    (
        "CFG-003",
        "MEDIUM",
        "Debug mode enabled (DEBUG = True)",
        re.compile(r"^\s*DEBUG\s*=\s*True\b"),
        "Load DEBUG from an environment variable defaulting to False in production.",
        False,
    ),
]

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 12, "MEDIUM": 5}
SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}


def _redact(match_text: str) -> str:
    clean = match_text.strip()
    if len(clean) <= 10:
        return "****"
    return f"{clean[:6]}...****"


def _should_scan(path: Path) -> bool:
    name_low = path.name.lower()
    if name_low in {"dockerfile", ".env", ".env.local"}:
        return True
    if name_low.endswith(".example") or name_low.endswith(".sample"):
        return False
    return path.suffix.lower() in SCAN_EXTENSIONS


def scan_repository(target_path: str) -> Dict[str, Any]:
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Target path does not exist: {root}")

    findings: List[Dict[str, Any]] = []
    files_scanned = 0

    # Hygiene check: .env present without .gitignore rule
    env_file = root / ".env"
    gitignore_file = root / ".gitignore"
    if env_file.exists():
        gi_text = gitignore_file.read_text(encoding="utf-8", errors="ignore") if gitignore_file.exists() else ""
        if ".env" not in gi_text:
            findings.append(
                {
                    "rule_id": "HYG-001",
                    "severity": "CRITICAL",
                    "title": ".env file exists without .env entry in .gitignore",
                    "file": ".gitignore",
                    "line": 1,
                    "snippet": ".env is not ignored by git",
                    "fix": "Add '.env' and '.env.local' to .gitignore immediately before running git add.",
                }
            )

    file_iter = [root] if root.is_file() else []
    if root.is_dir():
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fname in filenames:
                fp = Path(dirpath) / fname
                if _should_scan(fp):
                    file_iter.append(fp)

    for fp in file_iter:
        # Never flag scanner itself if run on its own skill folder
        if fp.name == "scan_repo.py":
            continue
        try:
            if fp.stat().st_size > MAX_FILE_BYTES:
                continue
            text = fp.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        files_scanned += 1
        rel = fp.relative_to(root).as_posix() if root.is_dir() else fp.name
        is_env = fp.name.lower().startswith(".env")

        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped.startswith("//"):
                continue
            for rule_id, sev, title, pattern, fix, is_secret in RULES:
                # In .env files, skip normal secret key presence if .env is properly gitignored
                if is_env and is_secret:
                    continue
                m = pattern.search(line)
                if m:
                    snippet = _redact(m.group(0)) if is_secret else stripped[:100]
                    findings.append(
                        {
                            "rule_id": rule_id,
                            "severity": sev,
                            "title": title,
                            "file": rel,
                            "line": lineno,
                            "snippet": snippet,
                            "fix": fix,
                        }
                    )

    findings.sort(key=lambda x: (SEVERITY_ORDER.get(x["severity"], 9), x["file"], x["line"]))

    counts = {
        "CRITICAL": sum(1 for f in findings if f["severity"] == "CRITICAL"),
        "HIGH": sum(1 for f in findings if f["severity"] == "HIGH"),
        "MEDIUM": sum(1 for f in findings if f["severity"] == "MEDIUM"),
    }

    penalty = (
        counts["CRITICAL"] * SEVERITY_PENALTY["CRITICAL"]
        + counts["HIGH"] * SEVERITY_PENALTY["HIGH"]
        + counts["MEDIUM"] * SEVERITY_PENALTY["MEDIUM"]
    )
    score = max(0, 100 - penalty)

    if counts["CRITICAL"] > 0 or score < 60:
        verdict = "BLOCK_DEPLOY"
    elif counts["HIGH"] > 0 or score < 85:
        verdict = "WARN_FIX_BEFORE_PROD"
    else:
        verdict = "PASS_READY_TO_SHIP"

    return {
        "target": str(root),
        "files_scanned": files_scanned,
        "ship_readiness_score": score,
        "verdict": verdict,
        "summary": counts,
        "total_findings": len(findings),
        "findings": findings[:50],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="ShipSafe — Local-First Code Security & Pre-Deploy Secret Scanner"
    )
    parser.add_argument("--path", default=".", help="Directory or file path to scan (default: current directory)")
    parser.add_argument(
        "--fail-on",
        default="none",
        choices=["none", "critical", "high", "medium"],
        help="Return non-zero exit code if findings at or above this severity exist",
    )
    args = parser.parse_args()

    try:
        report = scan_repository(args.path)
    except FileNotFoundError as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2

    print(json.dumps(report, indent=2))

    fail_on = args.fail_on
    c = report["summary"]
    if fail_on == "critical" and c["CRITICAL"] > 0:
        return 1
    if fail_on == "high" and (c["CRITICAL"] > 0 or c["HIGH"] > 0):
        return 1
    if fail_on == "medium" and report["total_findings"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
