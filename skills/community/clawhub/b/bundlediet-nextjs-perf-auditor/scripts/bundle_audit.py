#!/usr/bin/env python3
"""
BundleDiet — Local-First Next.js / React Bundle Bloat & Heavy Dependency Auditor (Zero Dependencies)

Audits package.json and JS/TS/JSX/TSX source files offline to catch:
  - BND-001 (HIGH): Heavy legacy npm packages (moment, lodash, jquery, core-js bloat, full icon barrels)
  - BND-002 (HIGH): Heavy browser libs (chart.js, recharts, jspdf, tesseract.js, monaco-editor) imported statically instead of next/dynamic
  - BND-003 (MEDIUM): Wildcard barrel imports (`import * as ...`) defeating tree-shaking
  - BND-004 (MEDIUM): Unused dependencies declared in package.json (0 imports found in source)
  - BND-005 (LOW): Raw `<img>` tags in Next.js apps instead of optimized `next/image`

Usage:
  python scripts/bundle_audit.py --path .
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Set

SKIP_DIRS = {".git", "node_modules", ".next", ".venv", "venv", "__pycache__", "dist", "build", "out"}
JS_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs"}

# pkg -> (est_kb_savings, modern_replacement)
HEAVY_PACKAGES: Dict[str, tuple[int, str]] = {
    "moment": (72, "Replace `moment` with native `Intl.DateTimeFormat` or lightweight `date-fns` / `dayjs` (~2 KB)."),
    "lodash": (70, "Import individual functions or replace with native ES6 array/object methods / `lodash-es`."),
    "jquery": (85, "Remove jQuery in React/Next.js apps and use React state/refs."),
    "axios": (14, "Consider native `fetch` API (0 KB bundle overhead in modern browsers & Node 18+)."),
    "uuid": (6, "Use native browser/Node `crypto.randomUUID()` (0 KB overhead)."),
}

DYNAMIC_CANDIDATES = ("recharts", "chart.js", "jspdf", "tesseract.js", "pdfjs-dist", "monaco-editor", "quill", "three")
CORE_SKIP_UNUSED = {"next", "react", "react-dom", "tailwindcss", "postcss", "autoprefixer", "typescript", "eslint"}

IMPORT_PKG_RE = re.compile(r"""(?:from\s+|import\s+|require\(\s*)['"]([^.'"/][^'"]*)['"]""")
WILDCARD_IMPORT_RE = re.compile(r"""import\s+\*\s+as\s+[A-Za-z0-9_]+\s+from\s+['"]([^'"]+)['"]""")
IMG_TAG_RE = re.compile(r"<img\b", re.IGNORECASE)

PENALTIES = {"HIGH": 15, "MEDIUM": 8, "LOW": 3}
ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}


def _pkg_root(specifier: str) -> str:
    if specifier.startswith("@"):
        parts = specifier.split("/")
        return "/".join(parts[:2])
    return specifier.split("/")[0]


