"""Git-free, zero-deadlock content-addressed micro-snapshot ring buffer."""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Union

from scripts.flock_ledger import (
    BLOBS_DIR_NAME,
    ExclusiveFileLock,
    LeaseLedger,
    compute_bytes_sha256,
    hardfence_dir,
    load_blob_bytes,
    normalize_file_path,
    resolve_workspace,
    store_blob,
)

TIMELINE_FILE_NAME = "timeline.jsonl"
RING_LOCK_NAME = "ring.lock"
DEFAULT_MAX_ENTRIES = 100


def _timeline_path(workspace: Path) -> Path:
    return hardfence_dir(workspace) / TIMELINE_FILE_NAME


def _ring_lock_path(workspace: Path) -> Path:
    return hardfence_dir(workspace) / RING_LOCK_NAME


def _read_timeline_unlocked(timeline_file: Path) -> List[Dict[str, Any]]:
    if not timeline_file.is_file():
        return []
    entries: List[Dict[str, Any]] = []
    with timeline_file.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            raw = line.strip()
            if not raw:
                continue
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    entries.append(parsed)
            except json.JSONDecodeError:
                continue
    return entries


def _write_timeline_unlocked(timeline_file: Path, entries: List[Dict[str, Any]]) -> None:
    timeline_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = timeline_file.parent / f".{TIMELINE_FILE_NAME}.{os.getpid()}.{time.time_ns()}.tmp"
    try:
        with tmp.open("w", encoding="utf-8", errors="replace") as fh:
            for item in entries:
                fh.write(json.dumps(item, ensure_ascii=False) + "\n")
        os.replace(str(tmp), str(timeline_file))
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def _gc_orphan_blobs(workspace: Path, kept_entries: List[Dict[str, Any]]) -> int:
    """Remove unreferenced zlib blobs after ring eviction, preserving active leases."""
    referenced: Set[str] = {
        str(e["blob_sha256"])
        for e in kept_entries
        if e.get("blob_sha256")
    }
    try:
        ledger = LeaseLedger(workspace)
        referenced |= ledger.active_blob_hashes()
    except Exception:
        pass

    blobs_dir = hardfence_dir(workspace) / BLOBS_DIR_NAME
    if not blobs_dir.is_dir():
        return 0
    removed = 0
    for item in blobs_dir.iterdir():
        if not item.is_file() or not item.name.endswith(".zlib"):
            continue
        digest = item.name[:-5]
        if digest not in referenced:
            try:
                item.unlink()
                removed += 1
            except OSError:
                pass
    return removed


def _safe_rel_path(norm_path: str, workspace: Path) -> str:
    try:
        return str(Path(norm_path).relative_to(workspace))
    except ValueError:
        return norm_path


