#!/usr/bin/env python3
"""
Env-Doctor — Local-First Pre-Deploy & Environment Auditor (Zero Dependencies)

Audits Next.js, React, Node.js, FastAPI, Python, Vercel, Render, and Docker repositories
before deployment to catch missing env vars, client-side secret leaks, missing Postgres
drivers, trailing-slash CORS bugs, and hardcoded localhost URLs.

Usage:
  python scripts/env_doctor.py --path .
  python scripts/env_doctor.py --path . --fail-on high
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Set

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
}

CODE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
MAX_FILE_BYTES = 512 * 1024

PY_ENV_RE = re.compile(
    r"""(?:os\.getenv|os\.environ\.get)\(\s*['"]([A-Z][A-Z0-9_]{2,})['"]|os\.environ\[\s*['"]([A-Z][A-Z0-9_]{2,})['"]\s*\]"""
)
JS_ENV_RE = re.compile(
    r"""(?:process\.env|import\.meta\.env)\.([A-Z][A-Z0-9_]{2,})\b"""
)
CLIENT_SECRET_RE = re.compile(
    r"""^(?:NEXT_PUBLIC_|VITE_|REACT_APP_).*(?:SECRET|PRIVATE|PASSWORD|TOKEN|API_KEY|SERVICE_ROLE|DB_URL|DATABASE_URL)""",
    re.IGNORECASE,
)
LOCALHOST_RE = re.compile(r"""['"`]https?://(?:localhost|127\.0\.0\.1)(?::\d+)?[^'"`]*['"`]""")
ENV_LINE_RE = re.compile(r"""^\s*([A-Z][A-Z0-9_]{1,})\s*=\s*(.*)$""")

IGNORED_SYSTEM_ENVS = {
    "NODE_ENV",
    "PATH",
    "HOME",
    "PORT",
    "PWD",
    "CI",
    "VERCEL",
    "VERCEL_ENV",
    "VERCEL_URL",
    "RENDER",
    "PYTHONUNBUFFERED",
}

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 12, "MEDIUM": 5}
SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}


def _parse_env_keys(env_path: Path) -> Dict[str, str]:
    keys: Dict[str, str] = {}
    if not env_path.exists():
        return keys
    for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        m = ENV_LINE_RE.match(s)
        if m:
            keys[m.group(1)] = m.group(2).strip()
    return keys


