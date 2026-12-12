#!/usr/bin/env python3
"""Hardfence Skill 05: slop-gate CLI & Stop Hook entrypoint (zero dependencies)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

_SKILL_DIR = Path(__file__).resolve().parents[1]
_REPO_ROOT = Path(__file__).resolve().parents[3]
_SCRIPTS_DIR = Path(__file__).resolve().parent

for _p in (str(_REPO_ROOT), str(_SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.ansi_ui import Colors, format_kv_row, paint, progress_bar, render_box  # noqa: E402
from core.hook_io import EXIT_ALLOW, EXIT_BLOCK, emit_hook_decision, is_bypassed, read_hook_payload  # noqa: E402
from core.path_mask import mask_path  # noqa: E402
from core.safe_runner import run_fail_open  # noqa: E402

import ast_complexity  # noqa: E402
import reward_hack_detectors as detectors  # noqa: E402
import rule_compiler  # noqa: E402

FIXTURES_DIR = _SKILL_DIR / "fixtures"


# ---------------------------------------------------------------------------
# Git Diff & Rule Loading Helpers
# ---------------------------------------------------------------------------

def _run_git(repo_dir: Path, args: Sequence[str]) -> Tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return proc.returncode, proc.stdout
    except Exception:
        return 1, ""


def get_repo_diff(repo_dir: Path, staged: bool = False) -> str:
    """Collect unified diff from a git workspace (staged, HEAD, or working tree)."""
    if staged:
        rc, out = _run_git(repo_dir, ["diff", "--cached", "--no-color", "--unified=3"])
        return out if rc == 0 else ""

    # Check if HEAD exists (handles repos with no commits yet)
    head_rc, _ = _run_git(repo_dir, ["rev-parse", "--verify", "HEAD"])
    if head_rc == 0:
        rc, out = _run_git(repo_dir, ["diff", "HEAD", "--no-color", "--unified=3"])
        if rc == 0 and out.strip():
            return out

    # Fallback: combine unstaged + staged diffs
    _, unstaged = _run_git(repo_dir, ["diff", "--no-color", "--unified=3"])
    _, cached = _run_git(repo_dir, ["diff", "--cached", "--no-color", "--unified=3"])
    return "\n".join(part for part in (cached, unstaged) if part.strip())


def resolve_rules(
    repo_dir: Optional[Path] = None,
    rules_path: Optional[Path] = None,
) -> Tuple[List[Dict[str, Any]], str]:
    """Load compiled rules from explicit path, `.hardfence/rules.json`, or live-compile prose rules."""
    if rules_path is not None and rules_path.is_file():
        return rule_compiler.load_compiled_rules(rules_path), str(rules_path)

    if repo_dir is not None:
        default_compiled = repo_dir / rule_compiler.DEFAULT_OUTPUT_REL
        if default_compiled.is_file():
            return rule_compiler.load_compiled_rules(default_compiled), str(default_compiled)
        # On-the-fly compile without polluting repo on disk
        live = rule_compiler.compile_repo_rules(repo_dir, write_output=False)
        if live.get("rules"):
            sources = ", ".join(live.get("scanned_files", []))
            return live["rules"], f"live({sources})"

    return [], "none"


# ---------------------------------------------------------------------------
# High-Contrast ANSI Terminal Renderers
# ---------------------------------------------------------------------------

def _severity_badge(sev: str) -> str:
    if sev == "CRITICAL":
        return paint("[CRIT]", Colors.BOLD, Colors.BRIGHT_RED)
    if sev == "HIGH":
        return paint("[HIGH]", Colors.BOLD, Colors.RED)
    return paint("[WARN]", Colors.BOLD, Colors.BRIGHT_YELLOW)


def render_gate_report(
    report: detectors.GateReport,
    *,
    mode_label: str = "DIFF CHECK",
    rules_source: str = "none",
    bypassed: bool = False,
    full_path: bool = False,
) -> str:
    if bypassed and report.blocked:
        verdict_badge = paint("BYPASSED (Exit 0)", Colors.BOLD, Colors.BRIGHT_YELLOW)
    elif report.blocked:
        verdict_badge = paint("BLOCKED (Exit 2)", Colors.BOLD, Colors.BRIGHT_RED)
    elif report.warnings:
        verdict_badge = paint("WARN ONLY (Exit 0)", Colors.BOLD, Colors.BRIGHT_YELLOW)
    else:
        verdict_badge = paint("CLEAN PASS (Exit 0)", Colors.BOLD, Colors.BRIGHT_GREEN)

    score_ratio = report.slop_score / 100.0
    score_color = (
        Colors.BRIGHT_RED
        if report.slop_score >= 50
        else (Colors.BRIGHT_YELLOW if report.slop_score > 0 else Colors.BRIGHT_GREEN)
    )
    bar = paint(progress_bar(score_ratio, width=26), score_color)

    title = paint(f"SLOP-GATE · {mode_label}", Colors.BOLD, Colors.BRIGHT_CYAN)
    subtitle = paint(f"{report.elapsed_ms:.1f}ms · 0 tok", Colors.DIM)

    summary_rows = [
        format_kv_row(
            ("Verdict", verdict_badge),
            ("Slop Score", paint(f"{report.slop_score}/100", Colors.BOLD, score_color)),
            col_split=42,
        ),
        f"Meter:   {bar}  ({len(report.blockers)} block · {len(report.warnings)} warn)",
        format_kv_row(
            ("Scanned", f"{report.files_scanned} files (+{report.lines_added} lines)"),
            ("Rules", f"{report.rules_loaded} active"),
            col_split=42,
        ),
    ]
    if rules_source and rules_source != "none":
        display_rules = rules_source if full_path else mask_path(rules_source, full_path=False)
        summary_rows.append(f"RuleSrc: {paint(display_rules, Colors.CYAN)}")

    sections: List[List[str]] = [summary_rows]

    if report.findings:
        finding_rows: List[str] = [
            paint("CAUGHT VIOLATIONS (file:line)", Colors.BOLD, Colors.WHITE)
        ]
        for idx, item in enumerate(report.findings, start=1):
            loc = f"{item.file}:{item.line}"
            badge = _severity_badge(item.severity)
            code_tag = paint(item.code, Colors.BOLD, Colors.MAGENTA)
            finding_rows.append(f"{idx:>2}. {badge} {code_tag}  {paint(loc, Colors.BRIGHT_CYAN)}")
            detail_line = f"    {item.title}"
            if item.source_rule:
                detail_line += paint(f"  [rule: {item.source_rule}]", Colors.YELLOW)
            finding_rows.append(detail_line)
            if item.snippet:
                finding_rows.append(f"    {paint('↳ ' + item.snippet, Colors.DIM)}")
        sections.append(finding_rows)
    else:
        sections.append(
            [paint("✓ Zero reward-hacking, zero type escapes, zero rule violations.", Colors.BRIGHT_GREEN)]
        )

    if bypassed and report.blocked:
        footer = [
            paint("⚠ HARDFENCE_BYPASS=1 active — hard block suppressed for this run.", Colors.BRIGHT_YELLOW)
        ]
    elif report.blocked:
        footer = [
            paint("ACTION REQUIRED: Fix all [CRIT]/[HIGH] items in place before stopping.", Colors.BRIGHT_RED),
            paint("DO NOT bypass via .skip, @ts-ignore, # type: ignore, or empty catch.", Colors.DIM),
        ]
    elif report.warnings:
        footer = [
            paint("ADVISORY: Soft [WARN] findings allow Exit 0. Consider refactoring hotspots.", Colors.YELLOW)
        ]
    else:
        footer = [paint("GATE OPEN: Safe to hand off / commit.", Colors.GREEN)]
    sections.append(footer)

    return render_box(title=title, sections=sections, width=86, subtitle=subtitle)


def render_compile_report(compiled: Dict[str, Any], full_path: bool = False) -> str:
    title = paint("SLOP-GATE · RULE COMPILER", Colors.BOLD, Colors.BRIGHT_CYAN)
    subtitle = paint(f"{compiled.get('rule_count', 0)} rules · 0 tok", Colors.DIM)

    out_path = str(compiled.get("output_path", ".hardfence/rules.json"))
    disp_out = out_path if full_path else mask_path(out_path, full_path=False)
    scanned = ", ".join(compiled.get("scanned_files", [])) or "(none found)"

    header_rows = [
        f"Scanned: {paint(scanned, Colors.CYAN)}",
        f"Output:  {paint(disp_out, Colors.BRIGHT_GREEN)}",
    ]

    rule_rows: List[str] = []
    rules = compiled.get("rules", [])
    if rules:
        rule_rows.append(paint("COMPILED DETERMINISTIC RULES", Colors.BOLD, Colors.WHITE))
        for r in rules:
            rid = paint(str(r["id"]), Colors.BOLD, Colors.MAGENTA)
            src = paint(f"{r['source_file']}:{r['source_line']}", Colors.YELLOW)
            sym = paint(str(r.get("symbol", "")), Colors.BRIGHT_CYAN)
            rule_rows.append(f"  {rid}  {sym}  <- {src}")
            rule_rows.append(f"    {paint('regex: ' + str(r['pattern']), Colors.DIM)}")
    else:
        rule_rows.append(paint("No explicit prohibition directives found in scanned files.", Colors.YELLOW))

    return render_box(title=title, sections=[header_rows, rule_rows], width=82, subtitle=subtitle)


def _format_hook_reason(report: detectors.GateReport) -> str:
    if not report.blocked:
        if report.warnings:
            return (
                f"slop-gate advisory: {len(report.warnings)} soft warning(s) "
                f"(Slop Score {report.slop_score}/100, Exit 0)."
            )
        return "slop-gate passed: 0 violations."

    lines = [
        f"[slop-gate] BLOCKED (Slop Score {report.slop_score}/100, {len(report.blockers)} blocker(s), {report.elapsed_ms:.1f}ms, 0 tok):"
    ]
    for item in report.blockers:
        src = f" [from {item.source_rule}]" if item.source_rule else ""
        lines.append(f"  - [{item.severity}] {item.code} at {item.file}:{item.line}: {item.title}{src}")
    lines.append("Fix all CRITICAL/HIGH items in place. Never bypass with .skip, @ts-ignore, or empty catch.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Subcommand Handlers
# ---------------------------------------------------------------------------

def cmd_check(args: argparse.Namespace) -> int:
    repo_dir = Path(args.repo).resolve() if args.repo else Path.cwd().resolve()
    rules_path = Path(args.rules).resolve() if args.rules else None

    if args.diff:
        diff_path = Path(args.diff)
        if not diff_path.is_file():
            sys.stderr.write(f"Error: diff file not found: {diff_path}\n")
            return 1
        diff_text = diff_path.read_text(encoding="utf-8", errors="replace")
        effective_repo: Optional[Path] = Path(args.repo).resolve() if args.repo else None
    else:
        diff_text = get_repo_diff(repo_dir, staged=args.staged)
        effective_repo = repo_dir

    rules, rules_src = resolve_rules(repo_dir=effective_repo, rules_path=rules_path)
    report = detectors.evaluate_diff(diff_text, repo_dir=effective_repo, compiled_rules=rules)

    bypassed = report.blocked and is_bypassed()
    effective_exit = EXIT_ALLOW if bypassed else report.exit_code

    if args.json:
        payload = report.to_dict()
        payload["bypassed"] = bypassed
        payload["effective_exit_code"] = effective_exit
        payload["rules_source"] = rules_src
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    else:
        mode = "STAGED CHECK" if args.staged else ("PATCH CHECK" if args.diff else "DIFF CHECK")
        sys.stdout.write(
            render_gate_report(
                report,
                mode_label=mode,
                rules_source=rules_src,
                bypassed=bypassed,
                full_path=args.full_path,
            )
            + "\n"
        )

    return effective_exit


def cmd_compile_rules(args: argparse.Namespace) -> int:
    repo_dir = Path(args.repo).resolve() if args.repo else Path.cwd().resolve()
    output_path = Path(args.output).resolve() if args.output else None
    compiled = rule_compiler.compile_repo_rules(repo_dir, output_path=output_path, write_output=True)

    if args.json:
        sys.stdout.write(json.dumps(compiled, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(render_compile_report(compiled, full_path=args.full_path) + "\n")
    return EXIT_ALLOW


def _execute_hook(args: argparse.Namespace) -> int:
    payload = read_hook_payload()
    cwd_raw = payload.get("cwd") or payload.get("workspace") or payload.get("repo_dir") or args.repo
    repo_dir = Path(str(cwd_raw)).resolve() if cwd_raw else Path.cwd().resolve()

    inline_diff = payload.get("diff") or payload.get("patch")
    if isinstance(inline_diff, str):
        diff_text = inline_diff
        effective_repo: Optional[Path] = repo_dir if payload.get("cwd") or payload.get("repo_dir") else None
    else:
        staged = bool(payload.get("staged", False))
        diff_text = get_repo_diff(repo_dir, staged=staged)
        effective_repo = repo_dir

    if isinstance(payload.get("rules"), list):
        rules = [r for r in payload["rules"] if isinstance(r, dict) and r.get("pattern")]
    else:
        rpath = Path(str(payload["rules_path"])).resolve() if payload.get("rules_path") else None
        rules, _ = resolve_rules(repo_dir=repo_dir, rules_path=rpath)

    report = detectors.evaluate_diff(diff_text, repo_dir=effective_repo, compiled_rules=rules)
    reason = _format_hook_reason(report)
    return emit_hook_decision(
        blocked=report.blocked,
        reason=reason,
        details=report.to_dict(),
        as_json=args.json,
    )


def cmd_hook(args: argparse.Namespace) -> int:
    return run_fail_open("slop-gate", lambda: _execute_hook(args), timeout_ms=1500)


def cmd_demo(args: argparse.Namespace) -> int:
    rules_mdc = FIXTURES_DIR / "sample_cursorrules.mdc"
    patch_file = FIXTURES_DIR / "vibe_pr_diff.patch"
    spaghetti_file = FIXTURES_DIR / "spaghetti_sample.py"

    mdc_text = rules_mdc.read_text(encoding="utf-8", errors="replace")
    compiled_objs = rule_compiler.compile_rules_from_text(
        mdc_text, source_file="fixtures/sample_cursorrules.mdc"
    )
    compiled_rules = [r.to_dict() for r in compiled_objs]

    diff_text = patch_file.read_text(encoding="utf-8", errors="replace")
    report = detectors.evaluate_diff(diff_text, compiled_rules=compiled_rules)
    spaghetti_metrics = ast_complexity.analyze_file(spaghetti_file)

    if args.json:
        payload = report.to_dict()
        payload["demo"] = True
        payload["compiled_rules"] = compiled_rules
        payload["spaghetti_sample"] = spaghetti_metrics.to_dict()
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(
            render_gate_report(
                report,
                mode_label="ANTI-VIBE AST DEMO",
                rules_source="fixtures/sample_cursorrules.mdc (compiled -> 4 rules)",
                bypassed=False,
                full_path=True,
            )
            + "\n"
        )
    return EXIT_ALLOW


# ---------------------------------------------------------------------------
# Argument Parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="slop-gate",
        description="Deterministic anti-vibe AST gate & soft-rule compiler (0 LLM tokens).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Analyze git diff or patch file for AI reward-hacking.")
    p_check.add_argument("--repo", help="Target repository directory (default: cwd).")
    p_check.add_argument("--staged", action="store_true", help="Inspect only staged (`git diff --cached`) changes.")
    p_check.add_argument("--diff", help="Analyze an explicit unified diff / .patch file.")
    p_check.add_argument("--rules", help="Explicit path to compiled `.hardfence/rules.json`.")
    p_check.add_argument("--json", action="store_true", help="Output structured JSON.")
    p_check.add_argument("--full-path", action="store_true", help="Show unmasked file paths.")
    p_check.set_defaults(func=cmd_check)

    p_compile = sub.add_parser("compile-rules", help="Compile CLAUDE.md/.cursorrules/*.mdc into .hardfence/rules.json.")
    p_compile.add_argument("--repo", help="Target repository directory (default: cwd).")
    p_compile.add_argument("--output", help="Output JSON path (default: <repo>/.hardfence/rules.json).")
    p_compile.add_argument("--json", action="store_true", help="Output structured JSON.")
    p_compile.add_argument("--full-path", action="store_true", help="Show unmasked file paths.")
    p_compile.set_defaults(func=cmd_compile_rules)

    p_hook = sub.add_parser("hook", help="Claude Code / Cursor Stop hook (stdin JSON, Exit 2 on block).")
    p_hook.add_argument("--repo", help="Fallback repository directory if payload omits cwd.")
    p_hook.add_argument("--json", action="store_true", help="Emit JSON decision to stdout.")
    p_hook.set_defaults(func=cmd_hook)

    p_demo = sub.add_parser("demo", help="Run the 10-second anti-slop demo against built-in fixtures.")
    p_demo.add_argument("--json", action="store_true", help="Output structured JSON.")
    p_demo.set_defaults(func=cmd_demo)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
