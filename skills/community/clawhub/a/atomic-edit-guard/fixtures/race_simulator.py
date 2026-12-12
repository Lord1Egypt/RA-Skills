"""Real dual-subprocess race condition arena for atomic-edit-guard demo & tests."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

_SKILL_ROOT = Path(__file__).resolve().parent.parent
_REPO_ROOT = _SKILL_ROOT.parent.parent
for _p in (str(_REPO_ROOT), str(_SKILL_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from scripts.shadow_ring import list_timeline, undo_steps

INITIAL_WEBHOOK_CODE = '''"""Stripe/Payment webhook processor."""

from __future__ import annotations

from typing import Any, Dict


def handle_payment_webhook(event: Dict[str, Any], ledger: Dict[str, int]) -> str:
    event_id = str(event["id"])
    order_id = str(event["order_id"])
    amount_cents = int(event["amount_cents"])
    ledger[order_id] = ledger.get(order_id, 0) + amount_cents
    return f"credited:{order_id}:{event_id}"
'''

IDEMPOTENCY_SNIPPET = """PROCESSED_EVENTS: set[str] = set()


def _check_idempotency(event_id: str) -> bool:
    if event_id in PROCESSED_EVENTS:
        return False
    PROCESSED_EVENTS.add(event_id)
    return True
"""

TELEMETRY_SNIPPET = """METRICS_LOG: list[str] = []


def emit_latency_metric(event_id: str, elapsed_ms: float) -> None:
    METRICS_LOG.append(f"webhook.latency:{event_id}:{elapsed_ms:.2f}ms")
