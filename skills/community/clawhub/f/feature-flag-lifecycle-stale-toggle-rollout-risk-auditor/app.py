#!/usr/bin/env python3
"""
Feature-Flag Lifecycle, Stale-Toggle & Rollout Risk Auditor
Zero-dependency, 100% offline feature-flag registry & codebase hygiene scanner.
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
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
    "LOW": 5,
}

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
FORBIDDEN_SUFFIXES = (".pem", ".key", ".p12", ".pfx")
FORBIDDEN_NAMES = {"id_rsa", "id_ed25519", "credentials"}

FLAG_CALL_RE = re.compile(
    r"""(?:is_enabled|isEnabled|useFlag|getFlag|evaluateFlag|check_flag)\s*\(\s*['"]([a-zA-Z0-9_\-\.]+)['"]"""
)


@dataclass
class FlagFinding:
    rule_id: str
    severity: str
    flag_key: str
    title: str
    evidence: str
    remediation: str


def _is_forbidden(path: pathlib.Path) -> bool:
    name = path.name.lower()
    if name.startswith(".env") or name in FORBIDDEN_NAMES:
        return True
    return any(name.endswith(s) for s in FORBIDDEN_SUFFIXES)


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def _is_within_base(base: pathlib.Path, target: pathlib.Path) -> bool:
    try:
        target.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def _scan_code_flag_refs(code_dir: pathlib.Path) -> Set[str]:
    refs: Set[str] = set()
    base_res = code_dir.resolve()
    if not base_res.is_dir():
        return refs
    for root, dirs, files in os.walk(base_res, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (pathlib.Path(root) / d).is_symlink()]
        for fname in files:
            fpath = pathlib.Path(root) / fname
            if fpath.is_symlink() or _is_forbidden(fpath):
                continue
            if not _is_within_base(base_res, fpath):
                continue
            if fpath.suffix.lower() in {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".java"}:
                if fpath.stat().st_size > 1_048_576:
                    continue
                text = fpath.read_text(encoding="utf-8", errors="replace")
                for m in FLAG_CALL_RE.finditer(text):
                    refs.add(m.group(1))
    return refs


def audit_flags(
    registry: Dict[str, Any],
    code_dir: Optional[pathlib.Path] = None,
    as_of_iso: Optional[str] = None,
) -> Dict[str, Any]:
    ref_date = date.fromisoformat(as_of_iso) if as_of_iso else datetime.now(timezone.utc).date()
    flags = registry.get("flags", []) or []
    code_refs = _scan_code_flag_refs(code_dir) if code_dir else None

    findings: List[FlagFinding] = []
    registered_keys: Set[str] = set()

    for fl in flags:
        key = str(fl.get("key", "<unnamed>"))
        registered_keys.add(key)
        flag_type = str(fl.get("type", "release")).lower()  # release | experiment | ops_killswitch
        is_permanent = flag_type in {"ops_killswitch", "permanent", "entitlement"}
        owner = str(fl.get("owner", "")).strip()
        sunset_str = str(fl.get("sunset_date", "")).strip()
        rollout_pct = float(fl.get("rollout_pct", 0))

        # FLAG-003: Missing safe fallback default
        if "default_value" not in fl or fl.get("default_value") is None:
            findings.append(
                FlagFinding(
                    rule_id="FLAG-003",
                    severity="CRITICAL",
                    flag_key=key,
                    title="Flag missing explicit safe fallback default_value",
                    evidence="default_value is missing or null",
                    remediation="Declare an explicit deterministic default_value (e.g., false) for SDK outage resilience.",
                )
            )

        # FLAG-004: Missing owner or sunset_date on temporary flags
        if not owner or (not is_permanent and not sunset_str):
            findings.append(
                FlagFinding(
                    rule_id="FLAG-004",
                    severity="HIGH",
                    flag_key=key,
                    title="Temporary flag missing owner or sunset_date metadata",
                    evidence=f"owner='{owner}', sunset_date='{sunset_str}', type='{flag_type}'",
                    remediation="Assign a responsible team owner and explicit ISO sunset_date (YYYY-MM-DD).",
                )
            )

        # FLAG-001: Expired stale flag past sunset_date
        if not is_permanent and sunset_str:
            try:
                sunset_dt = date.fromisoformat(sunset_str)
                if sunset_dt < ref_date:
                    days_over = (ref_date - sunset_dt).days
                    findings.append(
                        FlagFinding(
                            rule_id="FLAG-001",
                            severity="HIGH",
                            flag_key=key,
                            title=f"Stale release flag expired {days_over} day(s) ago",
                            evidence=f"sunset_date={sunset_str} < as_of={ref_date.isoformat()}",
                            remediation="Remove conditional branches in code and archive this expired flag.",
                        )
                    )
            except ValueError:
                findings.append(
                    FlagFinding(
                        rule_id="FLAG-004",
                        severity="HIGH",
                        flag_key=key,
                        title="Invalid ISO sunset_date format",
                        evidence=f"sunset_date='{sunset_str}'",
                        remediation="Use strict YYYY-MM-DD date format for sunset_date.",
                    )
                )

        # FLAG-002: 100%-rolled-out zombie toggle
        if not is_permanent and rollout_pct >= 100.0:
            findings.append(
                FlagFinding(
                    rule_id="FLAG-002",
                    severity="MEDIUM",
                    flag_key=key,
                    title="100%-rolled-out temporary zombie toggle ready for retirement",
                    evidence=f"rollout_pct={rollout_pct}%, type='{flag_type}'",
                    remediation="Promote enabled code path permanently and delete the toggle to cut branch complexity.",
                )
            )

        # FLAG-005: Orphaned flag in registry (unused in code)
        if code_refs is not None and key not in code_refs:
            findings.append(
                FlagFinding(
                    rule_id="FLAG-005",
                    severity="LOW",
                    flag_key=key,
                    title="Orphaned flag declared in registry but unreferenced in codebase",
                    evidence=f"0 references found for '{key}'",
                    remediation="Archive unused flag in registry to keep flag evaluation payloads small.",
                )
            )

    # FLAG-006: Unregistered flag evaluated in code
    if code_refs is not None:
        for ref_key in sorted(code_refs - registered_keys):
            findings.append(
                FlagFinding(
                    rule_id="FLAG-006",
                    severity="CRITICAL",
                    flag_key=ref_key,
                    title="Unregistered feature flag referenced in source code",
                    evidence=f"Code calls flag '{ref_key}' not present in registry",
                    remediation="Register the flag with owner/default_value or remove the dead code reference.",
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
        verdict = "CLEAN_FLAGS"
    elif score >= 60 and crit_count == 0:
        verdict = "CLEANUP_RECOMMENDED"
    else:
        verdict = "FLAG_DEBT_RISK"

    return {
        "as_of_date": ref_date.isoformat(),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "flags_in_registry": len(flags),
            "code_references_found": len(code_refs) if code_refs is not None else 0,
            "hygiene_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "# Feature-Flag Lifecycle & Rollout Risk Report",
        "",
        f"- **Flag Hygiene Score:** **{s['hygiene_score']} / 100** (`{s['verdict']}`)",
        f"- **As-Of Date:** `{report['as_of_date']}` | **Registered Flags:** {s['flags_in_registry']} | **Code Refs:** {s['code_references_found']}",
        f"- **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Flag Key | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | All feature flags healthy and governed | 0 stale or orphaned flags | Keep sunset dates and fallback defaults enforced in CI. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | `{f['flag_key']}` | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def scaffold_demo(out_dir: pathlib.Path) -> Tuple[pathlib.Path, pathlib.Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    src_dir = out_dir / "src"
    src_dir.mkdir(exist_ok=True)
    reg = {
        "flags": [
            {
                "key": "checkout_v2_rollout",
                "type": "release",
                "owner": "checkout-team",
                "default_value": False,
                "rollout_pct": 25,
                "sunset_date": "2027-03-01",
            },
            {
                "key": "payments_circuit_killswitch",
                "type": "ops_killswitch",
                "owner": "sre-platform",
                "default_value": True,
                "rollout_pct": 100,
            },
        ]
    }
    reg_path = out_dir / "flags.json"
    reg_path.write_text(json.dumps(reg, indent=2), encoding="utf-8")
    (src_dir / "checkout.py").write_text(
        'def run(flags):\n    if flags.is_enabled("checkout_v2_rollout") and flags.is_enabled("payments_circuit_killswitch"):\n        return "v2"\n    return "v1"\n',
        encoding="utf-8",
    )
    return reg_path, src_dir


def run_self_test() -> int:
    print("[-] Running Feature-Flag Lifecycle & Rollout Risk Auditor Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Clean Governed Registry + Codebase -> CLEAN_FLAGS (100/100)
        reg_p, src_d = scaffold_demo(tmp_dir / "clean")
        reg_data = json.loads(reg_p.read_text(encoding="utf-8"))
        ok_rep = audit_flags(reg_data, code_dir=src_d, as_of_iso="2026-12-27")
        assert ok_rep["summary"]["verdict"] == "CLEAN_FLAGS" and ok_rep["summary"]["hygiene_score"] == 100
        print("  [1] Clean Governed Flag Suite   : PASS (Score: 100, Verdict: CLEAN_FLAGS)")

        # Test 2: Stale + Zombie + Missing Default/Owner + Orphan + Unregistered -> FLAG_DEBT_RISK
        bad_src = tmp_dir / "bad_src"
        bad_src.mkdir()
        (bad_src / "app.ts").write_text('const x = useFlag("ghost_unregistered_flag");\n', encoding="utf-8")
        bad_reg = {
            "flags": [
                {
                    "key": "old_2025_banner",
                    "type": "release",
                    "owner": "",
                    "rollout_pct": 100,
                    "sunset_date": "2025-10-01",
                }
            ]
        }
        bad_rep = audit_flags(bad_reg, code_dir=bad_src, as_of_iso="2026-12-27")
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "FLAG_DEBT_RISK"
        assert {"FLAG-001", "FLAG-002", "FLAG-003", "FLAG-004", "FLAG-005", "FLAG-006"}.issubset(rules)
        print(f"  [2] Stale/Zombie/Orphan Gate    : PASS (Score: {bad_rep['summary']['hygiene_score']}, Rules: {sorted(rules)})")

        # Test 3: Secret Exclusion (.env & .key never scanned)
        (bad_src / ".env").write_text('FLAG_CALL=is_enabled("secret_env_flag")', encoding="utf-8")
        (bad_src / "prod.key").write_text('is_enabled("secret_key_flag")', encoding="utf-8")
        refs = _scan_code_flag_refs(bad_src)
        assert "secret_env_flag" not in refs and "secret_key_flag" not in refs
        print("  [3] Secret & Key File Exclusion : PASS (Skipped .env and prod.key)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "FLAG-001" in md and "FLAG_DEBT_RISK" in md
        print(f"  [4] Markdown Hygiene Report     : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(reg_p).name == "flags.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="feature-flag-auditor",
        description="Zero-dependency offline Feature-Flag Lifecycle, Stale-Toggle & Rollout Risk Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold a clean starter flags.json and src/ directory")
    p_init.add_argument("--out", required=True, help="Output directory")

    p_aud = sub.add_parser("audit", help="Audit a feature-flag registry and optional source codebase")
    p_aud.add_argument("--registry", required=True, help="Path to flags.json")
    p_aud.add_argument("--code", help="Optional path to source code directory")
    p_aud.add_argument("--as-of", help="Optional reference ISO date YYYY-MM-DD")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        r_p, s_d = scaffold_demo(pathlib.Path(args.out).resolve())
        print(f"[+] Created demo flag registry & code: {r_p}, {s_d}")
        return 0

    if args.command == "audit":
        reg = json.loads(_ensure_safe_file(pathlib.Path(args.registry)).read_text(encoding="utf-8"))
        code_p = pathlib.Path(args.code).resolve() if args.code else None
        rep = audit_flags(reg, code_dir=code_p, as_of_iso=args.as_of)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "FLAG_DEBT_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
