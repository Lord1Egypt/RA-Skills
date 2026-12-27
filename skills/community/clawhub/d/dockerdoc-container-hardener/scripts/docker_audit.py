#!/usr/bin/env python3
"""
DockerDoc — Local-First Dockerfile & Compose Production Hardener (Zero Dependencies)

Audits Dockerfile, docker-compose.yml, and .dockerignore files offline for:
  - DOC-001 (CRITICAL): Hardcoded secret/password inside ENV or ARG instruction
  - DOC-002 (HIGH): Container runs as root (missing non-root USER instruction)
  - DOC-003 (HIGH): Mutable `:latest` base image tag (non-reproducible builds)
  - DOC-004 (HIGH): Missing `.dockerignore` (copies node_modules/.env/.git into image)
  - DOC-005 (MEDIUM): `pip install` missing `--no-cache-dir` or missing `HEALTHCHECK`
  - DOC-006 (HIGH): docker-compose exposes database port (5432/3306/6379/27017) publicly on 0.0.0.0

Usage:
  python scripts/docker_audit.py --path .
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

SKIP_DIRS = {".git", "node_modules", ".next", ".venv", "venv", "__pycache__", "dist", "build"}
SECRET_ENV_RE = re.compile(r"^\s*(?:ENV|ARG)\s+[A-Z0-9_]*(?:SECRET|PASSWORD|TOKEN|API_KEY)[A-Z0-9_]*\s*[=\s]\s*\S+", re.IGNORECASE)
LATEST_FROM_RE = re.compile(r"^\s*FROM\s+[^\s:@]+(?::latest)?(?:\s+AS\s+\S+)?\s*$", re.IGNORECASE)
PUBLIC_DB_PORT_RE = re.compile(r"""['"]?(?:0\.0\.0\.0:)?(?:5432|3306|6379|27017):(?:5432|3306|6379|27017)['"]?""")

PENALTIES = {"CRITICAL": 25, "HIGH": 12, "MEDIUM": 6}
ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}


def audit_docker(target_path: str) -> Dict[str, Any]:
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Path not found: {root}")

    findings: List[Dict[str, Any]] = []
    dockerfiles: List[Path] = []
    compose_files: List[Path] = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            low = fname.lower()
            fp = Path(dirpath) / fname
            if low == "dockerfile" or low.startswith("dockerfile."):
                dockerfiles.append(fp)
            elif low in {"docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"}:
                compose_files.append(fp)

    for df in dockerfiles:
        rel = df.relative_to(root).as_posix()
        text = df.read_text(encoding="utf-8", errors="ignore")
        lines = text.splitlines()
        has_user = False
        has_healthcheck = False

        # Check sibling .dockerignore
        if not (df.parent / ".dockerignore").exists() and not (root / ".dockerignore").exists():
            findings.append({
                "rule_id": "DOC-004",
                "severity": "HIGH",
                "file": rel,
                "line": 1,
                "issue": "Missing .dockerignore next to Dockerfile (risks copying .env, .git, and node_modules into image).",
                "fix": "Create a .dockerignore excluding .env, .git, node_modules, .venv, and __pycache__.",
            })

        for lineno, line in enumerate(lines, start=1):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            up = s.upper()
            if up.startswith("USER ") and "ROOT" not in up:
                has_user = True
            if up.startswith("HEALTHCHECK "):
                has_healthcheck = True
            if SECRET_ENV_RE.match(s):
                findings.append({
                    "rule_id": "DOC-001",
                    "severity": "CRITICAL",
                    "file": rel,
                    "line": lineno,
                    "issue": "Hardcoded secret or password baked into Dockerfile ENV/ARG layer.",
                    "fix": "Pass secrets at runtime via platform env vars or Docker secrets, never bake into image layers.",
                })
            if up.startswith("FROM ") and LATEST_FROM_RE.match(s) and "SCRATCH" not in up:
                findings.append({
                    "rule_id": "DOC-003",
                    "severity": "HIGH",
                    "file": rel,
                    "line": lineno,
                    "issue": f"Unpinned or :latest base image tag ({s[:60]}).",
                    "fix": "Pin an explicit version tag (e.g. python:3.12-slim or node:20-alpine).",
                })
            if "pip install" in s.lower() and "--no-cache-dir" not in s.lower():
                findings.append({
                    "rule_id": "DOC-005",
                    "severity": "MEDIUM",
                    "file": rel,
                    "line": lineno,
                    "issue": "pip install without --no-cache-dir bloats final container image size.",
                    "fix": "Add `--no-cache-dir` to pip install commands.",
                })

        if not has_user:
            findings.append({
                "rule_id": "DOC-002",
                "severity": "HIGH",
                "file": rel,
                "line": len(lines),
                "issue": "Container runs as root user (missing non-root USER instruction).",
                "fix": "Create a non-root user (e.g. `RUN adduser --disabled-password appuser` + `USER appuser`).",
            })
        if not has_healthcheck:
            findings.append({
                "rule_id": "DOC-005",
                "severity": "MEDIUM",
                "file": rel,
                "line": len(lines),
                "issue": "Dockerfile has no HEALTHCHECK instruction.",
                "fix": "Add a lightweight HEALTHCHECK probing your /health endpoint.",
            })

    for cf in compose_files:
        rel = cf.relative_to(root).as_posix()
        for lineno, line in enumerate(cf.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
            if PUBLIC_DB_PORT_RE.search(line) and "127.0.0.1:" not in line:
                findings.append({
                    "rule_id": "DOC-006",
                    "severity": "HIGH",
                    "file": rel,
                    "line": lineno,
                    "issue": "Database port exposed publicly instead of bound to 127.0.0.1.",
                    "fix": "Bind local database ports to `127.0.0.1:5432:5432` or keep them internal to the Docker network.",
                })

    findings.sort(key=lambda x: (ORDER.get(x["severity"], 9), x["file"], x["line"]))
    counts = {k: sum(1 for f in findings if f["severity"] == k) for k in ("CRITICAL", "HIGH", "MEDIUM")}
    score = max(0, 100 - sum(counts[k] * PENALTIES[k] for k in counts))
    verdict = "BLOCK_BUILD" if (counts["CRITICAL"] > 0 or score < 60) else ("HARDEN_BEFORE_PROD" if (counts["HIGH"] > 0 or score < 85) else "PRODUCTION_READY")

    return {
        "target": str(root),
        "dockerfiles_found": len(dockerfiles),
        "compose_files_found": len(compose_files),
        "container_readiness_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings[:50],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="DockerDoc — Dockerfile & Compose Production Hardener")
    parser.add_argument("--path", default=".", help="Repository path to audit")
    args = parser.parse_args()
    try:
        report = audit_docker(args.path)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
