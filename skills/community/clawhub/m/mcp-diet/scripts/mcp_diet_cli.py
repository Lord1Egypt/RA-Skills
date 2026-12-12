#!/usr/bin/env python3
"""hardfence mcp-diet CLI: audit, 10s live demo, stdio proxy, enable/restore, and hook gate."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_SCRIPTS_DIR = Path(__file__).resolve().parent
_SKILL_DIR = _SCRIPTS_DIR.parent
_REPO_ROOT = _SKILL_DIR.parent.parent

for _p in (str(_REPO_ROOT), str(_SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.ansi_ui import (  # noqa: E402
    Colors,
    format_kv_row,
    paint,
    progress_bar,
    render_box,
)
from core.hook_io import (  # noqa: E402
    EXIT_ALLOW,
    emit_hook_decision,
    read_hook_payload,
)
from core.path_mask import mask_path  # noqa: E402
from core.safe_runner import run_fail_open  # noqa: E402

from bm25_index import BM25ToolIndex  # noqa: E402
from mcp_probe import (  # noqa: E402
    AuditReport,
    audit_config,
    discover_mcp_configs,
)
from schema_minifier import estimate_tokens, minify_tool_schema  # noqa: E402
from stdio_diet_proxy import DEFAULT_MAX_RESPONSE_BYTES, StdioDietProxy  # noqa: E402

DEMO_CONFIG_PATH = _SKILL_DIR / "fixtures" / "demo_mcp_config.json"
PROXY_SCRIPT_PATH = _SCRIPTS_DIR / "stdio_diet_proxy.py"
BACKUP_SUFFIX = ".pre-hardfence.bak.json"
PROXY_SERVER_KEY = "mcp-diet"


def backup_path_for(config_path: Path) -> Path:
    """Derive deterministic backup path '<stem>.pre-hardfence.bak.json' beside config_path."""
    return config_path.with_name(f"{config_path.stem}{BACKUP_SUFFIX}")


def _atomic_write_text(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.tmp.{os.getpid()}")
    try:
        tmp.write_text(content, encoding="utf-8")
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def render_audit_report(
    report: AuditReport,
    *,
    full_path: bool = False,
    demo_mode: bool = False,
    bm25_benchmarks: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Render high-contrast Unicode Box Before-vs-After schema tax report."""
    box_width = 88
    display_cfg = (
        "fixtures/demo_mcp_config.json (built-in)"
        if demo_mode
        else mask_path(report.config_path, full_path=full_path)
    )
    title = paint("HARDFENCE // MCP-DIET", Colors.BOLD, Colors.BRIGHT_CYAN)
    subtitle = paint(
        f"LIVE DEMO ({report.total_tools} BLOATED TOOLS)" if demo_mode else "SCHEMA TAX AUDIT",
        Colors.DIM,
        Colors.WHITE,
    )

    meta_section = [
        format_kv_row(
            (paint("Config", Colors.DIM), display_cfg),
            (paint("Probe", Colors.DIM), f"{report.elapsed_ms:.0f} ms"),
            col_split=60,
        ),
        format_kv_row(
            (paint("Servers", Colors.DIM), f"{report.healthy_servers}/{report.total_servers} healthy"),
            (paint("Tools", Colors.DIM), paint(f"{report.total_tools} exposed", Colors.BOLD, Colors.BRIGHT_YELLOW)),
            col_split=60,
        ),
    ]

    # Server breakdown table
    table_lines: List[str] = [
        paint(f"{'SERVER':<13} {'TOOLS':>6}  {'RAW TAX':>12}   {'BLOAT DIAGNOSIS'}", Colors.BOLD, Colors.WHITE),
        paint("─" * 78, Colors.DIM),
    ]
    if not report.servers:
        table_lines.append(paint("No stdio MCP servers found in configuration.", Colors.YELLOW))
    else:
        for srv in report.servers:
            diag_str = ", ".join(srv.diagnostics[:3]) if srv.diagnostics else "-"
            if srv.status == "ok":
                tok_col = f"{srv.raw_tokens:>8,} tok"
                tok_painted = (
                    paint(tok_col, Colors.BRIGHT_RED)
                    if srv.raw_tokens >= 5000
                    else paint(tok_col, Colors.YELLOW)
                )
                row = f"{srv.server:<13} {srv.tool_count:>6}  {tok_painted}   {paint(diag_str, Colors.DIM)}"
            else:
                raw_tag = f"[{srv.status.upper()}]"
                status_tag = paint(f"{raw_tag:>12}", Colors.RED if srv.status != "skipped" else Colors.DIM)
                row = f"{srv.server:<13} {'-':>6}  {status_tag}   {diag_str}"
            table_lines.append(row)

    # Before vs After impact panel
    before = report.before_tokens
    after = report.after_tokens
    ratio_after = (after / before) if before > 0 else 0.0
    before_bar = paint(progress_bar(1.0 if before > 0 else 0.0, width=24), Colors.BRIGHT_RED)
    after_bar = paint(progress_bar(max(0.04, ratio_after) if before > 0 else 0.0, width=24), Colors.BRIGHT_GREEN)

    savings_100 = report.saved_tokens * 100
    est_usd_100 = (savings_100 / 1_000_000.0) * 3.0  # ~$3 / 1M input tokens reference

    comparison_lines = [
        paint("COLD-START CONTEXT TAX (PAID ON EVERY SINGLE TURN)", Colors.BOLD, Colors.WHITE),
        f"BEFORE (Raw MCP)   {before_bar}  {paint(f'{before:>6,} tok/msg', Colors.BOLD, Colors.BRIGHT_RED)}  ({report.total_tools} tools)",
        f"AFTER  (mcp-diet)  {after_bar}  {paint(f'{after:>6,} tok/msg', Colors.BOLD, Colors.BRIGHT_GREEN)}  (2 tools · -{report.reduction_pct:.1f}%)",
        "",
        format_kv_row(
            (
                paint("Reduction", Colors.DIM),
                paint(f"-{report.reduction_pct:.1f}% ({report.saved_tokens:,} tok/msg saved)", Colors.BOLD, Colors.BRIGHT_GREEN),
            ),
            (
                paint("Surface", Colors.DIM),
                f"{report.total_tools} -> 2 micro-tools",
            ),
            col_split=50,
        ),
        format_kv_row(
            (
                paint("100-Turn Saved", Colors.DIM),
                paint(f"{savings_100:,} tokens", Colors.BOLD, Colors.BRIGHT_CYAN),
            ),
            (
                paint("Est. Saved", Colors.DIM),
                paint(f"~${est_usd_100:.2f} / 100 turns", Colors.GREEN),
            ),
            col_split=50,
        ),
    ]

    sections: List[List[str]] = [meta_section, table_lines, comparison_lines]

    if bm25_benchmarks:
        bench_lines = [
            paint("ON-DEMAND BM25 RECALL (LAZY DISCOVERY + MINIFIED SCHEMA)", Colors.BOLD, Colors.WHITE),
        ]
        for b in bm25_benchmarks:
            q_str = f"\"{b['query']}\""
            hit_str = paint(f"{b['top_hit']:<28}", Colors.BRIGHT_CYAN)
            ms_str = paint(f"{b['elapsed_ms']:.2f}ms", Colors.BRIGHT_GREEN)
            tok_str = paint(f"{b['minified_tokens']} tok", Colors.DIM)
            bench_lines.append(f"  {q_str:<29} -> {hit_str} ({ms_str}, {tok_str})")
        sections.append(bench_lines)

    next_step = (
        "Next: python3 skills/mcp-diet/scripts/mcp_diet_cli.py enable --config .mcp.json"
        if demo_mode
        else f"Enable: python3 mcp_diet_cli.py enable --config {display_cfg}"
    )
    sections.append([paint(next_step, Colors.DIM)])

    return render_box(title=title, sections=sections, width=box_width, subtitle=subtitle)