def _atomic_write_bytes(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.parent / f".{target.name}.{os.getpid()}.{time.time_ns()}.hardfence.tmp"
    try:
        with tmp.open("wb") as fh:
            fh.write(data)
        os.replace(str(tmp), str(target))
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def snapshot_before_write(
    file_path: Union[str, Path],
    agent_id: str = "default-agent",
    reason: str = "",
    workspace: Optional[Union[str, Path]] = None,
    max_entries: int = DEFAULT_MAX_ENTRIES,
) -> Dict[str, Any]:
    """Capture a zlib content-addressed pre-write snapshot without touching Git."""
    ws = resolve_workspace(workspace=workspace, file_path=file_path)
    norm_path = normalize_file_path(file_path)
    target = Path(norm_path)

    existed = target.is_file()
    blob_sha256: Optional[str] = None
    size_bytes = 0
    if existed:
        raw_bytes = target.read_bytes()
        size_bytes = len(raw_bytes)
        blob_sha256 = compute_bytes_sha256(raw_bytes)
        store_blob(ws, raw_bytes, sha256_hex=blob_sha256)

    now = time.time()
    iso_time = datetime.fromtimestamp(now, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    snap_id = f"snap-{int(now * 1000)}-{(blob_sha256 or 'newfile')[:8]}"

    entry: Dict[str, Any] = {
        "id": snap_id,
        "timestamp": now,
        "iso_time": iso_time,
        "file_path": norm_path,
        "rel_path": _safe_rel_path(norm_path, ws),
        "agent_id": agent_id,
        "reason": reason,
        "existed": existed,
        "blob_sha256": blob_sha256,
        "size_bytes": size_bytes,
    }

    timeline_file = _timeline_path(ws)
    limit = max(1, int(max_entries))

    with ExclusiveFileLock(_ring_lock_path(ws)):
        entries = _read_timeline_unlocked(timeline_file)
        entries.append(entry)
        evicted = False
        if len(entries) > limit:
            entries = entries[-limit:]
            evicted = True
        _write_timeline_unlocked(timeline_file, entries)
        if evicted:
            _gc_orphan_blobs(ws, entries)

    return entry


def list_timeline(
    limit: int = 20,
    workspace: Optional[Union[str, Path]] = None,
    file_path: Optional[Union[str, Path]] = None,
) -> List[Dict[str, Any]]:
    """Return recent AI micro-snapshots, newest first."""
    ws = resolve_workspace(workspace=workspace, file_path=file_path)
    timeline_file = _timeline_path(ws)
    filter_norm = normalize_file_path(file_path) if file_path is not None else None

    with ExclusiveFileLock(_ring_lock_path(ws)):
        entries = _read_timeline_unlocked(timeline_file)

    if filter_norm is not None:
        entries = [e for e in entries if e.get("file_path") == filter_norm]

    entries.reverse()
    if limit > 0:
        return entries[:limit]
    return entries


def undo_steps(
    steps: int = 1,
    file_path: Optional[Union[str, Path]] = None,
    workspace: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Losslessly roll back the latest N snapshots without touching Git index."""
    t0 = time.perf_counter()
    count = max(1, int(steps))
    ws = resolve_workspace(workspace=workspace, file_path=file_path)
    timeline_file = _timeline_path(ws)
    filter_norm = normalize_file_path(file_path) if file_path is not None else None

    with ExclusiveFileLock(_ring_lock_path(ws)):
        entries = _read_timeline_unlocked(timeline_file)
        if not entries:
            return {
                "ok": False,
                "reason": "Timeline is empty; nothing to undo.",
                "steps_requested": count,
                "steps_reverted": 0,
                "restored_files": [],
                "entries": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            }

        selected_indices: List[int] = []
        for idx in range(len(entries) - 1, -1, -1):
            item = entries[idx]
            if filter_norm is not None and item.get("file_path") != filter_norm:
                continue
            selected_indices.append(idx)
            if len(selected_indices) >= count:
                break

        if not selected_indices:
            return {
                "ok": False,
                "reason": f"No snapshots found matching {filter_norm}.",
                "steps_requested": count,
                "steps_reverted": 0,
                "restored_files": [],
                "entries": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            }

        # Apply snapshots in reverse chronological order (newest -> oldest).
        # Because each entry holds the exact pre-write content of that edit,
        # applying them newest-to-oldest leaves each touched file in the exact
        # state prior to the oldest reverted edit.
        reverted_entries: List[Dict[str, Any]] = []
        restored_files_map: Dict[str, Dict[str, Any]] = {}
        missing_blobs: List[str] = []

        for idx in selected_indices:
            snap = entries[idx]
            target_path = Path(str(snap["file_path"]))
            existed = bool(snap.get("existed", True))
            blob_sha = snap.get("blob_sha256")

            if not existed:
                if target_path.exists():
                    target_path.unlink()
                action = "deleted_new_file"
            else:
                data = load_blob_bytes(ws, str(blob_sha) if blob_sha else None)
                if data is None:
                    missing_blobs.append(str(snap.get("id", "unknown")))
                    continue
                _atomic_write_bytes(target_path, data)
                action = "restored"

            reverted_entries.append(snap)
            restored_files_map[str(target_path)] = {
                "file_path": str(target_path),
                "rel_path": snap.get("rel_path", str(target_path)),
                "action": action,
                "restored_sha256": blob_sha,
                "size_bytes": snap.get("size_bytes", 0),
                "snapshot_id": snap.get("id"),
            }

        reverted_set = {
            idx for idx in selected_indices if entries[idx] in reverted_entries
        }
        remaining = [e for i, e in enumerate(entries) if i not in reverted_set]
        _write_timeline_unlocked(timeline_file, remaining)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    ok = len(reverted_entries) > 0 and not missing_blobs
    reason = ""
    if missing_blobs:
        reason = f"Missing blob payloads for snapshots: {', '.join(missing_blobs)}"

    return {
        "ok": ok,
        "reason": reason,
        "steps_requested": count,
        "steps_reverted": len(reverted_entries),
        "remaining_snapshots": len(remaining),
        "restored_files": list(restored_files_map.values()),
        "entries": reverted_entries,
        "elapsed_ms": elapsed_ms,
    }
