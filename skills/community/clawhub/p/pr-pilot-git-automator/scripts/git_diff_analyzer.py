#!/usr/bin/env python3
"""
PR-Pilot — Local-First Git Diff, PR Risk & Conventional Commit Analyzer (Zero Dependencies)

Inspects local staged/working/range git diffs to compute a deterministic 0-100 PR Risk Score,
suggest a Conventional Commit message, flag sensitive paths (auth, billing, DB migrations),
and detect missing test updates before opening a Pull Request.

Usage:
  python scripts/git_diff_analyzer.py --path . --mode staged
  python scripts/git_diff_analyzer.py --path . --mode working
  python scripts/git_diff_analyzer.py --path . --mode range --base HEAD~1
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

SENSITIVE_KEYWORDS = (
    "auth",
    "login",
    "oauth",
    "jwt",
    "token",
    "payment",
    "billing",
    "stripe",
    "checkout",
    "migration",
    "schema",
    "database",
    "security",
    "permission",
    "dockerfile",
    "deploy",
)

TEST_KEYWORDS = ("test", "spec", "__tests__", "pytest", "vitest", "jest")


def _run_git(repo_path: Path, args: List[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo_path), *args],
        capture_output=True,
        text=True,
        timeout=20,
    )


def _infer_commit_type(files: List[str], diff_text: str) -> str:
    low_files = [f.lower() for f in files]
    if all(f.endswith((".md", ".txt", ".rst")) for f in low_files):
        return "docs"
    if all(any(t in f for t in TEST_KEYWORDS) for f in low_files):
        return "test"
    if any(k in diff_text.lower() for k in ("fix", "bug", "error", "crash", "null", "exception")):
        return "fix"
    if any(k in " ".join(low_files) for k in ("package.json", "requirements.txt", "dockerfile", ".github")):
        return "chore"
    return "feat"


def _infer_scope(files: List[str]) -> str:
    if not files:
        return "repo"
    first_parts = [Path(f).parts[0] for f in files if len(Path(f).parts) > 1]
    if first_parts:
        top = max(set(first_parts), key=first_parts.count)
        return re.sub(r"[^a-zA-Z0-9_-]", "", top.lower())[:20] or "core"
    return "core"


def analyze_git_diff(repo_path_str: str, mode: str = "staged", base: str = "HEAD~1") -> Dict[str, Any]:
    repo_path = Path(repo_path_str).resolve()
    if not repo_path.exists():
        raise FileNotFoundError(f"Repository path not found: {repo_path}")

    check = _run_git(repo_path, ["rev-parse", "--is-inside-work-tree"])
    if check.returncode != 0:
        raise RuntimeError(f"Not a valid Git repository: {repo_path}")

    if mode == "staged":
        numstat_args = ["diff", "--cached", "--numstat"]
        diff_args = ["diff", "--cached", "--unified=1"]
    elif mode == "working":
        numstat_args = ["diff", "--numstat"]
        diff_args = ["diff", "--unified=1"]
    else:
        numstat_args = ["diff", f"{base}..HEAD", "--numstat"]
        diff_args = ["diff", f"{base}..HEAD", "--unified=1"]

    numstat_res = _run_git(repo_path, numstat_args)
    diff_res = _run_git(repo_path, diff_args)

    changed_files: List[Dict[str, Any]] = []
    total_added = 0
    total_deleted = 0

    for line in numstat_res.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        add_s, del_s, fname = parts[0], parts[1], parts[2]
        added = int(add_s) if add_s.isdigit() else 0
        deleted = int(del_s) if del_s.isdigit() else 0
        total_added += added
        total_deleted += deleted
        changed_files.append({"file": fname, "added": added, "deleted": deleted})

    file_names = [f["file"] for f in changed_files]
    if not file_names:
        return {
            "repo": str(repo_path),
            "mode": mode,
            "files_changed": 0,
            "lines_added": 0,
            "lines_deleted": 0,
            "pr_risk_score": 0,
            "risk_level": "NO_CHANGES",
            "message": f"No changes found in mode='{mode}'. Stage files with 'git add' or try --mode working.",
        }

    diff_text = diff_res.stdout[:12000]
    risk_score = 10
    risk_reasons: List[str] = []
    review_checklist: List[str] = [
        "Verify no debug logs or temporary files are included in the diff.",
        "Confirm unit/integration tests pass locally before merging.",
    ]

    # 1. Sensitive path detection
    sensitive_hits = [
        f for f in file_names if any(k in f.lower() for k in SENSITIVE_KEYWORDS)
    ]
    if sensitive_hits:
        risk_score += min(45, 20 + len(sensitive_hits) * 10)
        risk_reasons.append(
            f"Touches high-sensitivity files: {', '.join(sensitive_hits[:5])}"
        )
        review_checklist.append(
            "Security review required: validate auth, billing, or schema rollback safety."
        )

    # 2. Large diff detection
    total_churn = total_added + total_deleted
    if total_churn > 400:
        risk_score += 25
        risk_reasons.append(f"Large PR churn ({total_churn} lines changed across {len(file_names)} files).")
        review_checklist.append("Consider splitting large PR into smaller, reviewable commits.")
    elif total_churn > 150:
        risk_score += 12
        risk_reasons.append(f"Moderate PR size ({total_churn} lines changed).")

    # 3. Source code modified without test updates
    has_code = any(
        f.lower().endswith((".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java"))
        and not any(t in f.lower() for t in TEST_KEYWORDS)
        for f in file_names
    )
    has_tests = any(any(t in f.lower() for t in TEST_KEYWORDS) for f in file_names)
    if has_code and not has_tests:
        risk_score += 20
        risk_reasons.append("Production source code changed with 0 accompanying test file updates.")
        review_checklist.append("Add or update unit tests covering the modified logic.")

    # 4. Breaking change signal
    breaking = any(
        tok in diff_text.lower()
        for tok in ("drop table", "drop column", "breaking change", "deprecated")
    )
    if breaking:
        risk_score += 20
        risk_reasons.append("Potential breaking schema or API change detected in diff.")

    risk_score = min(100, risk_score)
    if risk_score >= 65:
        risk_level = "HIGH_RISK"
    elif risk_score >= 35:
        risk_level = "MEDIUM_RISK"
    else:
        risk_level = "LOW_RISK"

    ctype = _infer_commit_type(file_names, diff_text)
    scope = _infer_scope(file_names)
    bang = "!" if breaking else ""
    summary_target = Path(file_names[0]).name if len(file_names) == 1 else f"{len(file_names)} files"
    suggested_commit = f"{ctype}({scope}){bang}: update {summary_target}"

    return {
        "repo": str(repo_path),
        "mode": mode,
        "files_changed": len(file_names),
        "lines_added": total_added,
        "lines_deleted": total_deleted,
        "pr_risk_score": risk_score,
        "risk_level": risk_level,
        "breaking_change": breaking,
        "suggested_commit_title": suggested_commit,
        "commit_type": ctype,
        "scope": scope,
        "risk_reasons": risk_reasons or ["Small, isolated change with low blast radius."],
        "review_checklist": review_checklist,
        "changed_files": changed_files[:40],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="PR-Pilot — Local Git Diff, PR Risk & Conventional Commit Analyzer"
    )
    parser.add_argument("--path", default=".", help="Path to local git repository")
    parser.add_argument(
        "--mode",
        default="staged",
        choices=["staged", "working", "range"],
        help="Inspect staged changes, working tree, or commit range",
    )
    parser.add_argument("--base", default="HEAD~1", help="Base ref for --mode range (default: HEAD~1)")
    args = parser.parse_args()

    try:
        report = analyze_git_diff(args.path, mode=args.mode, base=args.base)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
