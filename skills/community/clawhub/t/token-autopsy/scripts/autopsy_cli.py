#!/usr/bin/env python3
"""hardfence token-autopsy CLI: session bill autopsy, snowball attribution, ignore auto-heal & hook router."""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure hardfence repo root and scripts dir are importable regardless of CWD
_SCRIPTS_DIR = Path(__file__).resolve().parent
_SKILL_DIR = _SCRIPTS_DIR.parent
_REPO_ROOT = _SCRIPTS_DIR.parents[2]
for _p in (str(_REPO_ROOT), str(_SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.ansi_ui import Colors, format_kv_row, paint, progress_bar, render_box
from core.path_mask import mask_path
from ignore_patcher import PatchReport, patch_ignore_files
from log_parsers import (
    SessionRecord,
    WorkspaceEntropyReport,
    analyze_workspace_entropy,
    discover_sessions,
    parse_jsonl_session,
)
from read_guard_hook import evaluate_read_request, run_hook
from snowball_math import AggregateAutopsy, analyze_sessions

FIXTURE_SESSION = _SKILL_DIR / "fixtures" / "bleeding_session.jsonl"
FIXTURE_LARGE_PY = _SKILL_DIR / "fixtures" / "sample_large_module.py"


def _fmt_tokens(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def _fmt_bytes(n: int) -> str:
    if n >= 1_048_576:
        return f"{n / 1_048_576:.1f}MB"
    if n >= 1_024:
        return f"{n / 1_024:.1f}KB"
    return f"{n}B"


def _fmt_target(target: str, category: str, full_path: bool) -> str:
    if category in {"test_log", "bash_output"}:
        return target
    if "/" in target or "\\" in target:
        return mask_path(target, full_path=full_path)
    return target


def _shorten_preserve_tail(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    if "/" in text:
        parts = text.split("/")
        tail = "/".join(parts[-2:]) if len(parts) >= 2 else parts[-1]
        if len(tail) + 2 <= max_len:
            return f"…/{tail}"
        return "…" + tail[-(max_len - 1) :]
    return text[: max_len - 1] + "…"


def _category_badge(cat: str, force_color: Optional[bool]) -> str:
    labels = {
        "lockfile": ("LOCKFILE", Colors.BRIGHT_RED),
        "sourcemap": ("SRC-MAP ", Colors.BRIGHT_RED),
        "minified": ("MINIFIED", Colors.RED),
        "test_log": ("TEST-LOG", Colors.BRIGHT_YELLOW),
        "bash_output": ("BASH-LOG", Colors.YELLOW),
        "grep_flood": ("GREP-FLD", Colors.YELLOW),
        "large_file": ("BIG-FILE", Colors.MAGENTA),
        "large_asset": ("BIG-DATA", Colors.MAGENTA),
        "bloat_dir": ("BLOATDIR", Colors.BRIGHT_RED),
    }
    text, color = labels.get(cat, (cat.upper()[:8].ljust(8), Colors.CYAN))
    return paint(f"[{text}]", Colors.BOLD, color, force_color=force_color)


def render_autopsy_report(
    agg: AggregateAutopsy,
    mode_label: str,
    full_path: bool = False,
    patch_report: Optional[PatchReport] = None,
    demo_hook_preview: Optional[Dict[str, Any]] = None,
    force_color: Optional[bool] = None,
) -> str:
    """Render high-impact Unicode Box ANSI report using core.ansi_ui."""
    c_bold = lambda s: paint(s, Colors.BOLD, force_color=force_color)
    c_dim = lambda s: paint(s, Colors.DIM, force_color=force_color)
    c_red = lambda s: paint(s, Colors.BOLD, Colors.BRIGHT_RED, force_color=force_color)
    c_green = lambda s: paint(s, Colors.BOLD, Colors.BRIGHT_GREEN, force_color=force_color)
    c_yellow = lambda s: paint(s, Colors.BOLD, Colors.BRIGHT_YELLOW, force_color=force_color)
    c_cyan = lambda s: paint(s, Colors.BOLD, Colors.BRIGHT_CYAN, force_color=force_color)

    # Section 1: Bill & Waste Overview
    waste_pct = agg.waste_ratio * 100.0
    bar_color = Colors.BRIGHT_RED if waste_pct >= 40.0 else (Colors.BRIGHT_YELLOW if waste_pct >= 20.0 else Colors.BRIGHT_GREEN)
    bar = paint(progress_bar(agg.waste_ratio, width=28), bar_color, force_color=force_color)
    waste_headline = (
        f"WASTE RATIO  {bar}  "
        + paint(f"{waste_pct:5.1f}%", Colors.BOLD, bar_color, force_color=force_color)
        + f"  (${agg.waste_cost_usd:.2f} / ${agg.total_cost_usd:.2f})"
    )

    sec_overview = [
        format_kv_row(
            ("Sessions", c_cyan(str(agg.sessions_analyzed))),
            ("Total Turns", c_bold(str(agg.total_turns))),
            col_split=36,
        ),
        format_kv_row(
            ("Total Bill", c_bold(f"${agg.total_cost_usd:.2f}")),
            ("Avoidable Waste", c_red(f"${agg.waste_cost_usd:.2f}")),
            col_split=36,
        ),
        format_kv_row(
            ("Total Tokens", c_bold(_fmt_tokens(agg.total_tokens))),
            (
                "Cache Cliffs / Compacts",
                f"{c_yellow(str(agg.cache_collapse_count))} / {c_yellow(str(agg.compaction_count))}",
            ),
            col_split=36,
        ),
        "",
        waste_headline,
    ]

    # Section 2: Top Context Vampires
    sec_vampires: List[str] = [c_bold("TOP CONTEXT VAMPIRES  (Snowball Compound Attribution)")]
    if not agg.top_vampires:
        sec_vampires.append(c_green("  Clean session — no major context-snowball vampires detected."))
    else:
        for idx, v in enumerate(agg.top_vampires[:6], start=1):
            badge = _category_badge(v.category, force_color)
            disp = _shorten_preserve_tail(_fmt_target(v.target, v.category, full_path=full_path), 48)
            cost_s = c_red(f"${v.snowball_cost_usd:.2f}".rjust(7))
            detail = (
                f"{_fmt_bytes(v.payload_bytes)} ×{v.occurrences} -> "
                f"{_fmt_tokens(v.snowball_tokens)} tok ({v.total_replays} replays)"
            )
            sec_vampires.append(f"#{idx} {badge} {disp:<48} {cost_s}")
            sec_vampires.append(f"   {c_dim(detail)}")

    # Section 3: Cache Collapse & Compaction Cliffs
    sec_cliffs: List[str] = [c_bold("CACHE COLLAPSE & COMPACTION TIMELINE")]
    if not agg.cache_collapses and not agg.compactions:
        sec_cliffs.append(c_green("  Stable prompt cache — 0 collapses (>50% drop), 0 compaction resets."))
    else:
        for ev in agg.cache_collapses[:4]:
            sec_cliffs.append(
                f"{c_red('▼ CACHE MISS')} Turn #{ev.turn_index + 1}: "
                f"{_fmt_tokens(ev.prev_cache_read)} -> {_fmt_tokens(ev.curr_cache_read)} "
                f"(-{ev.drop_ratio * 100:.0f}%)  +{c_yellow(f'${ev.extra_cost_usd:.2f}')} spike"
            )
        for cm in agg.compactions[:4]:
            sec_cliffs.append(
                f"{c_yellow('⟲ COMPACTION')} Turn #{cm.turn_index + 1}: "
                f"{_fmt_tokens(cm.prev_context_tokens)} -> {_fmt_tokens(cm.curr_context_tokens)} "
                f"(context amnesia reset)"
            )

    # Section 4: Auto-Heal & Projected Monthly Savings
    sec_heal: List[str] = [
        c_bold("AUTO-HEAL & PROJECTED SAVINGS"),
        f"Est. Monthly Savings:  {c_green(f'${agg.projected_monthly_savings_usd:,.2f}/mo')}  "
        + c_dim(f"({agg.projection_basis})"),
    ]

    if patch_report is not None:
        for plan in patch_report.plans:
            fname = Path(plan.file_path).name
            if plan.written:
                sec_heal.append(
                    f"  {c_green('✓ PATCHED')} {fname}: appended {len(plan.added_rules)} rules "
                    f"(preserved {plan.existing_rule_count} existing)"
                )
            elif plan.added_rules:
                sec_heal.append(
                    f"  {c_yellow('• PENDING')} {fname}: +{len(plan.added_rules)} rules ready (run with --fix)"
                )
            else:
                sec_heal.append(f"  {c_green('✓ CLEAN')}   {fname}: all detected bloat patterns already ignored")

    if demo_hook_preview is not None:
        sec_heal.append("")
        sec_heal.append(c_bold("LIVE PRETOOLUSE READ-GUARD PREVIEW (Exit 2 -> AST Skeleton)"))
        sec_heal.append(
            f"  Blocked full Read of {c_cyan(demo_hook_preview['file_name'])} "
            f"({_fmt_bytes(demo_hook_preview['size_bytes'])}, ~{_fmt_tokens(demo_hook_preview['estimated_tokens'])} tok)"
        )
        for line in demo_hook_preview.get("skeleton_preview", [])[:5]:
            sec_heal.append(f"  {c_dim(line)}")
        sec_heal.append(f"  {c_green('→ Agent re-issues Read(offset=..., limit=...) saving ~94% tokens')}")
    else:
        sec_heal.append(
            f"  Next: {c_cyan('python3 skills/token-autopsy/scripts/autopsy_cli.py --path . --fix')}"
        )

    title = paint("🩸 HARDFENCE // TOKEN AUTOPSY", Colors.BOLD, Colors.BRIGHT_RED, force_color=force_color)
    subtitle = paint(mode_label, Colors.BOLD, Colors.BRIGHT_CYAN, force_color=force_color)
    return render_box(
        title=title,
        subtitle=subtitle,
        sections=[sec_overview, sec_vampires, sec_cliffs, sec_heal],
        width=82,
    )


def render_entropy_report(
    report: WorkspaceEntropyReport,
    patch_report: Optional[PatchReport] = None,
    full_path: bool = False,
    force_color: Optional[bool] = None,
) -> str:
    """Render fallback static workspace entropy scan report."""
    c_bold = lambda s: paint(s, Colors.BOLD, force_color=force_color)
    c_dim = lambda s: paint(s, Colors.DIM, force_color=force_color)
    c_red = lambda s: paint(s, Colors.BOLD, Colors.BRIGHT_RED, force_color=force_color)
    c_green = lambda s: paint(s, Colors.BOLD, Colors.BRIGHT_GREEN, force_color=force_color)
    c_yellow = lambda s: paint(s, Colors.BOLD, Colors.BRIGHT_YELLOW, force_color=force_color)
    c_cyan = lambda s: paint(s, Colors.BOLD, Colors.BRIGHT_CYAN, force_color=force_color)

    unignored = [f for f in report.findings if not f.ignored]
    total_found = len(report.findings)
    risk_ratio = (len(unignored) / float(total_found)) if total_found > 0 else 0.0
    bar_color = Colors.BRIGHT_RED if risk_ratio >= 0.5 else (Colors.BRIGHT_YELLOW if risk_ratio > 0 else Colors.BRIGHT_GREEN)

    # Estimated snowball exposure if an agent hits unignored assets across a 20-turn session (Sonnet cache-read)
    est_single_disaster_usd = (report.total_unignored_tokens / 1_000_000.0) * (3.75 + 15 * 0.30)

    sec_head = [
        f"Workspace:   {c_cyan(mask_path(report.root_path, full_path=full_path))}",
        format_kv_row(
            (".claudeignore", c_green("PRESENT") if report.has_claudeignore else c_red("MISSING")),
            (".cursorignore", c_green("PRESENT") if report.has_cursorignore else c_red("MISSING")),
            col_split=36,
        ),
        format_kv_row(
            ("Unignored Hazards", c_red(str(len(unignored))) if unignored else c_green("0")),
            ("Exposed Volume", c_yellow(f"{_fmt_bytes(report.total_unignored_bytes)} (~{_fmt_tokens(report.total_unignored_tokens)} tok)")),
            col_split=36,
        ),
        "",
        f"EXPOSURE     {paint(progress_bar(risk_ratio, width=28), bar_color, force_color=force_color)}  "
        f"{risk_ratio * 100:5.1f}% unguarded  (est. ${est_single_disaster_usd:.2f}/incident)",
    ]

    sec_items = [c_bold("UNIGNORED TOKEN HAZARDS (Static Workspace Entropy Fallback)")]
    if not unignored:
        sec_items.append(c_green("  All detected lockfiles, bundles, maps, and bloat dirs are ignored."))
    else:
        for idx, item in enumerate(unignored[:8], start=1):
            badge = _category_badge(item.category, force_color)
            disp = _shorten_preserve_tail(mask_path(item.path, full_path=full_path), 40)
            sec_items.append(
                f"#{idx} {badge} {disp:<40} {c_yellow(_fmt_bytes(item.size_bytes)):>8}  "
                f"~{_fmt_tokens(item.estimated_tokens)} tok"
            )

    sec_fix = [c_bold("AUTO-HEAL IGNORE PATCH")]
    if patch_report is not None:
        for plan in patch_report.plans:
            fname = Path(plan.file_path).name
            if plan.written:
                sec_fix.append(f"  {c_green('✓ PATCHED')} {fname}: +{len(plan.added_rules)} rules written losslessly")
            elif plan.added_rules:
                sec_fix.append(f"  {c_yellow('• DRY-RUN')} {fname}: +{len(plan.added_rules)} rules ready -> pass --fix")
            else:
                sec_fix.append(f"  {c_green('✓ CLEAN')}   {fname}: no new rules needed")
    else:
        sec_fix.append(f"  Run with {c_cyan('--fix')} to losslessly patch .claudeignore & .cursorignore.")

    title = paint("🩸 HARDFENCE // TOKEN AUTOPSY", Colors.BOLD, Colors.BRIGHT_RED, force_color=force_color)
    subtitle = paint("ENTROPY FALLBACK", Colors.BOLD, Colors.BRIGHT_YELLOW, force_color=force_color)
    return render_box(
        title=title,
        subtitle=subtitle,
        sections=[sec_head, sec_items, sec_fix],
        width=82,
    )


def _build_demo_hook_preview() -> Optional[Dict[str, Any]]:
    if not FIXTURE_LARGE_PY.is_file():
        return None
    payload = {
        "tool_name": "Read",
        "tool_input": {"file_path": str(FIXTURE_LARGE_PY)},
    }
    blocked, reason, details = evaluate_read_request(payload)
    if not blocked:
        return None
    skeleton_lines = [
        ln.rstrip()
        for ln in reason.splitlines()
        if ln.startswith("  class ") or ln.startswith("  def ") or ln.startswith("  async def ") or ln.startswith("    def ")
    ]
    top_level = [ln.strip() for ln in skeleton_lines if not ln.startswith("    ")]
    preview = [ln for ln in top_level if "Engine" in ln or "Ledger" in ln or "Orchestrator" in ln or "Money" in ln or "async def" in ln]
    if len(preview) < 4:
        preview = [ln.strip() for ln in skeleton_lines[:5]]
    return {
        "blocked": True,
        "exit_code": 2,
        "file_name": FIXTURE_LARGE_PY.name,
        "size_bytes": details.get("size_bytes", 0),
        "estimated_tokens": details.get("estimated_tokens", 0),
        "symbol_count": details.get("symbol_count", 0),
        "skeleton_preview": preview[:5],
    }


def _to_json_dict(obj: Any) -> Any:
    if dataclasses.is_dataclass(obj):
        return {k: _to_json_dict(v) for k, v in dataclasses.asdict(obj).items()}
    if isinstance(obj, list):
        return [_to_json_dict(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _to_json_dict(v) for k, v in obj.items()}
    return obj


def _mask_autopsy_json(data: Dict[str, Any], full_path: bool) -> Dict[str, Any]:
    if full_path:
        return data
    for v in data.get("top_vampires", []):
        if isinstance(v, dict) and isinstance(v.get("target"), str):
            v["target"] = _fmt_target(v["target"], str(v.get("category", "")), full_path=False)
    for s in data.get("sessions", []):
        if isinstance(s, dict):
            if isinstance(s.get("source_path"), str):
                s["source_path"] = mask_path(s["source_path"], full_path=False)
            for v in s.get("vampires", []):
                if isinstance(v, dict) and isinstance(v.get("target"), str):
                    v["target"] = _fmt_target(v["target"], str(v.get("category", "")), full_path=False)
    return data


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="token-autopsy",
        description="Deterministic AI coding session bill autopsy, snowball attribution & read-guard.",
    )
    parser.add_argument("--days", type=int, default=7, help="Lookback window in days for local session logs (default: 7)")
    parser.add_argument("--path", type=str, default=None, help="Explicit .jsonl log file, log dir, or workspace dir")
    parser.add_argument("--demo", action="store_true", help="Run instant 10s demo on bundled bleeding_session.jsonl")
    parser.add_argument("--fix", action="store_true", help="Losslessly patch .claudeignore & .cursorignore in target workspace")
    parser.add_argument("--full-path", action="store_true", help="Show full unmasked file paths (masked by default)")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Output structured JSON report")
    parser.add_argument("--hook", action="store_true", help="Run as PreToolUse Read-Guard hook reading JSON from stdin")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI color sequences")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.hook:
        return run_hook(as_json=args.as_json)

    force_color: Optional[bool] = False if args.no_color else None

    # Mode 1: Instant Demo
    if args.demo:
        if not FIXTURE_SESSION.is_file():
            sys.stderr.write(f"Demo fixture missing: {FIXTURE_SESSION}\n")
            return 1
        session = parse_jsonl_session(FIXTURE_SESSION)
        agg = analyze_sessions([session], days=1, is_single_session_demo=True)
        hook_preview = _build_demo_hook_preview()
        if args.as_json:
            payload = {
                "mode": "demo",
                "autopsy": _mask_autopsy_json(_to_json_dict(agg), full_path=args.full_path),
                "read_guard_preview": hook_preview,
            }
            sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        else:
            out = render_autopsy_report(
                agg,
                mode_label=f"DEMO · {agg.total_turns} TURNS",
                full_path=args.full_path,
                demo_hook_preview=hook_preview,
                force_color=force_color,
            )
            sys.stdout.write(out + "\n")
        return 0

    # Mode 2: Explicit --path (JSONL file OR directory)
    sessions: List[SessionRecord] = []
    workspace_root: Optional[Path] = None
    mode_label = f"{args.days}D AUDIT"

    if args.path:
        target = Path(args.path).expanduser().resolve()
        if target.is_file():
            sessions = [parse_jsonl_session(target)]
            mode_label = "FILE AUTOPSY"
            workspace_root = target.parent
        elif target.is_dir():
            # Collect any direct or nested .jsonl session logs if this looks like a log directory
            found_jsonl = sorted(target.rglob("*.jsonl"))[:100]
            parsed_logs = [s for s in (parse_jsonl_session(p) for p in found_jsonl) if s.turns]
            workspace_root = target
            if parsed_logs:
                sessions = parsed_logs
                mode_label = f"DIR LOGS ({len(sessions)})"
        else:
            sys.stderr.write(f"Path not found: {args.path}\n")
            return 1
    else:
        sessions = discover_sessions(days=args.days)
        workspace_root = Path.cwd().resolve()

    # Optional --fix or dry-run ignore scan on workspace_root
    patch_report: Optional[PatchReport] = None
    if workspace_root is not None and workspace_root.is_dir():
        if args.fix or not sessions:
            patch_report = patch_ignore_files(workspace_root, dry_run=not args.fix)

    # If session logs exist, run full snowball autopsy
    if sessions:
        agg = analyze_sessions(sessions, days=args.days, is_single_session_demo=False)
        if args.as_json:
            payload: Dict[str, Any] = {
                "mode": "session_autopsy",
                "autopsy": _mask_autopsy_json(_to_json_dict(agg), full_path=args.full_path),
            }
            if patch_report is not None:
                payload["ignore_patch"] = _to_json_dict(patch_report)
            sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        else:
            out = render_autopsy_report(
                agg,
                mode_label=mode_label,
                full_path=args.full_path,
                patch_report=patch_report,
                force_color=force_color,
            )
            sys.stdout.write(out + "\n")
        return 0

    # Mode 3: No local logs found -> Static Workspace Entropy Fallback
    fallback_root = workspace_root or Path.cwd().resolve()
    entropy = analyze_workspace_entropy(fallback_root)
    if args.as_json:
        ent_dict = _to_json_dict(entropy)
        if not args.full_path:
            ent_dict["root_path"] = mask_path(ent_dict["root_path"], full_path=False)
        payload = {
            "mode": "workspace_entropy",
            "entropy": ent_dict,
            "ignore_patch": _to_json_dict(patch_report) if patch_report else None,
        }
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    else:
        out = render_entropy_report(
            entropy,
            patch_report=patch_report,
            full_path=args.full_path,
            force_color=force_color,
        )
        sys.stdout.write(out + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
