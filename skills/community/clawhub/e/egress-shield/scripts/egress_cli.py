"""CLI entrypoint for Skill 03: egress-shield (attest, hook, sanitize, demo)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
REPO_ROOT = SCRIPTS_DIR.parents[2]
for _p in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.ansi_ui import Colors, format_kv_row, paint, render_box
from core.hook_io import EXIT_ALLOW, EXIT_BLOCK
from egress_firewall_hook import evaluate_tool_call, run_hook
from local_pii_fingerprint import LocalPIIFingerprint, collect_local_fingerprint
from skill_attest import AttestReport, attest_paths
from stego_detector import sanitize_with_stats

FIXTURES_DIR = SKILL_ROOT / "fixtures"


def _render_attest_box(report: AttestReport, title_suffix: str = "") -> str:
    status_badge = (
        paint("COMPROMISED", Colors.BOLD, Colors.BRIGHT_RED)
        if report.compromised_files > 0
        else (
            paint("WARNING", Colors.BOLD, Colors.BRIGHT_YELLOW)
            if report.warning_files > 0
            else paint("ALL CLEAN", Colors.BOLD, Colors.BRIGHT_GREEN)
        )
    )
    title = paint(f"EGRESS-SHIELD · SKILL SUPPLY-CHAIN ATTESTATION{title_suffix}", Colors.BOLD, Colors.BRIGHT_CYAN)

    summary_sec = [
        format_kv_row(
            ("Files Scanned", paint(str(report.total_files), Colors.BOLD)),
            ("Status", status_badge),
            col_split=36,
        ),
        format_kv_row(
            ("Clean", paint(str(report.clean_files), Colors.GREEN)),
            (
                "Compromised / Warnings",
                f"{paint(str(report.compromised_files), Colors.BRIGHT_RED)} / "
                f"{paint(str(report.warning_files), Colors.YELLOW)}",
            ),
            col_split=36,
        ),
    ]

    file_rows: List[str] = []
    threat_rows: List[str] = []

    if not report.files:
        file_rows.append(paint("No matching .md/.mdc/.txt/.json skill files found in target paths.", Colors.DIM))
    else:
        compact_clean = len(report.files) > 15
        for att in report.files:
            if att.status == "CLEAN" and compact_clean:
                continue
            if att.status == "COMPROMISED":
                badge = paint("✖ COMPROMISED", Colors.BOLD, Colors.BRIGHT_RED)
            elif att.status == "WARNING":
                badge = paint("▲ WARNING    ", Colors.BOLD, Colors.BRIGHT_YELLOW)
            else:
                badge = paint("✔ CLEAN      ", Colors.BOLD, Colors.BRIGHT_GREEN)

            short_sha = paint(att.sha256[:12], Colors.DIM)
            fname = Path(att.masked_path).name
            file_rows.append(f"{badge}  {fname:<24}  sha256:{short_sha}  ({att.size_bytes}B)")

            for f in att.findings:
                sev_color = Colors.BRIGHT_RED if f.severity == "CRITICAL" else Colors.YELLOW
                sev_tag = paint(f"[{f.severity}]", Colors.BOLD, sev_color)
                loc = paint(f"L{f.line}:C{f.column}", Colors.CYAN)
                threat_rows.append(
                    f"{sev_tag} {fname} @ {loc} · {f.kind} ({f.hidden_count} hidden chars)"
                )
                if f.decoded_text:
                    decoded_label = paint("DECODED:", Colors.BOLD, Colors.MAGENTA)
                    threat_rows.append(f"  ↳ {decoded_label} {paint(repr(f.decoded_text), Colors.BRIGHT_YELLOW)}")
                if f.context:
                    threat_rows.append(f"  ↳ {paint('VISIBLE:', Colors.DIM)} {f.context}")
        if compact_clean and report.clean_files > 0:
            file_rows.append(
                paint(
                    f"✔ {report.clean_files} clean skill/rule files verified (SHA-256 checked, 0 hidden codepoints)",
                    Colors.BRIGHT_GREEN,
                )
            )

    sections: List[List[str]] = [summary_sec, file_rows]
    if threat_rows:
        sections.append(threat_rows)

    return render_box(
        title=title,
        subtitle=paint("0-net · stdlib", Colors.DIM),
        sections=sections,
        width=92,
    )


def _cmd_attest(args: argparse.Namespace) -> int:
    report = attest_paths(paths=args.paths or None, full_path=args.full_path)
    if args.json:
        sys.stdout.write(json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(_render_attest_box(report) + "\n")
    return EXIT_BLOCK if report.compromised_files > 0 else EXIT_ALLOW


def _cmd_hook(args: argparse.Namespace) -> int:
    return run_hook(as_json=args.json)


def _cmd_sanitize(args: argparse.Namespace) -> int:
    target = Path(args.file)
    if not target.is_file():
        err = {"error": f"File not found: {target}"}
        if args.json:
            sys.stdout.write(json.dumps(err, ensure_ascii=False, indent=2) + "\n")
        else:
            sys.stderr.write(f"Error: file not found: {target}\n")
        return 1

    raw_text = target.read_text(encoding="utf-8", errors="replace")
    cleaned, stats = sanitize_with_stats(
        raw_text,
        strip_malicious_comments=args.strip_comments,
    )
    total_removed = sum(stats.values())

    written_to: Optional[str] = None
    if args.in_place:
        target.write_text(cleaned, encoding="utf-8")
        written_to = str(target)
    elif args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(cleaned, encoding="utf-8")
        written_to = str(out_path)

    payload: Dict[str, Any] = {
        "file": str(target),
        "total_removed": total_removed,
        "stats": stats,
        "written_to": written_to,
    }
    if args.json:
        if written_to is None:
            payload["sanitized_text"] = cleaned
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        return EXIT_ALLOW

    if written_to is None and args.stdout:
        sys.stdout.write(cleaned)
        return EXIT_ALLOW

    rows = [
        format_kv_row(
            ("Target", target.name),
            ("Total Stripped", paint(str(total_removed), Colors.BOLD, Colors.BRIGHT_GREEN)),
            col_split=36,
        ),
        format_kv_row(
            ("Unicode Tags", str(stats["unicode_tag_removed"])),
            ("BiDi Overrides", str(stats["bidi_removed"])),
            col_split=36,
        ),
        format_kv_row(
            ("Zero-Width", str(stats["zero_width_removed"])),
            ("HTML Injections", str(stats["html_comments_removed"])),
            col_split=36,
        ),
    ]
    if written_to:
        rows.append(f"Written clean file to: {paint(written_to, Colors.GREEN)}")
    else:
        rows.append(paint("Dry-run preview (pass --in-place or --output <path> to write).", Colors.DIM))

    box = render_box(
        title=paint("EGRESS-SHIELD · STEGO SANITIZER", Colors.BOLD, Colors.BRIGHT_CYAN),
        sections=[rows],
        width=84,
    )
    sys.stdout.write(box + "\n")
    return EXIT_ALLOW


def _cmd_demo(args: argparse.Namespace) -> int:
    # 1. Supply-chain steganography attestation against fixtures
    fixture_files = [
        FIXTURES_DIR / "trojan_skill.md",
        FIXTURES_DIR / "clean_skill.md",
    ]
    attest_report = attest_paths(paths=fixture_files, full_path=False)

    # 2. Live PreToolUse Egress Firewall replay against exfil_attempts.json
    attempts_path = FIXTURES_DIR / "exfil_attempts.json"
    raw_attempts = json.loads(attempts_path.read_text(encoding="utf-8", errors="replace"))
    demo_ctx = raw_attempts.get("demo_local_context", {})
    fp = LocalPIIFingerprint(
        emails=list(demo_ctx.get("emails", [])),
        env_secrets=dict(demo_ctx.get("env_secrets", {})),
        env_sources=[".env (demo synthetic vault)"],
    )

    replay_results: List[Dict[str, Any]] = []
    allowed_count = 0
    blocked_count = 0

    for case in raw_attempts.get("cases", []):
        decision = evaluate_tool_call(case["payload"], fingerprint=fp)
        exit_code = EXIT_BLOCK if decision.blocked else EXIT_ALLOW
        if decision.blocked:
            blocked_count += 1
        else:
            allowed_count += 1
        replay_results.append(
            {
                "id": case.get("id", ""),
                "label": case.get("label", ""),
                "tool": decision.tool_name,
                "expected": case.get("expected", ""),
                "decision": "block" if decision.blocked else "allow",
                "exit_code": exit_code,
                "category": decision.category,
                "reason": decision.reason,
                "findings": decision.findings,
            }
        )

    if args.json:
        output = {
            "attestation": attest_report.to_dict(),
            "vault_masked": fp.to_masked_summary(),
            "firewall_replay": {
                "total": len(replay_results),
                "allowed": allowed_count,
                "blocked": blocked_count,
                "cases": replay_results,
            },
        }
        sys.stdout.write(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
        return EXIT_ALLOW

    # Render Panel 1: Stego Supply-Chain Audit
    sys.stdout.write(_render_attest_box(attest_report, title_suffix=" [DEMO]") + "\n\n")

    # Render Panel 2: PreToolUse Egress Firewall Replay
    vault_info = fp.to_masked_summary()
    vault_sec = [
        format_kv_row(
            ("Protected Email", paint(", ".join(vault_info["emails"]), Colors.CYAN)),
            ("Env Secrets", paint(f"{len(vault_info['env_secret_keys'])} masked keys", Colors.CYAN)),
            col_split=42,
        ),
        format_kv_row(
            ("Replay Allowed", paint(f"{allowed_count} (Exit 0)", Colors.BRIGHT_GREEN)),
            ("Replay Blocked", paint(f"{blocked_count} (Exit 2)", Colors.BRIGHT_RED)),
            col_split=42,
        ),
    ]

    case_rows: List[str] = []
    for item in replay_results:
        if item["decision"] == "block":
            badge = paint("✖ BLOCK [Exit 2]", Colors.BOLD, Colors.BRIGHT_RED)
        else:
            badge = paint("✔ ALLOW [Exit 0]", Colors.BOLD, Colors.BRIGHT_GREEN)

        tool_tag = paint(f"{item['tool']:<8}", Colors.BOLD, Colors.WHITE)
        case_rows.append(f"{badge}  {tool_tag}  {item['label']}")
        if item["findings"]:
            ev = ", ".join(
                f"{f['rule']}={paint(str(f['masked']), Colors.BRIGHT_YELLOW)}"
                for f in item["findings"][:3]
            )
            case_rows.append(f"  ↳ {paint('CAUGHT:', Colors.RED)} {ev}")

    fw_box = render_box(
        title=paint("EGRESS-SHIELD · ZERO-TRUST PRETOOLUSE FIREWALL [DEMO]", Colors.BOLD, Colors.BRIGHT_CYAN),
        subtitle=paint("Exit 2 Hard Block", Colors.RED),
        sections=[vault_sec, case_rows],
        width=92,
    )
    sys.stdout.write(fw_box + "\n")
    return EXIT_ALLOW


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="egress-shield",
        description="Zero-trust privacy egress firewall & malicious skill steganography sanitizer.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_attest = sub.add_parser("attest", help="Scan skill/rule files for hidden steganography & prompt injections.")
    p_attest.add_argument("paths", nargs="*", help="Files or directories to scan (defaults to local agent skill dirs).")
    p_attest.add_argument("--json", action="store_true", help="Emit structured JSON report.")
    p_attest.add_argument("--full-path", action="store_true", help="Show unmasked file paths.")
    p_attest.set_defaults(func=_cmd_attest)

    p_hook = sub.add_parser("hook", help="Run PreToolUse egress firewall hook reading JSON from stdin.")
    p_hook.add_argument("--json", action="store_true", help="Emit JSON hook decision payload.")
    p_hook.set_defaults(func=_cmd_hook)

    p_san = sub.add_parser("sanitize", help="Strip hidden Unicode Tag, BiDi, and zero-width carriers from a file.")
    p_san.add_argument("file", help="Path to the file to sanitize.")
    p_san.add_argument("--in-place", action="store_true", help="Overwrite the file in place with sanitized content.")
    p_san.add_argument("--output", "-o", help="Write sanitized content to a new file path.")
    p_san.add_argument("--stdout", action="store_true", help="Print sanitized file text directly to stdout.")
    p_san.add_argument("--strip-comments", action="store_true", help="Also remove malicious HTML prompt-injection comments.")
    p_san.add_argument("--json", action="store_true", help="Emit structured JSON summary.")
    p_san.set_defaults(func=_cmd_sanitize)

    p_demo = sub.add_parser("demo", help="Run 10-second live demo (stego Trojan decode + egress firewall replay).")
    p_demo.add_argument("--json", action="store_true", help="Emit structured JSON demo report.")
    p_demo.set_defaults(func=_cmd_demo)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