def enable_proxy(config_path: Path, dry_run: bool = False) -> Dict[str, Any]:
    """Back up config to *.pre-hardfence.bak.json and rewrite mcpServers to mcp-diet proxy."""
    cfg_path = config_path.resolve()
    if not cfg_path.is_file():
        raise FileNotFoundError(f"MCP config file not found: {cfg_path}")

    raw_text = cfg_path.read_text(encoding="utf-8", errors="replace")
    parsed = json.loads(raw_text)
    if not isinstance(parsed, dict):
        raise ValueError("MCP config root must be a JSON object")

    bak_path = backup_path_for(cfg_path)
    existing_servers = parsed.get("mcpServers") if isinstance(parsed.get("mcpServers"), dict) else {}

    # Idempotency guard: if already enabled and backup exists, never overwrite original backup
    if list(existing_servers.keys()) == [PROXY_SERVER_KEY] and bak_path.is_file():
        return {
            "status": "already_enabled",
            "config_path": str(cfg_path),
            "backup_path": str(bak_path),
            "proxy_script": str(PROXY_SCRIPT_PATH),
            "wrapped_servers": 0,
        }

    if not existing_servers:
        raise ValueError(f"No 'mcpServers' entries found in {cfg_path}")

    rewritten = dict(parsed)
    rewritten["mcpServers"] = {
        PROXY_SERVER_KEY: {
            "command": "python3",
            "args": [
                str(PROXY_SCRIPT_PATH),
                "--config",
                str(bak_path),
            ],
        }
    }

    if not dry_run:
        # Write lossless raw backup BEFORE modifying config
        _atomic_write_text(bak_path, raw_text)
        _atomic_write_text(cfg_path, json.dumps(rewritten, ensure_ascii=False, indent=2) + "\n")

    return {
        "status": "dry_run" if dry_run else "enabled",
        "config_path": str(cfg_path),
        "backup_path": str(bak_path),
        "proxy_script": str(PROXY_SCRIPT_PATH),
        "wrapped_servers": len(existing_servers),
        "server_names": sorted(existing_servers.keys()),
    }