def audit_environment(target_path: str) -> Dict[str, Any]:
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Target path does not exist: {root}")

    findings: List[Dict[str, Any]] = []
    referenced_vars: Dict[str, List[str]] = {}
    env_example_keys: Set[str] = set()
    env_local_keys: Set[str] = set()
    files_scanned = 0

    # 1. Collect .env and .env.example files across repo (including backend/ & frontend/)
    env_files: List[Path] = []
    example_files: List[Path] = []
    req_files: List[Path] = []
    pkg_files: List[Path] = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            fp = Path(dirpath) / fname
            low = fname.lower()
            if low in {".env", ".env.local"}:
                env_files.append(fp)
            elif low in {".env.example", ".env.sample", ".env.template"}:
                example_files.append(fp)
            elif low == "requirements.txt":
                req_files.append(fp)
            elif low == "package.json":
                pkg_files.append(fp)
            elif fp.suffix.lower() in CODE_EXTS and fp.name != "env_doctor.py":
                try:
                    if fp.stat().st_size > MAX_FILE_BYTES:
                        continue
                    text = fp.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue

                files_scanned += 1
                rel = fp.relative_to(root).as_posix()
                is_frontend = fp.suffix.lower() in {".js", ".jsx", ".ts", ".tsx"}

                for lineno, line in enumerate(text.splitlines(), start=1):
                    stripped = line.strip()
                    if not stripped or stripped.startswith("#") or stripped.startswith("//"):
                        continue

                    found_in_line: List[str] = []
                    if fp.suffix.lower() == ".py":
                        for m in PY_ENV_RE.finditer(line):
                            var = m.group(1) or m.group(2)
                            if var:
                                found_in_line.append(var)
                    else:
                        for m in JS_ENV_RE.finditer(line):
                            found_in_line.append(m.group(1))

                    for var in found_in_line:
                        if var in IGNORED_SYSTEM_ENVS:
                            continue
                        referenced_vars.setdefault(var, [])
                        loc = f"{rel}:{lineno}"
                        if loc not in referenced_vars[var]:
                            referenced_vars[var].append(loc)

                        if CLIENT_SECRET_RE.match(var):
                            findings.append(
                                {
                                    "rule_id": "ENV-001",
                                    "severity": "CRITICAL",
                                    "title": f"Server secret exposed via public client prefix ({var})",
                                    "file": rel,
                                    "line": lineno,
                                    "fix": f"Rename {var} without NEXT_PUBLIC_/VITE_ and access it only in server-side API routes.",
                                }
                            )

                    # Hardcoded localhost URL without env fallback
                    if is_frontend and LOCALHOST_RE.search(line) and "process.env" not in line and "import.meta.env" not in line:
                        findings.append(
                            {
                                "rule_id": "DEPLOY-001",
                                "severity": "MEDIUM",
                                "title": "Hardcoded localhost URL without environment variable fallback",
                                "file": rel,
                                "line": lineno,
                                "fix": "Use `process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'` so production builds point to the live API.",
                            }
                        )

    # Parse env & example files + check CORS trailing slashes
    for ef in env_files:
        kv = _parse_env_keys(ef)
        env_local_keys.update(kv.keys())
        rel = ef.relative_to(root).as_posix()
        cors_val = kv.get("CORS_ORIGINS", "")
        if any(part.strip().endswith("/") for part in cors_val.split(",") if part.strip()):
            findings.append(
                {
                    "rule_id": "CORS-001",
                    "severity": "HIGH",
                    "title": "CORS_ORIGINS contains a trailing slash (breaks browser preflight)",
                    "file": rel,
                    "line": 1,
                    "fix": "Remove trailing '/' from every URL in CORS_ORIGINS (e.g. https://your-app.vercel.app).",
                }
            )

    for xf in example_files:
        kv = _parse_env_keys(xf)
        env_example_keys.update(kv.keys())
        rel = xf.relative_to(root).as_posix()
        cors_val = kv.get("CORS_ORIGINS", "")
        if any(part.strip().endswith("/") for part in cors_val.split(",") if part.strip()):
            findings.append(
                {
                    "rule_id": "CORS-001",
                    "severity": "HIGH",
                    "title": "CORS_ORIGINS in example file contains a trailing slash",
                    "file": rel,
                    "line": 1,
                    "fix": "Remove trailing '/' from CORS_ORIGINS URLs.",
                }
            )

    # 2. Check missing undocumented env vars
    missing_from_example = sorted(v for v in referenced_vars if v not in env_example_keys and v not in env_local_keys)
    if missing_from_example:
        findings.append(
            {
                "rule_id": "ENV-002",
                "severity": "HIGH",
                "title": f"{len(missing_from_example)} referenced env var(s) missing from .env.example / .env",
                "file": ".env.example",
                "line": 1,
                "fix": f"Document and configure these variables before deploying: {', '.join(missing_from_example[:10])}",
            }
        )

    # 3. Check Python requirements.txt for SQLAlchemy + Postgres driver trap
    for rf in req_files:
        txt = rf.read_text(encoding="utf-8", errors="ignore").lower()
        rel = rf.relative_to(root).as_posix()
        if "sqlalchemy" in txt and "psycopg" not in txt and "asyncpg" not in txt and "pymysql" not in txt:
            findings.append(
                {
                    "rule_id": "PY-001",
                    "severity": "HIGH",
                    "title": "SQLAlchemy installed without a PostgreSQL driver (Render/Neon deploy will crash)",
                    "file": rel,
                    "line": 1,
                    "fix": "Add `psycopg[binary]` to requirements.txt for SQLAlchemy 2.x PostgreSQL compatibility.",
                }
            )

    # 4. Check package.json for missing build script
    for pf in pkg_files:
        rel = pf.relative_to(root).as_posix()
        try:
            pdata = json.loads(pf.read_text(encoding="utf-8"))
            scripts = pdata.get("scripts") or {}
            if "build" not in scripts:
                findings.append(
                    {
                        "rule_id": "NODE-001",
                        "severity": "MEDIUM",
                        "title": "package.json is missing a 'build' script",
                        "file": rel,
                        "line": 1,
                        "fix": "Add a valid `build` script in package.json so Vercel/Netlify CI builds cleanly.",
                    }
                )
        except json.JSONDecodeError:
            findings.append(
                {
                    "rule_id": "NODE-002",
                    "severity": "CRITICAL",
                    "title": "package.json contains invalid JSON syntax",
                    "file": rel,
                    "line": 1,
                    "fix": "Fix JSON syntax errors in package.json before running npm install or build.",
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
        verdict = "FIX_WARNINGS"
    else:
        verdict = "READY_TO_DEPLOY"

    return {
        "target": str(root),
        "files_scanned": files_scanned,
        "deploy_readiness_score": score,
        "verdict": verdict,
        "summary": counts,
        "referenced_env_vars": sorted(referenced_vars.keys()),
        "missing_env_vars": missing_from_example,
        "findings": findings[:50],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Env-Doctor — Local-First Pre-Deploy & Environment Auditor"
    )
    parser.add_argument("--path", default=".", help="Repository path to audit (default: current directory)")
    parser.add_argument(
        "--fail-on",
        default="none",
        choices=["none", "critical", "high", "medium"],
        help="Return exit code 1 if findings at or above this severity exist",
    )
    args = parser.parse_args()

    try:
        report = audit_environment(args.path)
    except FileNotFoundError as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2

    print(json.dumps(report, indent=2))
    c = report["summary"]
    if args.fail_on == "critical" and c["CRITICAL"] > 0:
        return 1
    if args.fail_on == "high" and (c["CRITICAL"] > 0 or c["HIGH"] > 0):
        return 1
    if args.fail_on == "medium" and len(report["findings"]) > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