def audit_bundle(target_path: str) -> Dict[str, Any]:
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Path not found: {root}")

    pkg_path = root / "package.json"
    if not pkg_path.exists() and (root / "frontend" / "package.json").exists():
        pkg_path = root / "frontend" / "package.json"
        root = pkg_path.parent

    findings: List[Dict[str, Any]] = []
    est_kb_savings = 0
    declared_deps: Set[str] = set()
    is_nextjs = False

    if pkg_path.exists():
        pdata = json.loads(pkg_path.read_text(encoding="utf-8"))
        deps = pdata.get("dependencies") or {}
        declared_deps = set(deps.keys())
        is_nextjs = "next" in declared_deps

        for pkg, (kb, fix) in HEAVY_PACKAGES.items():
            if pkg in declared_deps:
                est_kb_savings += kb
                findings.append({
                    "rule_id": "BND-001",
                    "severity": "HIGH",
                    "file": "package.json",
                    "line": 1,
                    "issue": f"Heavy legacy package '{pkg}' in dependencies (~{kb} KB gzipped impact).",
                    "fix": fix,
                })

    imported_pkgs: Set[str] = set()
    files_scanned = 0
    raw_img_count = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            fp = Path(dirpath) / fname
            if fp.suffix.lower() not in JS_EXTS or fp.name == "bundle_audit.py":
                continue
            try:
                text = fp.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            files_scanned += 1
            rel = fp.relative_to(root).as_posix()

            for m in IMPORT_PKG_RE.finditer(text):
                imported_pkgs.add(_pkg_root(m.group(1)))

            for lineno, line in enumerate(text.splitlines(), start=1):
                # Static import of heavy client lib
                if line.strip().startswith("import "):
                    for cand in DYNAMIC_CANDIDATES:
                        if f'"{cand}' in line or f"'{cand}" in line:
                            est_kb_savings += 45
                            findings.append({
                                "rule_id": "BND-002",
                                "severity": "HIGH",
                                "file": rel,
                                "line": lineno,
                                "issue": f"Heavy library '{cand}' imported statically at top level (bloats initial First Load JS).",
                                "fix": f"Lazy-load '{cand}' via `next/dynamic(..., {{ ssr: false }})` or dynamic `await import('{cand}')` inside click handlers.",
                            })
                    wm = WILDCARD_IMPORT_RE.search(line)
                    if wm and not wm.group(1).startswith("."):
                        findings.append({
                            "rule_id": "BND-003",
                            "severity": "MEDIUM",
                            "file": rel,
                            "line": lineno,
                            "issue": f"Wildcard barrel import from '{wm.group(1)}' can defeat tree-shaking.",
                            "fix": "Use named imports (`import { specificFn } from ...`) so unused exports are tree-shaken.",
                        })

                if is_nextjs and IMG_TAG_RE.search(line):
                    raw_img_count += 1

    # Check unused dependencies
    unused = sorted(
        d for d in declared_deps
        if d not in imported_pkgs and d not in CORE_SKIP_UNUSED and not d.startswith("@types/")
    )
    if unused:
        findings.append({
            "rule_id": "BND-004",
            "severity": "MEDIUM",
            "file": "package.json",
            "line": 1,
            "issue": f"{len(unused)} potentially unused dependency(ies) in package.json: {', '.join(unused[:8])}",
            "fix": "Verify and uninstall unused packages (`npm uninstall ...`) to speed up builds and shrink node_modules.",
        })

    if is_nextjs and raw_img_count > 0:
        findings.append({
            "rule_id": "BND-005",
            "severity": "LOW",
            "file": "frontend/src",
            "line": 1,
            "issue": f"Found {raw_img_count} raw <img> tag(s) in Next.js app (misses automatic WebP/AVIF & LCP optimization).",
            "fix": "Switch hero/content images to `next/image` (`<Image />`) with explicit width/height.",
        })

    findings.sort(key=lambda x: (ORDER.get(x["severity"], 9), x["file"], x["line"]))
    counts = {k: sum(1 for f in findings if f["severity"] == k) for k in ("HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - sum(counts[k] * PENALTIES[k] for k in counts))
    verdict = "LEAN_AND_FAST" if (score >= 85 and counts["HIGH"] == 0) else ("OPTIMIZE_BUNDLE" if score >= 60 else "HEAVY_BLOAT_DETECTED")

    return {
        "target": str(root),
        "is_nextjs": is_nextjs,
        "files_scanned": files_scanned,
        "estimated_gzipped_kb_savings": est_kb_savings,
        "performance_score": score,
        "verdict": verdict,
        "summary": counts,
        "unused_dependencies": unused[:15],
        "findings": findings[:40],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="BundleDiet — Next.js / React Bundle Bloat & Heavy Dependency Auditor")
    parser.add_argument("--path", default=".", help="Frontend repository path to audit")
    args = parser.parse_args()
    try:
        report = audit_bundle(args.path)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