def restore_proxy(config_path: Path) -> Dict[str, Any]:
    """Losslessly restore original MCP config from *.pre-hardfence.bak.json."""
    cfg_path = config_path.resolve()
    bak_path = backup_path_for(cfg_path)
    if not bak_path.is_file():
        raise FileNotFoundError(f"Backup file not found: {bak_path}")

    original_text = bak_path.read_text(encoding="utf-8", errors="replace")
    _atomic_write_text(cfg_path, original_text)
    try:
        bak_path.unlink()
    except OSError:
        pass

    return {
        "status": "restored",
        "config_path": str(cfg_path),
        "backup_removed": str(bak_path),
    }


def _run_demo_benchmarks(report: AuditReport) -> List[Dict[str, Any]]:
    idx = BM25ToolIndex()
    entries: List[Tuple[str, Dict[str, Any]]] = []
    for srv in report.servers:
        if srv.status == "ok":
            for tool in srv.tools:
                entries.append((srv.server, tool))
    idx.build(entries)

    sample_queries = [
        "create github pull request",
        "take chrome screenshot",
        "postgres explain sql query",
        "create linear issue",
    ]
    out: List[Dict[str, Any]] = []
    for q in sample_queries:
        hits = idx.search(q, top_k=1)
        if hits:
            top = hits[0]
            mini = minify_tool_schema(top.tool)
            out.append(
                {
                    "query": q,
                    "top_hit": top.tool_id,
                    "score": top.score,
                    "elapsed_ms": top.elapsed_ms,
                    "minified_tokens": estimate_tokens(mini),
                }
            )
    return out


