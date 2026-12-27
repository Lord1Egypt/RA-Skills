#!/usr/bin/env python3
"""
TestPilot — Local-First Test Framework Detector & Coverage Gap Finder (Zero Dependencies)

Scans Python, JS/TS/Next.js, and Go repositories to auto-detect the configured test runner
(pytest, unittest, vitest, jest, playwright, go test), identify untested source files,
extract public functions/endpoints needing tests, and compute a 0-100 Test Hygiene Score.

Usage:
  python scripts/detect_test_suite.py --path .
"""

import argparse
import ast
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
    "coverage",
    "migrations",
}

SOURCE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".go"}
JS_EXPORT_RE = re.compile(
    r"""export\s+(?:default\s+)?(?:async\s+)?(?:function|const|class)\s+([A-Za-z_][A-Za-z0-9_]*)"""
)
GO_FUNC_RE = re.compile(r"""^func\s+(?:\([^)]+\)\s+)?([A-Z][A-Za-z0-9_]*)\s*\(""", re.MULTILINE)


def _is_test_file(path: Path) -> bool:
    name = path.name.lower()
    parts_low = [p.lower() for p in path.parts]
    if any(p in {"tests", "test", "__tests__", "spec", "e2e"} for p in parts_low):
        return True
    return (
        name.startswith("test_")
        or name.endswith(("_test.py", "_test.go", ".test.js", ".test.ts", ".test.jsx", ".test.tsx", ".spec.js", ".spec.ts", ".spec.jsx", ".spec.tsx"))
    )


def _extract_symbols(fp: Path) -> List[str]:
    try:
        text = fp.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []

    ext = fp.suffix.lower()
    symbols: List[str] = []
    if ext == ".py":
        try:
            tree = ast.parse(text)
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    if not node.name.startswith("_"):
                        symbols.append(node.name)
        except SyntaxError:
            pass
    elif ext in {".js", ".jsx", ".ts", ".tsx"}:
        symbols = JS_EXPORT_RE.findall(text)
    elif ext == ".go":
        symbols = GO_FUNC_RE.findall(text)
    return symbols[:12]


def _normalize_stem(name: str) -> str:
    low = name.lower()
    for prefix in ("test_",):
        if low.startswith(prefix):
            low = low[len(prefix):]
    for suffix in ("_test", ".test", ".spec"):
        if low.endswith(suffix):
            low = low[:-len(suffix)]
    return low


def detect_test_suite(target_path: str) -> Dict[str, Any]:
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Target path does not exist: {root}")

    frameworks: List[Dict[str, str]] = []
    source_files: List[Path] = []
    test_files: List[Path] = []
    tested_stems: Set[str] = set()

    # 1. Detect frameworks from config files
    pkg_json = root / "package.json"
    if not pkg_json.exists() and (root / "frontend" / "package.json").exists():
        pkg_json = root / "frontend" / "package.json"

    if pkg_json.exists():
        try:
            pdata = json.loads(pkg_json.read_text(encoding="utf-8"))
            all_deps = {
                **(pdata.get("dependencies") or {}),
                **(pdata.get("devDependencies") or {}),
            }
            scripts = pdata.get("scripts") or {}
            if "vitest" in all_deps:
                frameworks.append({"language": "JS/TS", "framework": "vitest", "command": "npx vitest run"})
            elif "jest" in all_deps:
                frameworks.append({"language": "JS/TS", "framework": "jest", "command": "npx jest"})
            if "@playwright/test" in all_deps or "playwright" in all_deps:
                frameworks.append({"language": "JS/TS", "framework": "playwright", "command": "npx playwright test"})
            if not any(f["language"] == "JS/TS" for f in frameworks) and "test" in scripts:
                frameworks.append({"language": "JS/TS", "framework": "npm-test", "command": "npm test"})
        except Exception:
            pass

    req_candidates = [root / "requirements.txt", root / "backend" / "requirements.txt", root / "pyproject.toml"]
    py_text = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore").lower()
        for p in req_candidates
        if p.exists()
    )
    if "pytest" in py_text or (root / "pytest.ini").exists():
        frameworks.append({"language": "Python", "framework": "pytest", "command": "pytest -q"})
    elif any(p.exists() for p in req_candidates):
        frameworks.append({"language": "Python", "framework": "unittest (stdlib)", "command": "python -m unittest discover"})

    if (root / "go.mod").exists():
        frameworks.append({"language": "Go", "framework": "go-test", "command": "go test ./..."})

    # 2. Walk repository for source & test files
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            fp = Path(dirpath) / fname
            if fp.suffix.lower() not in SOURCE_EXTS:
                continue
            if fname in {"detect_test_suite.py", "__init__.py", "setup.py", "next.config.js", "next.config.mjs", "tailwind.config.js", "postcss.config.js"}:
                continue
            if _is_test_file(fp):
                test_files.append(fp)
                tested_stems.add(_normalize_stem(fp.stem))
            else:
                source_files.append(fp)

    # 3. Identify untested source files and extract testable symbols
    untested: List[Dict[str, Any]] = []
    for sf in source_files:
        stem = _normalize_stem(sf.stem)
        if stem not in tested_stems:
            rel = sf.relative_to(root).as_posix()
            symbols = _extract_symbols(sf)
            ext = sf.suffix.lower()
            if ext == ".py":
                suggested_test = f"tests/test_{sf.stem}.py"
            elif ext == ".go":
                suggested_test = f"{sf.parent.relative_to(root).as_posix()}/{sf.stem}_test.go".lstrip("./")
            else:
                suggested_test = f"{sf.parent.relative_to(root).as_posix()}/{sf.stem}.test{ext}".lstrip("./")

            untested.append(
                {
                    "source_file": rel,
                    "suggested_test_file": suggested_test,
                    "public_symbols": symbols,
                    "priority": "HIGH" if len(symbols) >= 3 else "MEDIUM",
                }
            )

    untested.sort(key=lambda x: (0 if x["priority"] == "HIGH" else 1, -len(x["public_symbols"]), x["source_file"]))

    total_src = len(source_files)
    covered_src = max(0, total_src - len(untested))
    coverage_ratio = (covered_src / total_src) if total_src > 0 else 1.0
    score = int(round(coverage_ratio * 100))

    if total_src == 0:
        status = "NO_SOURCE_FILES"
    elif score >= 80:
        status = "EXCELLENT_COVERAGE"
    elif score >= 40:
        status = "NEEDS_MORE_TESTS"
    else:
        status = "CRITICAL_TEST_GAPS"

    return {
        "target": str(root),
        "detected_frameworks": frameworks or [{"language": "Unknown", "framework": "none-detected", "command": "Configure pytest / vitest / jest"}],
        "source_files_count": total_src,
        "test_files_count": len(test_files),
        "untested_files_count": len(untested),
        "test_hygiene_score": score,
        "status": status,
        "priority_test_targets": untested[:25],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="TestPilot — Auto-Detect Test Framework & Coverage Gap Finder"
    )
    parser.add_argument("--path", default=".", help="Repository path to analyze")
    args = parser.parse_args()

    try:
        report = detect_test_suite(args.path)
    except FileNotFoundError as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
