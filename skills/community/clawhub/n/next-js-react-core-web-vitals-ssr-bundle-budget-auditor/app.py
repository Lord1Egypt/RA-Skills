#!/usr/bin/env python3
"""
Next.js & React Core Web Vitals, SSR & Bundle Budget Auditor
Zero-dependency, 100% offline frontend performance & Core Web Vitals static scanner.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


PENALTIES = {
    "CRITICAL": 28,
    "HIGH": 16,
    "MEDIUM": 10,
}

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", "__pycache__", ".venv"}
FORBIDDEN_SUFFIXES = (".pem", ".key", ".p12", ".pfx")
FORBIDDEN_NAMES = {"id_rsa", "id_ed25519", "credentials"}

RAW_IMG_RE = re.compile(r"<img\b([^>]*)>", re.IGNORECASE)
BLOCKING_SCRIPT_RE = re.compile(r"<script\b[^>]*\bsrc\s*=", re.IGNORECASE)
HEAVY_BARREL_RE = re.compile(
    r"""import\s+(?:\*\s+as\s+\w+|_\s+|moment\s+)\s*from\s*['"](?:lodash|moment|lucide-react|@mui/icons-material|date-fns)['"]"""
)
CLIENT_HOOKS_OR_EVENTS_RE = re.compile(
    r"\b(?:useState|useEffect|useRef|useCallback|useMemo|useReducer|useContext|useRouter|usePathname|onClick|onChange|onSubmit|onKeyDown|window\.|document\.)"
)
WATERFALL_FETCH_RE = re.compile(
    r"await\s+fetch\s*\([^\n;]+\)\s*;?\s*\n\s*(?:const|let|var)\s+\w+\s*=\s*await\s+fetch\s*\(",
    re.MULTILINE,
)


@dataclass
class WebFinding:
    rule_id: str
    severity: str
    file: str
    title: str
    evidence: str
    remediation: str


def _is_forbidden(path: pathlib.Path) -> bool:
    name = path.name.lower()
    if name.startswith(".env") or name in FORBIDDEN_NAMES:
        return True
    return any(name.endswith(s) for s in FORBIDDEN_SUFFIXES)


def _is_within_base(base: pathlib.Path, target: pathlib.Path) -> bool:
    try:
        target.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def _collect_frontend_files(base_dir: pathlib.Path) -> List[pathlib.Path]:
    found: List[pathlib.Path] = []
    base_res = base_dir.resolve()
    for root, dirs, files in os.walk(base_res, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (pathlib.Path(root) / d).is_symlink()]
        for fname in files:
            fpath = pathlib.Path(root) / fname
            if fpath.is_symlink() or _is_forbidden(fpath):
                continue
            if not _is_within_base(base_res, fpath):
                continue
            if fpath.suffix.lower() in {".tsx", ".jsx", ".ts", ".js"}:
                found.append(fpath)
    return sorted(found)