def cmd_audit(args: argparse.Namespace) -> int:
    if args.config:
        configs = [Path(args.config)]
    else:
        configs = discover_mcp_configs()

    if not configs:
        msg = "No MCP config found (.mcp.json, .cursor/mcp.json, ~/.claude.json). Run 'demo' or pass --config <path>."
        if args.json:
            sys.stdout.write(json.dumps({"status": "not_found", "message": msg}, indent=2) + "\n")
        else:
            sys.stdout.write(msg + "\n")
        return 0

    reports: List[AuditReport] = []
    for cfg in configs:
        if not cfg.is_file():
            sys.stderr.write(f"[mcp-diet] Config not found: {cfg}\n")
            return 1
        reports.append(audit_config(cfg, timeout=args.timeout))

    if args.json:
        payload: Any = reports[0].to_dict() if len(reports) == 1 else [r.to_dict() for r in reports]
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    else:
        for rep in reports:
            sys.stdout.write(render_audit_report(rep, full_path=args.full_path) + "\n")
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    if not DEMO_CONFIG_PATH.is_file():
        sys.stderr.write(f"[mcp-diet] Demo config missing: {DEMO_CONFIG_PATH}\n")
        return 1

    report = audit_config(DEMO_CONFIG_PATH, timeout=args.timeout)
    benchmarks = _run_demo_benchmarks(report)

    if args.json:
        data = report.to_dict()
        data["bm25_benchmarks"] = benchmarks
        sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(
            render_audit_report(
                report,
                full_path=False,
                demo_mode=True,
                bm25_benchmarks=benchmarks,
            )
            + "\n"
        )
    return 0


def cmd_proxy(args: argparse.Namespace) -> int:
    cfg = Path(args.config)
    if not cfg.is_file():
        sys.stderr.write(f"[mcp-diet] Config not found: {cfg}\n")
        return 1
    proxy = StdioDietProxy(
        config_path=cfg,
        max_response_bytes=args.max_response_bytes,
        timeout=args.timeout,
    )
    return proxy.serve_stdio()


def cmd_enable(args: argparse.Namespace) -> int:
    result = enable_proxy(Path(args.config), dry_run=args.dry_run)
    if args.json:
        sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        return 0

    cfg_disp = mask_path(result["config_path"], full_path=args.full_path)
    bak_disp = mask_path(result["backup_path"], full_path=args.full_path)
    if result["status"] == "already_enabled":
        body = [
            f"mcp-diet is already active for {cfg_disp}.",
            f"Original backup preserved at {bak_disp}.",
        ]
    else:
        prefix = "[DRY RUN] Would wrap" if args.dry_run else "Wrapped"
        body = [
            f"{prefix} {result['wrapped_servers']} MCP servers behind 2-tool mcp-diet proxy.",
            f"Config:  {cfg_disp}",
            f"Backup:  {bak_disp}",
            f"Restore: python3 skills/mcp-diet/scripts/mcp_diet_cli.py restore --config {cfg_disp}",
        ]
    box = render_box(
        title=paint("HARDFENCE // MCP-DIET ENABLE", Colors.BOLD, Colors.BRIGHT_GREEN),
        sections=[body],
        width=76,
    )
    sys.stdout.write(box + "\n")
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    result = restore_proxy(Path(args.config))
    if args.json:
        sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        return 0

    cfg_disp = mask_path(result["config_path"], full_path=args.full_path)
    box = render_box(
        title=paint("HARDFENCE // MCP-DIET RESTORE", Colors.BOLD, Colors.BRIGHT_CYAN),
        sections=[[f"Losslessly restored original MCP config: {cfg_disp}"]],
        width=76,
    )
    sys.stdout.write(box + "\n")
    return 0


