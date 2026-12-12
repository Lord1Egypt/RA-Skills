"""CAS optimistic-lock PreToolUse/PostToolUse hook handlers with unified diff delta."""

from __future__ import annotations

import difflib
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

_SKILL_ROOT = Path(__file__).resolve().parent.parent
_REPO_ROOT = _SKILL_ROOT.parent.parent
for _p in (str(_REPO_ROOT), str(_SKILL_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.ansi_ui import Colors, format_kv_row, paint, render_box
from core.hook_io import EXIT_ALLOW, emit_hook_decision, is_bypassed
from core.path_mask import mask_path
from scripts.flock_ledger import (
    CasCheckResult,
    ExclusiveFileLock,
    LeaseLedger,
    compute_bytes_sha256,
    compute_text_sha256,
    hardfence_dir,
    load_blob_text,
    normalize_file_path,
    resolve_workspace,
)
from scripts.shadow_ring import snapshot_before_write
from scripts.template_armor import ArmorResult, check_template_armor

PREWRITE_LOCK_NAME = "prewrite.lock"
MAX_DIFF_LINES = 80


def _extract_context(
    payload: Dict[str, Any],
    workspace: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    tool_name = str(
        payload.get("tool_name")
        or payload.get("tool")
        or payload.get("name")
        or ""
    ).strip()

    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = payload.get("input")
    if not isinstance(tool_input, dict):
        tool_input = payload

    file_path = (
        tool_input.get("file_path")
        or tool_input.get("path")
        or tool_input.get("target_file")
        or payload.get("file_path")
        or ""
    )
    file_path_str = str(file_path).strip()

    agent_id = str(
        payload.get("agent_id")
        or payload.get("subagent_id")
        or payload.get("session_id")
        or os.environ.get("HARDFENCE_AGENT_ID")
        or "default-agent"
    ).strip()

    ws_hint = workspace or payload.get("cwd") or payload.get("workspace")
    ws = resolve_workspace(workspace=ws_hint, file_path=file_path_str or None)

    if file_path_str and not Path(file_path_str).is_absolute():
        file_path_str = str((ws / file_path_str).resolve())

    return {
        "tool_name": tool_name,
        "tool_input": tool_input,
        "file_path": file_path_str,
        "agent_id": agent_id or "default-agent",
        "workspace": ws,
    }


def _simulate_new_content(
    tool_name: str,
    tool_input: Dict[str, Any],
    old_text: Optional[str],
) -> Optional[str]:
    """Predict candidate post-write text for Write / Edit / MultiEdit tools."""
    t = tool_name.lower()
    if t == "write" or ("content" in tool_input and t in {"", "write", "write_file", "create_file"}):
        content = tool_input.get("content")
        return str(content) if content is not None else None

    if old_text is None:
        return None

    if t in {"edit", "edit_file", "replace", "str_replace"}:
        old_str = tool_input.get("old_string", tool_input.get("old_str", tool_input.get("target")))
        new_str = tool_input.get("new_string", tool_input.get("new_str", tool_input.get("replacement")))
        if old_str is None or new_str is None:
            return None
        old_s = str(old_str)
        new_s = str(new_str)
        if not old_s or old_s not in old_text:
            return None
        replace_all = bool(tool_input.get("replace_all", False))
        return old_text.replace(old_s, new_s) if replace_all else old_text.replace(old_s, new_s, 1)

    if t in {"multiedit", "multi_edit"}:
        edits = tool_input.get("edits")
        if not isinstance(edits, list):
            return None
        cur = old_text
        applied = False
        for item in edits:
            if not isinstance(item, dict):
                continue
            old_s = item.get("old_string", item.get("old_str"))
            new_s = item.get("new_string", item.get("new_str"))
            if old_s is None or new_s is None:
                continue
            old_s_str = str(old_s)
            new_s_str = str(new_s)
            if old_s_str and old_s_str in cur:
                replace_all = bool(item.get("replace_all", False))
                cur = cur.replace(old_s_str, new_s_str) if replace_all else cur.replace(old_s_str, new_s_str, 1)
                applied = True
        return cur if applied else None

    return None


def build_unified_delta(
    base_text: Optional[str],
    disk_text: str,
    display_path: str,
    base_label: str = "your-read-lease",
    disk_label: str = "current-disk",
) -> Tuple[str, int, int]:
    """Generate unified diff between the agent's stale base and current disk content."""
    if base_text is None:
        return (
            f"# Base snapshot unavailable in cache for {display_path}; re-read file from disk.\n",
            0,
            0,
        )
    diff_lines = list(
        difflib.unified_diff(
            base_text.splitlines(keepends=True),
            disk_text.splitlines(keepends=True),
            fromfile=f"a/{display_path} ({base_label})",
            tofile=f"b/{display_path} ({disk_label})",
            n=3,
        )
    )
    added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
    removed = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))
    if len(diff_lines) > MAX_DIFF_LINES:
        omitted = len(diff_lines) - MAX_DIFF_LINES
        diff_lines = diff_lines[:MAX_DIFF_LINES] + [f"... ({omitted} more diff lines truncated)\n"]
    return "".join(diff_lines), added, removed


def render_cas_conflict_panel(
    cas: CasCheckResult,
    display_path: str,
    delta_diff: str,
    added: int,
    removed: int,
) -> str:
    elapsed_txt = (
        f"{cas.elapsed_seconds * 1000:.1f}ms ago"
        if cas.elapsed_seconds is not None and cas.elapsed_seconds < 1.0
        else (f"{cas.elapsed_seconds:.2f}s ago" if cas.elapsed_seconds is not None else "unknown")
    )
    header = paint("HARDFENCE · CAS CONCURRENCY CONFLICT BLOCKED", Colors.BOLD, Colors.BRIGHT_RED)
    sub = paint("EXIT 2 · ZERO LOST UPDATES", Colors.BOLD, Colors.YELLOW)

    meta = [
        format_kv_row(
            ("Target", paint(display_path, Colors.BOLD, Colors.WHITE)),
            ("Your Agent", paint(cas.agent_id, Colors.CYAN)),
        ),
        format_kv_row(
            ("Last Writer", paint(cas.last_writer, Colors.BOLD, Colors.BRIGHT_YELLOW)),
            ("Drift Age", paint(elapsed_txt, Colors.YELLOW)),
        ),
        format_kv_row(
            ("Your Lease", paint((cas.expected_sha256 or "none")[:12], Colors.DIM)),
            ("Disk SHA256", paint(cas.current_disk_sha256[:12], Colors.BRIGHT_GREEN)),
        ),
        f"External Delta: {paint(f'+{added}', Colors.BRIGHT_GREEN)} / {paint(f'-{removed}', Colors.BRIGHT_RED)} lines changed since your last Read",
    ]

    diff_preview: List[str] = [paint("Delta committed while your copy was in-flight:", Colors.BOLD)]
    for raw_ln in delta_diff.splitlines()[:14]:
        if raw_ln.startswith("+") and not raw_ln.startswith("+++"):
            diff_preview.append(paint(raw_ln, Colors.GREEN))
        elif raw_ln.startswith("-") and not raw_ln.startswith("---"):
            diff_preview.append(paint(raw_ln, Colors.RED))
        elif raw_ln.startswith("@@"):
            diff_preview.append(paint(raw_ln, Colors.CYAN))
        else:
            diff_preview.append(raw_ln)

    action = [
        paint("REQUIRED RECOVERY:", Colors.BOLD, Colors.BRIGHT_CYAN)
        + " Re-read target file, merge the delta above with your edit, then retry.",
        paint("Emergency override:", Colors.DIM) + " HARDFENCE_BYPASS=1",
    ]

    box = render_box(header, [meta, diff_preview, action], width=84, subtitle=sub)
    return f"{box}\n\n--- UNIFIED DIFF DELTA ---\n{delta_diff.rstrip()}\n"


def render_armor_panel(
    armor: ArmorResult,
    display_path: str,
    agent_id: str,
    tool_name: str,
) -> str:
    header = paint("HARDFENCE · SACRED CONFIG TEMPLATE ARMOR", Colors.BOLD, Colors.BRIGHT_RED)
    sub = paint(f"EXIT 2 · {armor.rule}", Colors.BOLD, Colors.YELLOW)
    meta = [
        format_kv_row(
            ("Target", paint(display_path, Colors.BOLD, Colors.WHITE)),
            ("Category", paint(armor.category or "sacred", Colors.MAGENTA)),
        ),
        format_kv_row(
            ("Agent", paint(agent_id, Colors.CYAN)),
            ("Tool", paint(tool_name or "Write", Colors.YELLOW)),
        ),
    ]
    detail_lines = [paint(armor.message, Colors.BRIGHT_YELLOW)]
    if armor.details.get("affected_locations"):
        locs = ", ".join(str(x) for x in armor.details["affected_locations"])
        detail_lines.append(f"Affected escapes: {locs}")
    action = [
        paint("SAFE FIX:", Colors.BOLD, Colors.BRIGHT_CYAN)
        + " Preserve `\\$` escapes and use targeted Edit instead of destructive Write.",
        paint("Emergency override:", Colors.DIM) + " HARDFENCE_BYPASS=1",
    ]
    return render_box(header, [meta, detail_lines, action], width=84, subtitle=sub)


def handle_post_read(
    payload: Dict[str, Any],
    workspace: Optional[Union[str, Path]] = None,
    as_json: bool = False,
    full_path: bool = False,
) -> int:
    """PostToolUse (Read): issue SHA-256 read lease and cache base text for conflict diff."""
    ctx = _extract_context(payload, workspace=workspace)
    file_path_str = ctx["file_path"]
    if not file_path_str:
        return emit_hook_decision(
            blocked=False,
            reason="atomic-edit-guard: no file_path in Read payload; skipped.",
            details={"event": "PostToolUse:Read", "leased": False},
            as_json=as_json,
        )

    target = Path(file_path_str)
    if not target.is_file():
        return emit_hook_decision(
            blocked=False,
            reason=f"atomic-edit-guard: file not on disk ({mask_path(file_path_str, full_path=full_path)}); skipped.",
            details={"event": "PostToolUse:Read", "leased": False, "file_path": file_path_str},
            as_json=as_json,
        )

    raw_bytes = target.read_bytes()
    sha256_hex = compute_bytes_sha256(raw_bytes)
    ledger = LeaseLedger(ctx["workspace"])
    lease = ledger.record_read_lease(
        agent_id=ctx["agent_id"],
        file_path=file_path_str,
        sha256_hex=sha256_hex,
        base_bytes=raw_bytes,
    )

    display_path = mask_path(file_path_str, full_path=full_path)
    return emit_hook_decision(
        blocked=False,
        reason=f"CAS read lease issued: {display_path} [{sha256_hex[:12]}] for {ctx['agent_id']}",
        details={
            "event": "PostToolUse:Read",
            "leased": True,
            "lease": lease,
        },
        as_json=as_json,
    )


def handle_pre_write(
    payload: Dict[str, Any],
    workspace: Optional[Union[str, Path]] = None,
    as_json: bool = False,
    full_path: bool = False,
) -> int:
    """PreToolUse (Edit/MultiEdit/Write): verify CAS lease, run template armor, snapshot."""
    ctx = _extract_context(payload, workspace=workspace)
    file_path_str = ctx["file_path"]
    tool_name = ctx["tool_name"] or "Write"
    agent_id = ctx["agent_id"]
    ws: Path = ctx["workspace"]

    if not file_path_str:
        return emit_hook_decision(
            blocked=False,
            reason="atomic-edit-guard: no file_path in write payload; allowed.",
            details={"event": f"PreToolUse:{tool_name}", "guarded": False},
            as_json=as_json,
        )

    norm_path = normalize_file_path(file_path_str)
    target = Path(norm_path)
    display_path = mask_path(norm_path, full_path=full_path)
    lock_path = hardfence_dir(ws) / PREWRITE_LOCK_NAME

    with ExclusiveFileLock(lock_path):
        ledger = LeaseLedger(ws)

        if not target.is_file():
            # Creating a brand-new file: record pre-write non-existence snapshot for clean undo.
            candidate_text = _simulate_new_content(tool_name, ctx["tool_input"], None)
            new_bytes = (
                candidate_text.encode("utf-8", errors="replace")
                if candidate_text is not None
                else None
            )
            new_sha = compute_bytes_sha256(new_bytes) if new_bytes is not None else ""
            snap = snapshot_before_write(
                norm_path,
                agent_id=agent_id,
                reason=f"PreToolUse:{tool_name}:create",
                workspace=ws,
            )
            if new_sha:
                ledger.check_and_update_lease(
                    agent_id=agent_id,
                    file_path=norm_path,
                    current_disk_sha256="",
                    new_sha256=new_sha,
                    commit=True,
                    new_bytes=new_bytes,
                )
            return emit_hook_decision(
                blocked=False,
                reason=f"CAS allow (new file): {display_path} · snapshot {snap['id']}",
                details={
                    "event": f"PreToolUse:{tool_name}",
                    "new_file": True,
                    "snapshot": snap,
                    "committed_sha256": new_sha or None,
                },
                as_json=as_json,
            )

        disk_bytes = target.read_bytes()
        disk_text = disk_bytes.decode("utf-8", errors="replace")
        current_disk_sha = compute_bytes_sha256(disk_bytes)

        cas = ledger.check_and_update_lease(
            agent_id=agent_id,
            file_path=norm_path,
            current_disk_sha256=current_disk_sha,
            commit=False,
        )

        if cas.stale:
            base_text = load_blob_text(ws, cas.expected_sha256)
            delta_diff, added, removed = build_unified_delta(
                base_text=base_text,
                disk_text=disk_text,
                display_path=Path(norm_path).name,
                base_label=f"{agent_id}@{(cas.expected_sha256 or '')[:8]}",
                disk_label=f"{cas.last_writer}@{current_disk_sha[:8]}",
            )
            panel = render_cas_conflict_panel(cas, display_path, delta_diff, added, removed)
            if is_bypassed():
                # Even on emergency bypass, still save a micro-snapshot so user can undo.
                snap = snapshot_before_write(
                    norm_path,
                    agent_id=agent_id,
                    reason=f"PreToolUse:{tool_name}:bypassed_cas",
                    workspace=ws,
                )
                return emit_hook_decision(
                    blocked=True,
                    reason=panel,
                    details={
                        "conflict": "CAS_STALE_LEASE",
                        "cas": cas.to_dict(),
                        "unified_diff": delta_diff,
                        "added_lines": added,
                        "removed_lines": removed,
                        "snapshot": snap,
                    },
                    as_json=as_json,
                )
            return emit_hook_decision(
                blocked=True,
                reason=panel,
                details={
                    "conflict": "CAS_STALE_LEASE",
                    "cas": cas.to_dict(),
                    "unified_diff": delta_diff,
                    "added_lines": added,
                    "removed_lines": removed,
                },
                as_json=as_json,
            )

        candidate_text = _simulate_new_content(tool_name, ctx["tool_input"], disk_text)
        armor = check_template_armor(
            file_path=norm_path,
            old_content=disk_text,
            new_content=candidate_text,
            tool_name=tool_name,
        )
        if armor.blocked:
            panel = render_armor_panel(armor, display_path, agent_id, tool_name)
            if is_bypassed():
                snap = snapshot_before_write(
                    norm_path,
                    agent_id=agent_id,
                    reason=f"PreToolUse:{tool_name}:bypassed_armor",
                    workspace=ws,
                )
                return emit_hook_decision(
                    blocked=True,
                    reason=panel,
                    details={
                        "conflict": "TEMPLATE_ARMOR",
                        "armor": armor.to_dict(),
                        "snapshot": snap,
                    },
                    as_json=as_json,
                )
            return emit_hook_decision(
                blocked=True,
                reason=panel,
                details={
                    "conflict": "TEMPLATE_ARMOR",
                    "armor": armor.to_dict(),
                },
                as_json=as_json,
            )

        snap = snapshot_before_write(
            norm_path,
            agent_id=agent_id,
            reason=f"PreToolUse:{tool_name}",
            workspace=ws,
        )
        new_bytes = (
            candidate_text.encode("utf-8", errors="replace")
            if candidate_text is not None
            else None
        )
        new_sha = compute_text_sha256(candidate_text) if candidate_text is not None else current_disk_sha

        committed = ledger.check_and_update_lease(
            agent_id=agent_id,
            file_path=norm_path,
            current_disk_sha256=current_disk_sha,
            new_sha256=new_sha,
            commit=True,
            new_bytes=new_bytes,
        )

        return emit_hook_decision(
            blocked=False,
            reason=(
                f"CAS allow: {display_path} [{current_disk_sha[:8]} -> {new_sha[:8]}] "
                f"· snapshot {snap['id']}"
            ),
            details={
                "event": f"PreToolUse:{tool_name}",
                "cas": committed.to_dict(),
                "snapshot": snap,
            },
            as_json=as_json,
        )