def audit_frontend_repo(target_dir: pathlib.Path) -> Dict[str, Any]:
    base_dir = target_dir.resolve()
    if not base_dir.is_dir():
        raise FileNotFoundError(f"Directory not found: {base_dir}")

    files = _collect_frontend_files(base_dir)
    findings: List[WebFinding] = []

    for fpath in files:
        if fpath.stat().st_size > 1_048_576:
            continue
        rel = fpath.relative_to(base_dir).as_posix()
        text = fpath.read_text(encoding="utf-8", errors="replace")

        # WEB-001 & WEB-006: Raw <img> tags missing dimensions or alt
        for m_img in RAW_IMG_RE.finditer(text):
            attrs = m_img.group(1)
            lower_a = attrs.lower()
            if "width" not in lower_a or "height" not in lower_a:
                findings.append(
                    WebFinding(
                        rule_id="WEB-001",
                        severity="HIGH",
                        file=rel,
                        title="Raw <img> tag missing width/height dimensions (CLS & LCP risk)",
                        evidence=m_img.group(0)[:80],
                        remediation="Use `next/image` or provide explicit width, height, and loading attributes.",
                    )
                )
            if "alt=" not in lower_a:
                findings.append(
                    WebFinding(
                        rule_id="WEB-006",
                        severity="MEDIUM",
                        file=rel,
                        title="Image element missing accessible `alt` attribute",
                        evidence=m_img.group(0)[:80],
                        remediation="Add a descriptive `alt` attribute (or `alt=\"\"` for decorative images).",
                    )
                )

        # WEB-002: Heavy barrel imports bloating client bundle
        m_bar = HEAVY_BARREL_RE.search(text)
        if m_bar:
            findings.append(
                WebFinding(
                    rule_id="WEB-002",
                    severity="HIGH",
                    file=rel,
                    title="Heavy wildcard/barrel import inflates client JS bundle",
                    evidence=m_bar.group(0)[:80],
                    remediation="Use direct subpath imports (e.g., `lodash/debounce`) or tree-shakeable named imports.",
                )
            )

        # WEB-003: Synchronous render-blocking <script src=...>
        for m_scr in BLOCKING_SCRIPT_RE.finditer(text):
            tag_end = text.find(">", m_scr.start())
            tag_str = text[m_scr.start():tag_end + 1] if tag_end != -1 else m_scr.group(0)
            if "async" not in tag_str.lower() and "defer" not in tag_str.lower():
                findings.append(
                    WebFinding(
                        rule_id="WEB-003",
                        severity="CRITICAL",
                        file=rel,
                        title="Render-blocking synchronous <script src=...> detected",
                        evidence=tag_str[:80],
                        remediation="Use `next/script` with `strategy=\"afterInteractive\"` or add `defer`/`async`.",
                    )
                )

        # WEB-004: Unnecessary 'use client' boundary on static component
        stripped = text.lstrip()
        if stripped.startswith("'use client'") or stripped.startswith('"use client"'):
            if not CLIENT_HOOKS_OR_EVENTS_RE.search(text):
                findings.append(
                    WebFinding(
                        rule_id="WEB-004",
                        severity="MEDIUM",
                        file=rel,
                        title="Unnecessary `'use client'` directive on static component (no hooks/events)",
                        evidence="'use client' with 0 hooks or event handlers",
                        remediation="Remove `'use client'` so this component renders as a zero-JS React Server Component.",
                    )
                )

        # WEB-005: Sequential await fetch waterfalls
        if WATERFALL_FETCH_RE.search(text):
            findings.append(
                WebFinding(
                    rule_id="WEB-005",
                    severity="HIGH",
                    file=rel,
                    title="Sequential `await fetch()` waterfall slows TTFB/LCP",
                    evidence="Consecutive await fetch() calls detected",
                    remediation="Parallelize independent requests with `await Promise.all([fetch(a), fetch(b)])`.",
                )
            )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 10)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "VITALS_OPTIMIZED"
    elif score >= 60 and crit_count == 0:
        verdict = "PERF_WARNINGS"
    else:
        verdict = "CWV_REGRESSION_RISK"

    return {
        "scanned_path": str(base_dir),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "files_scanned": len(files),
            "vitals_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "# Next.js & React Core Web Vitals & Bundle Audit",
        "",
        f"- **Core Web Vitals Score:** **{s['vitals_score']} / 100** (`{s['verdict']}`)",
        f"- **Files Scanned:** {s['files_scanned']} | **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Findings",
        "",
        "| Rule | Severity | File | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | Clean RSC, bundle & Core Web Vitals posture | 0 regressions | Ready for high Lighthouse performance scores. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | `{f['file']}` | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def run_self_test() -> int:
    print("[-] Running Next.js & React Core Web Vitals Auditor Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Clean RSC Component -> VITALS_OPTIMIZED (100/100)
        clean_dir = tmp_dir / "clean_app"
        clean_dir.mkdir()
        (clean_dir / "page.tsx").write_text(
            'import Image from "next/image";\nexport default async function Page() {\n  const [a, b] = await Promise.all([fetch("/a"), fetch("/b")]);\n  return <main><Image src="/hero.webp" width={800} height={400} alt="Hero" /></main>;\n}\n',
            encoding="utf-8",
        )
        ok_rep = audit_frontend_repo(clean_dir)
        assert ok_rep["summary"]["verdict"] == "VITALS_OPTIMIZED" and ok_rep["summary"]["vitals_score"] == 100
        print("  [1] Clean Next.js RSC Page      : PASS (Score: 100, Verdict: VITALS_OPTIMIZED)")

        # Test 2: Regressed Frontend Page -> CWV_REGRESSION_RISK triggering WEB-001..WEB-006
        bad_dir = tmp_dir / "bad_app"
        bad_dir.mkdir()
        (bad_dir / "SlowPage.tsx").write_text(
            "'use client';\n"
            "import * as Icons from 'lucide-react';\n"
            "export async function load() {\n"
            "  const a = await fetch('/api/a');\n"
            "  const b = await fetch('/api/b');\n"
            "  return <div><script src=\"https://cdn.example/heavy.js\"></script><img src=\"/pic.png\" /></div>;\n"
            "}\n",
            encoding="utf-8",
        )
        bad_rep = audit_frontend_repo(bad_dir)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "CWV_REGRESSION_RISK"
        assert {"WEB-001", "WEB-002", "WEB-003", "WEB-004", "WEB-005", "WEB-006"}.issubset(rules)
        print(f"  [2] CWV & Bundle Bloat Gate     : PASS (Score: {bad_rep['summary']['vitals_score']}, Rules: {sorted(rules)})")

        # Test 3: Secret & node_modules Exclusion
        (bad_dir / ".env.local").write_text("NEXT_PUBLIC_KEY=secret", encoding="utf-8")
        (bad_dir / "node_modules").mkdir()
        (bad_dir / "node_modules" / "lib.js").write_text("<img src='x'/>", encoding="utf-8")
        seen = [p.name for p in _collect_frontend_files(bad_dir)]
        assert ".env.local" not in seen and "lib.js" not in seen
        print("  [3] Secret & node_modules Guard : PASS (Skipped .env.local and node_modules)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "WEB-003" in md and "CWV_REGRESSION_RISK" in md
        print(f"  [4] Markdown Vitals Report      : PASS ({len(md.splitlines())} lines)")

        # Test 5: Isolated Temp-Dir Cleanliness
        assert ok_rep["summary"]["files_scanned"] == 1
        print("  [5] Isolated TempDir Cleanliness: PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="nextjs-cwv-auditor",
        description="Zero-dependency offline Next.js & React Core Web Vitals, SSR & Bundle Budget Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_aud = sub.add_parser("audit", help="Audit a Next.js/React source directory for Core Web Vitals & bundle regressions")
    p_aud.add_argument("--path", required=True, help="Frontend source directory path")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "audit":
        rep = audit_frontend_repo(pathlib.Path(args.path))
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "CWV_REGRESSION_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