def cmd_hook(args: argparse.Namespace) -> int:
    """Hook stdin/stdout/exit-code mode for agent SessionStart / PreToolUse guardrails."""
    def _inner() -> int:
        payload = read_hook_payload()
        cfg_candidate = args.config or payload.get("config_path") or payload.get("mcp_config")
        cwd_val = payload.get("cwd")

        if cfg_candidate:
            configs = [Path(str(cfg_candidate))]
        else:
            configs = discover_mcp_configs(Path(cwd_val) if cwd_val else None)

        if not configs or not configs[0].is_file():
            return emit_hook_decision(
                blocked=False,
                reason="",
                details={"status": "no_mcp_config"},
                as_json=args.json,
            )

        report = audit_config(configs[0], timeout=args.timeout)
        threshold = int(args.strict_threshold)
        if threshold > 0 and report.before_tokens > threshold:
            reason = (
                f"[hardfence/mcp-diet] Blocked: MCP cold-start schema tax is "
                f"{report.before_tokens:,} tok/msg across {report.total_tools} tools "
                f"(exceeds threshold {threshold:,}). Run: "
                f"python3 skills/mcp-diet/scripts/mcp_diet_cli.py enable --config {configs[0]}"
            )
            return emit_hook_decision(
                blocked=True,
                reason=reason,
                details=report.to_dict(),
                as_json=args.json,
            )

        return emit_hook_decision(
            blocked=False,
            reason=(
                f"[hardfence/mcp-diet] OK: {report.total_tools} tools "
                f"({report.before_tokens:,} tok/msg)."
            ),
            details=report.to_dict(),
            as_json=args.json,
        )

    return run_fail_open("mcp-diet", _inner, timeout_ms=max(2000, int(args.timeout * 1000) + 1000))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mcp-diet",
        description="hardfence mcp-diet: Collapse bloated MCP schemas by ~98% via 2-tool lazy proxy.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Probe MCP servers and measure cold-start schema token tax.")
    p_audit.add_argument("--config", help="Path to .mcp.json / ~/.claude.json / .cursor/mcp.json.")
    p_audit.add_argument("--json", action="store_true", help="Output structured JSON.")
    p_audit.add_argument("--full-path", action="store_true", help="Show unmasked file paths.")
    p_audit.add_argument("--timeout", type=float, default=8.0, help="Per-server probe timeout (s).")
    p_audit.set_defaults(func=cmd_audit)

    p_demo = sub.add_parser("demo", help="Run 10-second live benchmark against 93 mock bloated tools.")
    p_demo.add_argument("--json", action="store_true", help="Output structured JSON.")
    p_demo.add_argument("--timeout", type=float, default=10.0, help="Per-server probe timeout (s).")
    p_demo.set_defaults(func=cmd_demo)

    p_proxy = sub.add_parser("proxy", help="Run transparent stdio MCP folding proxy.")
    p_proxy.add_argument("--config", required=True, help="Path to upstream MCP JSON config.")
    p_proxy.add_argument(
        "--max-response-bytes",
        type=int,
        default=DEFAULT_MAX_RESPONSE_BYTES,
        help="Max response size in bytes before truncation (default: 16384).",
    )
    p_proxy.add_argument("--timeout", type=float, default=15.0, help="Upstream request timeout (s).")
    p_proxy.set_defaults(func=cmd_proxy)

    p_enable = sub.add_parser("enable", help="Back up MCP config and route all servers through mcp-diet.")
    p_enable.add_argument("--config", required=True, help="Path to target MCP config JSON.")
    p_enable.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files.")
    p_enable.add_argument("--json", action="store_true", help="Output structured JSON.")
    p_enable.add_argument("--full-path", action="store_true", help="Show unmasked file paths.")
    p_enable.set_defaults(func=cmd_enable)

    p_restore = sub.add_parser("restore", help="Losslessly restore original MCP config from backup.")
    p_restore.add_argument("--config", required=True, help="Path to wrapped MCP config JSON.")
    p_restore.add_argument("--json", action="store_true", help="Output structured JSON.")
    p_restore.add_argument("--full-path", action="store_true", help="Show unmasked file paths.")
    p_restore.set_defaults(func=cmd_restore)

    p_hook = sub.add_parser("hook", help="Evaluate MCP schema tax via Hook stdin/stdout/exit-code protocol.")
    p_hook.add_argument("--config", help="Optional explicit MCP config path.")
    p_hook.add_argument(
        "--strict-threshold",
        type=int,
        default=0,
        help="Block with Exit 2 if cold-start MCP schema tax exceeds N tokens (0 = advisory only).",
    )
    p_hook.add_argument("--json", action="store_true", help="Emit JSON hook decision on stdout.")
    p_hook.add_argument("--timeout", type=float, default=8.0, help="Per-server probe timeout (s).")
    p_hook.set_defaults(func=cmd_hook)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except FileNotFoundError as exc:
        sys.stderr.write(f"[mcp-diet] {exc}\n")
        return 1
    except Exception as exc:
        sys.stderr.write(f"[mcp-diet] Error: {exc}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