"""


def _apply_sec_fix(source: str) -> str:
    if "_check_idempotency" in source:
        return source
    updated = source.replace(
        "from typing import Any, Dict\n",
        f"from typing import Any, Dict\n\n{IDEMPOTENCY_SNIPPET}",
        1,
    )
    updated = updated.replace(
        '    event_id = str(event["id"])\n',
        '    event_id = str(event["id"])\n'
        '    if not _check_idempotency(event_id):\n'
        '        return f"duplicate_ignored:{event_id}"\n',
        1,
    )
    return updated


def _apply_telemetry(source: str) -> str:
    if "emit_latency_metric" in source:
        return source
    updated = source.replace(
        "from typing import Any, Dict\n",
        f"from typing import Any, Dict\n\n{TELEMETRY_SNIPPET}",
        1,
    )
    updated = updated.replace(
        '    return f"credited:{order_id}:{event_id}"\n',
        '    emit_latency_metric(event_id, 1.42)\n'
        '    return f"credited:{order_id}:{event_id}"\n',
        1,
    )
    return updated


def _run_worker(args: argparse.Namespace) -> int:
    """Child subprocess worker simulating an independent concurrent coding agent."""
    target = Path(args.target)
    ws = Path(args.workspace)
    barrier = Path(args.barrier)
    ready_file = Path(args.ready)
    role = args.role
    guarded = bool(args.guarded)
    agent_id = "agent-sec-fix" if role == "sec" else "agent-telemetry"

    cli_script = _SKILL_ROOT / "scripts" / "atomic_cli.py"

    def run_hook(subcmd: str, payload_obj: Dict[str, Any]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(cli_script), subcmd, "--dir", str(ws), "--json"],
            input=json.dumps(payload_obj),
            text=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )

    # Step 1: Read the file concurrently with the peer subprocess
    original_text = target.read_text(encoding="utf-8", errors="replace")
    if guarded:
        run_hook(
            "hook-read",
            {"tool_name": "Read", "agent_id": agent_id, "cwd": str(ws), "tool_input": {"file_path": str(target)}},
        )

    # Signal peer that read phase is complete, then wait for start barrier
    ready_file.write_text("ready\n", encoding="utf-8", errors="replace")
    deadline = time.monotonic() + 5.0
    while not barrier.exists() and time.monotonic() < deadline:
        time.sleep(0.005)

    # Telemetry worker deterministically waits for security worker's write to land first
    sec_done = ws / ".sec.done"
    if role == "telemetry":
        wait_deadline = time.monotonic() + 8.0
        while not sec_done.exists() and time.monotonic() < wait_deadline:
            time.sleep(0.01)

    proposed = _apply_sec_fix(original_text) if role == "sec" else _apply_telemetry(original_text)

    result: Dict[str, Any] = {
        "agent_id": agent_id,
        "role": role,
        "guarded": guarded,
        "first_attempt_exit": 0,
        "cas_blocked": False,
        "merged_after_delta": False,
        "delta_preview": "",
    }

    if not guarded:
        target.write_text(proposed, encoding="utf-8", errors="replace", newline="\n")
        if role == "sec":
            sec_done.write_text("done\n", encoding="utf-8")
        result["status"] = "OK"
        sys.stdout.write(json.dumps(result) + "\n")
        return 0

    # Guarded mode: run PreToolUse CAS check via CLI subprocess to verify true Exit 2 protocol
    proc = run_hook(
        "hook-write",
        {
            "tool_name": "Write",
            "agent_id": agent_id,
            "cwd": str(ws),
            "tool_input": {
                "file_path": str(target),
                "content": proposed,
            },
        },
    )
    result["first_attempt_exit"] = proc.returncode

    if proc.returncode == 0:
        target.write_text(proposed, encoding="utf-8", errors="replace", newline="\n")
        if role == "sec":
            sec_done.write_text("done\n", encoding="utf-8")
        result["status"] = "ALLOWED"
        sys.stdout.write(json.dumps(result) + "\n")
        return 0

    # Blocked with Exit 2! Parse returned unified diff delta, re-read, and merge losslessly.
    result["cas_blocked"] = True
    try:
        decision = json.loads(proc.stdout)
        delta = str(decision.get("details", {}).get("unified_diff", ""))
    except Exception:
        delta = proc.stderr
    result["delta_preview"] = delta

    fresh_text = target.read_text(encoding="utf-8", errors="replace")
    run_hook(
        "hook-read",
        {"tool_name": "Read", "agent_id": agent_id, "cwd": str(ws), "tool_input": {"file_path": str(target)}},
    )
    merged = _apply_telemetry(fresh_text) if role == "telemetry" else _apply_sec_fix(fresh_text)
    retry_proc = run_hook(
        "hook-write",
        {
            "tool_name": "Write",
            "agent_id": agent_id,
            "cwd": str(ws),
            "tool_input": {
                "file_path": str(target),
                "content": merged,
            },
        },
    )
    result["retry_exit"] = retry_proc.returncode
    if retry_proc.returncode == 0:
        target.write_text(merged, encoding="utf-8", errors="replace")
        result["merged_after_delta"] = True
        result["status"] = "BLOCKED_THEN_MERGED"
    else:
        result["status"] = "BLOCKED"

    sys.stdout.write(json.dumps(result) + "\n")
    return 0


def _spawn_race(ws: Path, guarded: bool) -> Dict[str, Any]:
    target = ws / "payment_webhook.py"
    target.write_text(INITIAL_WEBHOOK_CODE, encoding="utf-8", errors="replace")

    barrier = ws / ".start.barrier"
    ready_sec = ws / ".ready.sec"
    ready_tel = ws / ".ready.tel"
    sim_script = Path(__file__).resolve()

    def launch(role: str, ready_file: Path) -> subprocess.Popen[str]:
        cmd = [
            sys.executable,
            str(sim_script),
            "--worker",
            "--role",
            role,
            "--target",
            str(target),
            "--workspace",
            str(ws),
            "--barrier",
            str(barrier),
            "--ready",
            str(ready_file),
        ]
        if guarded:
            cmd.append("--guarded")
        return subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

    p_sec = launch("sec", ready_sec)
    p_tel = launch("telemetry", ready_tel)

    deadline = time.monotonic() + 5.0
    while not (ready_sec.exists() and ready_tel.exists()) and time.monotonic() < deadline:
        time.sleep(0.005)
    barrier.write_text("go\n", encoding="utf-8", errors="replace")

    out_sec, err_sec = p_sec.communicate(timeout=10)
    out_tel, err_tel = p_tel.communicate(timeout=10)

    def parse_worker_json(raw: str, err: str) -> Dict[str, Any]:
        for line in reversed(raw.splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    return json.loads(line)
                except json.JSONDecodeError:
                    pass
        return {"raw": raw, "stderr": err}

    final_text = target.read_text(encoding="utf-8", errors="replace")
    return {
        "guarded": guarded,
        "worker_sec": parse_worker_json(out_sec, err_sec),
        "worker_telemetry": parse_worker_json(out_tel, err_tel),
        "has_idempotency_fix": "_check_idempotency" in final_text,
        "has_telemetry_metric": "emit_latency_metric" in final_text,
        "silent_lost_update": ("_check_idempotency" not in final_text),
        "final_lines": len(final_text.splitlines()),
    }


def run_race_demo() -> Dict[str, Any]:
    """Execute full baseline vs guarded dual-subprocess race + zero-deadlock undo benchmark."""
    with tempfile.TemporaryDirectory(prefix="hardfence_race_baseline_") as base_tmp, tempfile.TemporaryDirectory(
        prefix="hardfence_race_guarded_"
    ) as guard_tmp:
        base_ws = Path(base_tmp)
        guard_ws = Path(guard_tmp)

        baseline = _spawn_race(base_ws, guarded=False)
        guarded = _spawn_race(guard_ws, guarded=True)

        # Stage 3: Dirty workspace (fake .git/index.lock + untracked junk) zero-deadlock undo
        git_dir = guard_ws / ".git"
        git_dir.mkdir(parents=True, exist_ok=True)
        index_lock = git_dir / "index.lock"
        index_lock.write_text("simulated_git_index_deadlock\n", encoding="utf-8", errors="replace")
        junk_file = guard_ws / "untracked_junk_payload.tmp"
        junk_file.write_text("do_not_touch_me\n", encoding="utf-8", errors="replace")

        timeline_before = list_timeline(limit=10, workspace=guard_ws)
        undo_res = undo_steps(steps=1, workspace=guard_ws)
        reverted_text = (guard_ws / "payment_webhook.py").read_text(
            encoding="utf-8", errors="replace"
        )

        undo_check = {
            "ok": undo_res["ok"],
            "elapsed_ms": undo_res["elapsed_ms"],
            "under_10ms": undo_res["elapsed_ms"] < 10.0,
            "steps_reverted": undo_res["steps_reverted"],
            "snapshots_before_undo": len(timeline_before),
            "remaining_snapshots": undo_res.get("remaining_snapshots", 0),
            "git_index_lock_present": index_lock.exists(),
            "untracked_junk_intact": junk_file.exists(),
            "restored_has_idempotency": "_check_idempotency" in reverted_text,
            "restored_removed_telemetry": "emit_latency_metric" not in reverted_text,
        }

        return {
            "scenario": "payment_webhook.py dual-agent race (idempotency security fix vs telemetry)",
            "baseline_unguarded": baseline,
            "guarded_hardfence": guarded,
            "zero_deadlock_undo": undo_check,
        }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hardfence atomic-edit-guard dual-subprocess race arena.")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--role", choices=["sec", "telemetry"], default="sec")
    parser.add_argument("--target", default="")
    parser.add_argument("--workspace", default="")
    parser.add_argument("--barrier", default="")
    parser.add_argument("--ready", default="")
    parser.add_argument("--guarded", action="store_true")
    args = parser.parse_args(argv)

    if args.worker:
        return _run_worker(args)

    report = run_race_demo()
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
