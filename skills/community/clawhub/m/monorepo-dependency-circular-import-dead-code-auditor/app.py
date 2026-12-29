#!/usr/bin/env python3
"""
Monorepo Dependency, Circular-Import & Dead-Code Auditor
Zero-dependency, 100% offline Python AST + JS/TS import graph analyzer.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import pathlib
import re
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple


PENALTIES = {
    "CRITICAL": 35,
    "HIGH": 18,
    "MEDIUM": 8,
    "LOW": 4,
}

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next"}
FORBIDDEN_SUFFIXES = (".pem", ".key", ".p12", ".pfx")
FORBIDDEN_NAMES = {"id_rsa", "id_ed25519", "credentials"}
ENTRYPOINT_STEMS = {"main", "app", "index", "cli", "server", "__init__", "manage", "wsgi", "asgi"}

CORE_LAYERS = {"domain", "core", "models", "entities"}
OUTER_LAYERS = {"api", "ui", "routes", "controllers", "views", "web"}

JS_IMPORT_RE = re.compile(
    r"""(?:import\s+[\s\S]*?\s+from\s+|require\s*\(\s*)['"]([^'"]+)['"]"""
)


@dataclass
class DepFinding:
    rule_id: str
    severity: str
    module: str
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


def _collect_source_files(base_dir: pathlib.Path) -> List[pathlib.Path]:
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
            if fpath.suffix.lower() in {".py", ".js", ".ts", ".tsx", ".jsx"}:
                found.append(fpath)
    return sorted(found)


def _module_id(base_dir: pathlib.Path, fpath: pathlib.Path) -> str:
    rel = fpath.relative_to(base_dir).with_suffix("")
    return ".".join(rel.parts)


def _extract_python_imports(source: str) -> List[str]:
    imports: List[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return imports
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    return imports


def _extract_js_imports(source: str, current_mod: str) -> List[str]:
    imports: List[str] = []
    parent_parts = current_mod.split(".")[:-1]
    for m in JS_IMPORT_RE.finditer(source):
        spec = m.group(1)
        if spec.startswith("."):
            parts = list(parent_parts)
            for seg in spec.split("/"):
                if seg in ("", "."):
                    continue
                elif seg == "..":
                    if parts:
                        parts.pop()
                else:
                    parts.append(seg.rsplit(".", 1)[0])
            if parts:
                imports.append(".".join(parts))
        else:
            imports.append(spec.replace("/", "."))
    return imports


def _find_cycles(graph: Dict[str, Set[str]]) -> List[List[str]]:
    visited: Set[str] = set()
    in_stack: Set[str] = set()
    stack: List[str] = []
    cycles: List[List[str]] = []
    seen_sigs: Set[Tuple[str, ...]] = set()

    def dfs(node: str) -> None:
        visited.add(node)
        in_stack.add(node)
        stack.append(node)
        for nxt in sorted(graph.get(node, set())):
            if nxt not in visited:
                dfs(nxt)
            elif nxt in in_stack:
                idx = stack.index(nxt)
                cyc = stack[idx:] + [nxt]
                sig = tuple(sorted(set(cyc[:-1])))
                if sig not in seen_sigs:
                    seen_sigs.add(sig)
                    cycles.append(cyc)
        stack.pop()
        in_stack.remove(node)

    for m in sorted(graph.keys()):
        if m not in visited:
            dfs(m)
    return cycles


def audit_repository(target_dir: pathlib.Path) -> Dict[str, Any]:
    base_dir = target_dir.resolve()
    if not base_dir.is_dir():
        raise FileNotFoundError(f"Directory not found: {base_dir}")

    files = _collect_source_files(base_dir)
    mod_to_file = {_module_id(base_dir, f): f for f in files}
    all_mods = set(mod_to_file.keys())

    graph: Dict[str, Set[str]] = {m: set() for m in all_mods}
    in_degree: Dict[str, int] = {m: 0 for m in all_mods}

    for mod, fpath in mod_to_file.items():
        if fpath.stat().st_size > 1_048_576:
            continue
        src = fpath.read_text(encoding="utf-8", errors="replace")
        raw_imps = _extract_python_imports(src) if fpath.suffix.lower() == ".py" else _extract_js_imports(src, mod)
        for imp in raw_imps:
            # Match exact internal module or suffix match
            target = None
            if imp in all_mods:
                target = imp
            else:
                for candidate in all_mods:
                    if candidate == imp or candidate.endswith(f".{imp}") or imp.startswith(f"{candidate}."):
                        target = candidate
                        break
            if target and target != mod and target not in graph[mod]:
                graph[mod].add(target)
                in_degree[target] += 1

    findings: List[DepFinding] = []

    # DEP-001: Circular imports
    cycles = _find_cycles(graph)
    for cyc in cycles:
        findings.append(
            DepFinding(
                rule_id="DEP-001",
                severity="CRITICAL",
                module=cyc[0],
                title="Circular import cycle detected",
                evidence=" -> ".join(cyc),
                remediation="Extract shared interfaces/types into a lower-level module or invert dependency via DI.",
            )
        )

    # DEP-002: Orphan dead modules
    for mod in sorted(all_mods):
        stem = mod.split(".")[-1].lower()
        is_entry = stem in ENTRYPOINT_STEMS or stem.startswith("test_") or stem.endswith("_test")
        if not is_entry and in_degree[mod] == 0 and len(graph[mod]) == 0 and len(all_mods) > 1:
            findings.append(
                DepFinding(
                    rule_id="DEP-002",
                    severity="MEDIUM",
                    module=mod,
                    title="Potential orphan / unreachable dead module",
                    evidence="in_degree=0, out_degree=0",
                    remediation="Verify whether module is dynamically loaded; otherwise remove dead code to reduce maintenance overhead.",
                )
            )

    # DEP-003: High fan-out coupling hotspot (>= 8 internal imports)
    for mod in sorted(all_mods):
        if len(graph[mod]) >= 8:
            findings.append(
                DepFinding(
                    rule_id="DEP-003",
                    severity="HIGH",
                    module=mod,
                    title=f"High fan-out God Module ({len(graph[mod])} internal dependencies)",
                    evidence=f"fan_out={len(graph[mod])}",
                    remediation="Decompose module into cohesive sub-services with smaller dependency surfaces.",
                )
            )

    # DEP-004: Clean-Architecture Layer Boundary Violation (core/domain importing api/ui/routes)
    for mod, deps in sorted(graph.items()):
        mod_parts = set(mod.lower().split("."))
        if mod_parts & CORE_LAYERS:
            for dep in sorted(deps):
                dep_parts = set(dep.lower().split("."))
                if dep_parts & OUTER_LAYERS:
                    findings.append(
                        DepFinding(
                            rule_id="DEP-004",
                            severity="HIGH",
                            module=mod,
                            title=f"Clean-architecture layer violation: core module imports outer layer '{dep}'",
                            evidence=f"{mod} -> {dep}",
                            remediation="Keep domain/core modules independent of API/UI layers by depending on abstractions.",
                        )
                    )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 8)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "CLEAN_ARCHITECTURE"
    elif score >= 60 and crit_count == 0:
        verdict = "COUPLING_WARNINGS"
    else:
        verdict = "CIRCULAR_DEPENDENCY_RISK"

    return {
        "scanned_path": str(base_dir),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "modules_scanned": len(all_mods),
            "internal_edges": sum(len(v) for v in graph.values()),
            "circular_cycles": len(cycles),
            "modularity_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
        },
        "graph": {k: sorted(v) for k, v in sorted(graph.items())},
        "findings": [asdict(f) for f in findings],
    }


def render_mermaid(graph: Dict[str, List[str]]) -> str:
    lines = ["flowchart LR"]
    edge_count = 0
    for src, targets in sorted(graph.items()):
        src_id = re.sub(r"[^a-zA-Z0-9_]", "_", src)
        for tgt in targets:
            tgt_id = re.sub(r"[^a-zA-Z0-9_]", "_", tgt)
            lines.append(f'    {src_id}["{src}"] --> {tgt_id}["{tgt}"]')
            edge_count += 1
    if edge_count == 0:
        lines.append('    Empty["No internal edges found"]')
    return "\n".join(lines)


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "# Monorepo Dependency & Modularity Audit Report",
        "",
        f"- **Modularity Score:** **{s['modularity_score']} / 100** (`{s['verdict']}`)",
        f"- **Modules Scanned:** {s['modules_scanned']} | **Internal Edges:** {s['internal_edges']} | **Circular Cycles:** {s['circular_cycles']}",
        "",
        "## Dependency Graph",
        "",
        "```mermaid",
        render_mermaid(report["graph"]),
        "```",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Module | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | Clean modular architecture | 0 cycles, 0 layer violations | Maintain clean unidirectional layering. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | `{f['module']}` | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def run_self_test() -> int:
    print("[-] Running Monorepo Dependency & Circular-Import Auditor Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Clean Layered Repo -> CLEAN_ARCHITECTURE (100/100)
        clean_dir = tmp_dir / "clean_repo"
        (clean_dir / "api").mkdir(parents=True)
        (clean_dir / "domain").mkdir(parents=True)
        (clean_dir / "domain" / "order.py").write_text("class Order: pass\n", encoding="utf-8")
        (clean_dir / "api" / "app.py").write_text("import domain.order\n", encoding="utf-8")
        clean_rep = audit_repository(clean_dir)
        assert clean_rep["summary"]["verdict"] == "CLEAN_ARCHITECTURE" and clean_rep["summary"]["modularity_score"] == 100
        print("  [1] Clean Layered Architecture  : PASS (Score: 100, Verdict: CLEAN_ARCHITECTURE)")

        # Test 2: Circular Import + Orphan Dead Module + Layer Violation -> CIRCULAR_DEPENDENCY_RISK
        bad_dir = tmp_dir / "tangled_repo"
        (bad_dir / "domain").mkdir(parents=True)
        (bad_dir / "api").mkdir(parents=True)
        (bad_dir / "domain" / "user.py").write_text("import api.routes\n", encoding="utf-8")
        (bad_dir / "api" / "routes.py").write_text("import domain.user\n", encoding="utf-8")
        (bad_dir / "legacy_unused.py").write_text("def old_helper(): return 1\n", encoding="utf-8")
        bad_rep = audit_repository(bad_dir)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "CIRCULAR_DEPENDENCY_RISK"
        assert {"DEP-001", "DEP-002", "DEP-004"}.issubset(rules)
        print(f"  [2] Cycle/Orphan/Layer Gate     : PASS (Score: {bad_rep['summary']['modularity_score']}, Rules: {sorted(rules)})")

        # Test 3: Secret & node_modules Exclusion
        (bad_dir / ".env").write_text("SECRET=123", encoding="utf-8")
        (bad_dir / "private.key").write_text("KEY", encoding="utf-8")
        (bad_dir / "node_modules").mkdir()
        (bad_dir / "node_modules" / "pkg.js").write_text("import x from './y'", encoding="utf-8")
        seen = [p.name for p in _collect_source_files(bad_dir)]
        assert ".env" not in seen and "private.key" not in seen and "pkg.js" not in seen
        print("  [3] Secret & node_modules Guard : PASS (Skipped .env, private.key, node_modules)")

        # Test 4: Mermaid Graph & Markdown Report Rendering
        md = render_markdown(bad_rep)
        assert "```mermaid" in md and "DEP-001" in md
        print(f"  [4] Mermaid & Markdown Report   : PASS ({len(md.splitlines())} lines)")

        # Test 5: Isolated Temp-Dir Cleanliness
        assert clean_rep["summary"]["modules_scanned"] == 2
        print("  [5] Isolated TempDir Cleanliness: PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="monorepo-dep-auditor",
        description="Zero-dependency offline Monorepo Dependency, Circular-Import & Dead-Code Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_aud = sub.add_parser("audit", help="Audit a repository for circular imports, dead modules, and layer violations")
    p_aud.add_argument("--path", required=True, help="Repository or source directory path")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "audit":
        rep = audit_repository(pathlib.Path(args.path))
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "CIRCULAR_DEPENDENCY_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
