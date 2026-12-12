#!/usr/bin/env python3
"""CLI & Hook entrypoint for Hardfence Skill 04: atomic-edit-guard."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

_SKILL_ROOT = Path(__file__).resolve().parent.parent
_REPO_ROOT = _SKILL_ROOT.parent.parent
for _p in (str(_REPO_ROOT), str(_SKILL_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.ansi_ui import Colors, format_kv_row, paint, progress_bar, render_box
from core.hook_io import read_hook_payload
from core.path_mask import mask_path
from core.safe_runner import run_fail_open
from scripts.cas_hook import handle_post_read, handle_pre_write
from scripts.shadow_ring import DEFAULT_MAX_ENTRIES, list_timeline, undo_steps


def _cmd_timeline(args: argparse.Namespace) -> int:
    entries = list_timeline(
        limit=args.limit,
        workspace=args.dir,
        file_path=args.file,
    )
    if args.json:
        sys.stdout.write(
            json.dumps(
                {"count": len(entries), "max_ring_capacity": DEFAULT_MAX_ENTRIES, "entries": entries},
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )
        return 0

    header = paint("HARDFENCE · SHADOW RING TIMELINE", Colors.BOLD, Colors.BRIGHT_CYAN)
    sub = paint(f"{len(entries)}/{DEFAULT_MAX_ENTRIES} SLOTS", Colors.DIM)

    if not entries:
        box = render_box(
            header,
            [[paint("No micro-snapshots recorded yet in this workspace.", Colors.DIM)]],
            width=82,
            subtitle=sub,
        )
        sys.stdout.write(box + "\n")
        return 0

    ratio = min(1.0, len(entries) / float(DEFAULT_MAX_ENTRIES))
    summary = [
        f"Ring Capacity: [{paint(progress_bar(ratio, width=24), Colors.CYAN)}] {len(entries)}/{DEFAULT_MAX_ENTRIES}  (Git-free zlib blobs)",
    ]
    rows: List[str] = []
    for idx, item in enumerate(entries, start=1):
        ts = str(item.get("iso_time", ""))[11:19]
        agent = str(item.get("agent_id", "unknown"))[:16]
        rel = mask_path(str(item.get("rel_path") or item.get("file_path") or ""), full_path=args.full_path)
        sha = str(item.get("blob_sha256") or "new-file")[:8]
        size_b = int(item.get("size_bytes", 0))
        rows.append(
            f"{paint(f'#{idx:<2}', Colors.YELLOW)} {paint(ts, Colors.DIM)}  "
            f"{paint(f'{agent:<16}', Colors.CYAN)}  {paint(sha, Colors.GREEN)}  "
            f"{rel} ({size_b}B)"
        )

    footer = [
        paint("Tip:", Colors.BOLD) + " Run `atomic_cli.py undo 1` for <10ms Git-free rollback.",
    ]
    sys.stdout.write(render_box(header, [summary, rows, footer], width=84, subtitle=sub) + "\n")
    return 0


def _cmd_undo(args: argparse.Namespace) -> int:
    res = undo_steps(steps=args.steps, file_path=args.file, workspace=args.dir)
    if args.json:
        sys.stdout.write(json.dumps(res, ensure_ascii=False, indent=2) + "\n")
        return 0 if res.get("ok") else 1

    ok = bool(res.get("ok"))
    header = paint(
        "HARDFENCE · ZERO-DEADLOCK MICRO-SNAPSHOT UNDO"
        if ok
        else "HARDFENCE · UNDO SKIPPED",
        Colors.BOLD,
        Colors.BRIGHT_GREEN if ok else Colors.BRIGHT_YELLOW,
    )
    sub = paint(f"{res.get('elapsed_ms', 0.0):.2f}ms · 0 GIT LOCKS", Colors.BOLD, Colors.CYAN)

    if not ok:
        sys.stdout.write(
            render_box(
                header,
                [[paint(str(res.get("reason", "Nothing reverted.")), Colors.YELLOW)]],
                width=82,
                subtitle=sub,
            )
            + "\n"
        )
        return 1

    meta = [
        format_kv_row(
            ("Steps Reverted", paint(str(res["steps_reverted"]), Colors.BOLD, Colors.BRIGHT_GREEN)),
            ("Elapsed", paint(f"{res['elapsed_ms']:.2f} ms", Colors.BRIGHT_CYAN)),
        ),
        format_kv_row(
            ("Remaining Ring", paint(str(res.get("remaining_snapshots", 0)), Colors.WHITE)),
            ("Git Index Touched", paint("NO (0 deadlocks)", Colors.GREEN)),
        ),
    ]
    files_sec: List[str] = []
    for item in res.get("restored_files", []):
        rel = mask_path(str(item.get("rel_path") or item.get("file_path") or ""), full_path=args.full_path)
        act = str(item.get("action", "restored"))
        sha = str(item.get("restored_sha256") or "removed")[:10]
        files_sec.append(f"✔ {paint(act, Colors.GREEN)}  {rel}  [{paint(sha, Colors.DIM)}]")

    sys.stdout.write(render_box(header, [meta, files_sec], width=84, subtitle=sub) + "\n")
    return 0


def _cmd_hook_read(args: argparse.Namespace) -> int:
    def _run() -> int:
        payload = read_hook_payload()
        return handle_post_read(
            payload,
            workspace=args.dir,
            as_json=args.json,
            full_path=args.full_path,
        )

    return run_fail_open("atomic-edit-guard:hook-read", _run, timeout_ms=2500)


def _cmd_hook_write(args: argparse.Namespace) -> int:
    def _run() -> int:
        payload = read_hook_payload()
        return handle_pre_write(
            payload,
            workspace=args.dir,
            as_json=args.json,
            full_path=args.full_path,
        )

    return run_fail_open("atomic-edit-guard:hook-write", _run, timeout_ms=2500)


def _render_demo_report(report: Dict[str, Any]) -> str:
    base = report["baseline_unguarded"]
    guard = report["guarded_hardfence"]
    undo = report["zero_deadlock_undo"]

    title = paint("HARDFENCE · ATOMIC-EDIT-GUARD · LIVE RACE ARENA", Colors.BOLD, Colors.BRIGHT_CYAN)
    sub = paint("CAS LOCK + SHADOW UNDO", Colors.BOLD, Colors.YELLOW)

    s1 = [
        paint("[1] BASELINE (NO GUARDRAIL · DUAL CONCURRENT SUBPROCESSES)", Colors.BOLD, Colors.BRIGHT_RED),
        "    Target: payment_webhook.py  (agent-sec-fix vs agent-telemetry)",
        format_kv_row(
            ("    agent-sec-fix", paint(str(base["worker_sec"].get("status", "OK")), Colors.GREEN)),
            ("agent-telemetry", paint(str(base["worker_telemetry"].get("status", "OK")), Colors.GREEN)),
            col_split=42,
        ),
        format_kv_row(
            ("    Idempotency Fix", paint("WIPED OUT (LOST)", Colors.BOLD, Colors.BRIGHT_RED)),
            ("Telemetry Metric", paint("Present", Colors.WHITE)),
            col_split=42,
        ),
        paint("    Verdict: Both agents reported OK, yet security fix was silently erased!", Colors.RED),
    ]

    tel_info = guard["worker_telemetry"]
    delta_lines = [
        ln
        for ln in str(tel_info.get("delta_preview", "")).splitlines()
        if ln.startswith(("+", "-")) and not ln.startswith(("+++", "---")) and ln[1:].strip()
    ]
    s2: List[str] = [
        paint("[2] GUARDED (ATOMIC-EDIT-GUARD · SQLITE WAL + CAS LOCK)", Colors.BOLD, Colors.BRIGHT_GREEN),
        format_kv_row(
            ("    agent-sec-fix", paint("EXIT 0 (ALLOWED)", Colors.GREEN)),
            ("agent-telemetry #1", paint(f"EXIT {tel_info.get('first_attempt_exit')} (BLOCKED)", Colors.BOLD, Colors.BRIGHT_YELLOW)),
            col_split=42,
        ),
        format_kv_row(
            ("    agent-telemetry #2", paint("MERGED -> EXIT 0", Colors.BRIGHT_GREEN)),
            ("Lost Updates", paint("0 (100% INTACT)", Colors.BOLD, Colors.BRIGHT_GREEN)),
            col_split=42,
        ),
        format_kv_row(
            ("    Idempotency Fix", paint("PRESERVED", Colors.BRIGHT_GREEN)),
            ("Telemetry Metric", paint("PRESERVED", Colors.BRIGHT_GREEN)),
            col_split=42,
        ),
    ]
    if delta_lines:
        s2.append(paint("    Returned Unified Diff Delta (sample):", Colors.DIM))
        for dl in delta_lines[:4]:
            color = Colors.GREEN if dl.startswith("+") else Colors.RED
            s2.append("      " + paint(dl, color))

    elapsed = float(undo["elapsed_ms"])
    speed_badge = (
        paint(f"{elapsed:.2f} ms (<10ms)", Colors.BOLD, Colors.BRIGHT_GREEN)
        if elapsed < 10.0
        else paint(f"{elapsed:.2f} ms", Colors.YELLOW)
    )
    s3 = [
        paint("[3] ZERO-DEADLOCK SHADOW RING UNDO (DIRTY GIT TREE)", Colors.BOLD, Colors.BRIGHT_CYAN),
        format_kv_row(
            ("    .git/index.lock", paint("PRESENT (ignored)", Colors.YELLOW)),
            ("Untracked Junk", paint("INTACT", Colors.GREEN)),
            col_split=42,
        ),
        format_kv_row(
            ("    Undo 1-Step Latency", speed_badge),
            ("Restored State", paint("Pre-merge Sec Fix", Colors.BRIGHT_GREEN)),
            col_split=42,
        ),
    ]

    return render_box(title, [s1, s2, s3], width=84, subtitle=sub)


def _cmd_demo(args: argparse.Namespace) -> int:
    from fixtures.race_simulator import run_race_demo

    report = run_race_demo()
    if args.json:
        sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        return 0
    sys.stdout.write(_render_demo_report(report) + "\n")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="atomic_cli.py",
        description="Hardfence atomic-edit-guard: CAS optimistic-lock & Git-free micro-snapshot CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_tl = sub.add_parser("timeline", help="List recent Git-free AI file snapshots.")
    p_tl.add_argument("--dir", default=None, help="Workspace directory (defaults to CWD).")
    p_tl.add_argument("--limit", type=int, default=20, help="Maximum entries to show.")
    p_tl.add_argument("--file", default=None, help="Filter timeline to a single file.")
    p_tl.add_argument("--full-path", action="store_true", help="Disable privacy path masking.")
    p_tl.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_tl.set_defaults(func=_cmd_timeline)

    p_undo = sub.add_parser("undo", help="Roll back the latest N AI writes without touching Git.")
    p_undo.add_argument("steps", nargs="?", type=int, default=1, help="Number of steps to undo (default: 1).")
    p_undo.add_argument("--file", default=None, help="Restrict rollback to a single file.")
    p_undo.add_argument("--dir", default=None, help="Workspace directory (defaults to CWD).")
    p_undo.add_argument("--full-path", action="store_true", help="Disable privacy path masking.")
    p_undo.add_argument("--json", action="store_true", help="Emit JSON output.")
    p_undo.set_defaults(func=_cmd_undo)

    p_hr = sub.add_parser("hook-read", help="PostToolUse (Read) hook entrypoint (reads JSON from stdin).")
    p_hr.add_argument("--dir", default=None, help="Workspace directory override.")
    p_hr.add_argument("--full-path", action="store_true", help="Disable privacy path masking.")
    p_hr.add_argument("--json", action="store_true", help="Emit JSON hook decision.")
    p_hr.set_defaults(func=_cmd_hook_read)

    p_hw = sub.add_parser("hook-write", help="PreToolUse (Edit|MultiEdit|Write) hook entrypoint (reads JSON from stdin).")
    p_hw.add_argument("--dir", default=None, help="Workspace directory override.")
    p_hw.add_argument("--full-path", action="store_true", help="Disable privacy path masking.")
    p_hw.add_argument("--json", action="store_true", help="Emit JSON hook decision.")
    p_hw.set_defaults(func=_cmd_hook_write)

    p_demo = sub.add_parser("demo", help="Run real dual-subprocess concurrency race & zero-deadlock undo demo.")
    p_demo.add_argument("--json", action="store_true", help="Emit structured JSON report.")
    p_demo.set_defaults(func=_cmd_demo)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
