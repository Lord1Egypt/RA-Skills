"""Schema-tolerant session log parsers (Claude Code, Codex, Cursor vscdb) & workspace entropy fallback."""

from __future__ import annotations

import fnmatch
import json
import os
import re
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

LOCKFILE_NAMES = frozenset({
    "pnpm-lock.yaml",
    "package-lock.json",
    "yarn.lock",
    "cargo.lock",
    "poetry.lock",
    "gemfile.lock",
    "composer.lock",
    "bun.lock",
    "bun.lockb",
    "uv.lock",
    "pipfile.lock",
    "flake.lock",
})

BLOAT_DIR_NAMES = frozenset({
    "node_modules",
    "dist",
    "build",
    "storybook-static",
    ".next",
    ".nuxt",
    ".svelte-kit",
    "target",
    "__pycache__",
    "coverage",
    ".turbo",
    ".parcel-cache",
    "vendor",
})

TEST_CMD_RE = re.compile(
    r"\b(pytest|jest|vitest|cargo\s+test|go\s+test|npm\s+test|pnpm\s+test|yarn\s+test|mvn|gradle|unittest|rspec)\b",
    re.IGNORECASE,
)

MINIFIED_RE = re.compile(r"(\.min\.(js|css|mjs)|bundle[^/]*\.js)$", re.IGNORECASE)
SOURCEMAP_RE = re.compile(r"\.map$", re.IGNORECASE)
HEAVY_DATA_EXTS = frozenset({".json", ".svg", ".csv", ".sql", ".log", ".har", ".xml"})


@dataclass
class ToolInjection:
    turn_index: int
    tool_name: str
    target: str
    command_or_arg: str
    payload_bytes: int
    estimated_tokens: int
    category: str
    is_waste: bool
    waste_reason: str = ""
    timestamp: Optional[str] = None
    has_slice: bool = False


@dataclass
class TurnRecord:
    turn_index: int
    timestamp: Optional[str] = None
    model: str = "claude-sonnet-4"
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_creation_tokens: int = 0
    is_compaction: bool = False
    injections: List[ToolInjection] = field(default_factory=list)

    @property
    def total_context_tokens(self) -> int:
        return self.input_tokens + self.cache_read_tokens + self.cache_creation_tokens


@dataclass
class SessionRecord:
    session_id: str
    source: str
    source_path: str
    model: str = "claude-sonnet-4"
    turns: List[TurnRecord] = field(default_factory=list)
    start_time: Optional[str] = None
    end_time: Optional[str] = None


@dataclass
class EntropyFinding:
    path: str
    size_bytes: int
    estimated_tokens: int
    category: str
    suggested_pattern: str
    ignored: bool = False


@dataclass
class WorkspaceEntropyReport:
    root_path: str
    findings: List[EntropyFinding] = field(default_factory=list)
    total_unignored_bytes: int = 0
    total_unignored_tokens: int = 0
    has_claudeignore: bool = False
    has_cursorignore: bool = False


def estimate_tokens_from_bytes(num_bytes: int) -> int:
    if num_bytes <= 0:
        return 0
    # Empirical average ~4 bytes per token for code/JSON/logs
    return max(1, (num_bytes + 3) // 4)


def _content_byte_size(content: Any) -> int:
    if content is None:
        return 0
    if isinstance(content, int):
        return max(0, content)
    if isinstance(content, str):
        return len(content.encode("utf-8", errors="replace"))
    if isinstance(content, list):
        total = 0
        for item in content:
            if isinstance(item, dict):
                if "payload_bytes" in item and isinstance(item["payload_bytes"], int):
                    total += max(0, item["payload_bytes"])
                elif "text" in item and isinstance(item["text"], str):
                    total += len(item["text"].encode("utf-8", errors="replace"))
                elif "content" in item:
                    total += _content_byte_size(item["content"])
                else:
                    total += len(json.dumps(item, ensure_ascii=False).encode("utf-8", errors="replace"))
            else:
                total += _content_byte_size(item)
        return total
    if isinstance(content, dict):
        if "payload_bytes" in content and isinstance(content["payload_bytes"], int):
            return max(0, content["payload_bytes"])
        return len(json.dumps(content, ensure_ascii=False).encode("utf-8", errors="replace"))
    return len(str(content).encode("utf-8", errors="replace"))


def classify_injection(
    tool_name: str,
    target: str,
    command_or_arg: str,
    payload_bytes: int,
    has_slice: bool = False,
) -> Tuple[str, bool, str]:
    """Classify a tool payload injection and determine whether it represents avoidable context waste."""
    t_lower = (tool_name or "").strip().lower()
    target_norm = (target or "").replace("\\", "/")
    basename = target_norm.rsplit("/", 1)[-1].lower() if target_norm else ""
    cmd_text = command_or_arg or target or ""

    if basename in LOCKFILE_NAMES or any(lf in cmd_text.lower() for lf in LOCKFILE_NAMES):
        return ("lockfile", True, "Full lockfile injected into context")

    if SOURCEMAP_RE.search(target_norm) or SOURCEMAP_RE.search(cmd_text):
        return ("sourcemap", True, "Generated sourcemap (.map) scanned into context")

    if MINIFIED_RE.search(target_norm) or "/dist/" in f"/{target_norm.lower()}/":
        if payload_bytes >= 8_192 or MINIFIED_RE.search(target_norm):
            return ("minified", True, "Minified or compiled bundle asset read into context")

    if t_lower in {"bash", "shell", "exec", "run_command", "terminal", "command"}:
        if TEST_CMD_RE.search(cmd_text) and payload_bytes >= 12_000:
            return ("test_log", True, "Unfiltered verbose test/build runner output flood")
        if payload_bytes >= 24_000:
            return ("bash_output", True, "Oversized shell stdout injected without head/tail filter")

    if t_lower in {"grep", "search", "ripgrep", "glob", "find", "list_dir"}:
        if payload_bytes >= 16_000:
            return ("grep_flood", True, "Unbounded search output flood")

    ext = Path(basename).suffix.lower() if basename else ""
    if ext in HEAVY_DATA_EXTS and payload_bytes >= 32_768 and not has_slice:
        return ("large_asset", True, f"Large raw {ext} payload read without slicing")

    if t_lower in {"read", "read_file", "view_file", "fileread"} and payload_bytes >= 32_768 and not has_slice:
        return ("large_file", True, "Oversized source file read in full without offset/limit")

    return ("normal", False, "")


def _extract_tool_target_and_slice(tool_name: str, args: Dict[str, Any]) -> Tuple[str, str, bool]:
    t_lower = (tool_name or "").lower()
    has_slice = any(
        args.get(k) is not None
        for k in ("offset", "limit", "start_line", "end_line", "StartLine", "EndLine", "line_range")
    )
    if t_lower in {"read", "read_file", "view_file", "fileread"}:
        fp = str(args.get("file_path") or args.get("path") or args.get("target_file") or args.get("Path") or "")
        return (fp or "<unknown-file>", fp, has_slice)
    if t_lower in {"bash", "shell", "exec", "run_command", "terminal", "command"}:
        cmd = str(args.get("command") or args.get("cmd") or args.get("CommandLine") or "")
        short_cmd = cmd.strip().splitlines()[0][:72] if cmd.strip() else "<shell>"
        return (short_cmd, cmd, has_slice)
    if t_lower in {"grep", "search", "ripgrep", "glob", "find"}:
        pat = str(args.get("pattern") or args.get("query") or args.get("path") or "<search>")
        target_p = str(args.get("path") or pat)
        return (target_p, f"{pat} {target_p}".strip(), has_slice)
    # Generic fallback
    for key in ("file_path", "path", "command", "pattern", "query", "target"):
        if args.get(key):
            val = str(args[key])
            return (val[:80], val, has_slice)
    return (tool_name or "<tool>", "", has_slice)


def _extract_usage_dict(obj: Dict[str, Any]) -> Optional[Dict[str, int]]:
    """Extract normalized token usage counts from heterogeneous JSONL schemas."""
    candidates: List[Any] = [
        obj.get("usage"),
        (obj.get("message") or {}).get("usage") if isinstance(obj.get("message"), dict) else None,
        (obj.get("payload") or {}).get("usage") if isinstance(obj.get("payload"), dict) else None,
    ]
    # Codex event_msg token_count schema
    payload = obj.get("payload")
    if isinstance(payload, dict) and isinstance(payload.get("info"), dict):
        info = payload["info"]
        candidates.append(info.get("last_token_usage"))
        candidates.append(info.get("total_token_usage"))

    for u in candidates:
        if not isinstance(u, dict):
            continue
        inp = int(u.get("input_tokens") or u.get("prompt_tokens") or 0)
        out = int(u.get("output_tokens") or u.get("completion_tokens") or 0)
        cache_read = int(
            u.get("cache_read_input_tokens")
            or u.get("cached_input_tokens")
            or u.get("cached_tokens")
            or (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
            or 0
        )
        cache_create = int(
            u.get("cache_creation_input_tokens")
            or u.get("cache_write_input_tokens")
            or 0
        )
        if inp > 0 or out > 0 or cache_read > 0 or cache_create > 0:
            return {
                "input_tokens": inp,
                "output_tokens": out,
                "cache_read_tokens": cache_read,
                "cache_creation_tokens": cache_create,
            }
    return None


def _detect_source_kind(path: Path, first_records: List[Dict[str, Any]]) -> str:
    p_str = str(path).replace("\\", "/").lower()
    if "/.claude/" in p_str:
        return "claude_code"
    if "/.codex/" in p_str:
        return "codex"
    for rec in first_records[:5]:
        if rec.get("type") in {"response_item", "event_msg", "session_meta"}:
            return "codex"
        if rec.get("type") in {"assistant", "user", "system"} and isinstance(rec.get("message"), dict):
            return "claude_code"
    return "jsonl"


def parse_jsonl_session(path: Path) -> SessionRecord:
    """Parse a Claude Code, Codex, or generic JSONL session file tolerantly."""
    session_id = path.stem
    raw_records: List[Dict[str, Any]] = []

    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                stripped = line.strip()
                if not stripped:
                    continue
                try:
                    item = json.loads(stripped)
                    if isinstance(item, dict):
                        raw_records.append(item)
                except Exception:
                    # Tolerate truncated / malformed lines
                    continue
    except OSError:
        return SessionRecord(session_id=session_id, source="jsonl", source_path=str(path))

    source_kind = _detect_source_kind(path, raw_records)
    turns: List[TurnRecord] = []
    pending_tools: Dict[str, Tuple[int, str, str, str, bool]] = {}
    current_model = "claude-sonnet-4"
    start_ts: Optional[str] = None
    end_ts: Optional[str] = None
    pending_compaction = False

    def _ensure_turn_for_injection(target_turn_idx: int, ts: Optional[str]) -> TurnRecord:
        if 0 <= target_turn_idx < len(turns):
            return turns[target_turn_idx]
        if turns:
            return turns[-1]
        t = TurnRecord(turn_index=0, timestamp=ts, model=current_model)
        turns.append(t)
        return t

    for rec in raw_records:
        ts = rec.get("timestamp") or rec.get("ts") or rec.get("created_at")
        if isinstance(ts, str):
            if start_ts is None:
                start_ts = ts
            end_ts = ts

        if isinstance(rec.get("sessionId"), str) and rec["sessionId"]:
            session_id = rec["sessionId"]
        elif isinstance(rec.get("session_id"), str) and rec["session_id"]:
            session_id = rec["session_id"]

        # Extract model if available
        msg_obj = rec.get("message") if isinstance(rec.get("message"), dict) else {}
        model_val = rec.get("model") or msg_obj.get("model")
        if not model_val and isinstance(rec.get("payload"), dict):
            model_val = rec["payload"].get("model")
        if isinstance(model_val, str) and model_val.strip():
            current_model = model_val.strip()

        # Check explicit compaction markers
        rec_type = str(rec.get("type") or rec.get("event") or "").lower()
        subtype = str(rec.get("subtype") or "").lower()
        if (
            rec.get("is_compaction") is True
            or rec_type in {"compaction", "compact", "summary", "compact_boundary"}
            or subtype in {"compact_boundary", "compaction", "auto_compact"}
        ):
            if turns and not _extract_usage_dict(rec):
                pending_compaction = True

        # Handle Codex response_item tool calls & outputs
        payload = rec.get("payload") if isinstance(rec.get("payload"), dict) else None
        if rec_type == "response_item" and payload is not None:
            p_type = str(payload.get("type") or "").lower()
            if p_type == "function_call":
                call_id = str(payload.get("call_id") or payload.get("id") or f"call_{len(pending_tools)}")
                t_name = str(payload.get("name") or "tool")
                raw_args = payload.get("arguments")
                if isinstance(raw_args, str):
                    try:
                        args_dict = json.loads(raw_args)
                        if not isinstance(args_dict, dict):
                            args_dict = {"raw": raw_args}
                    except Exception:
                        args_dict = {"raw": raw_args}
                elif isinstance(raw_args, dict):
                    args_dict = raw_args
                else:
                    args_dict = {}
                target, cmd_str, has_slice = _extract_tool_target_and_slice(t_name, args_dict)
                pending_tools[call_id] = (max(0, len(turns) - 1), t_name, target, cmd_str, has_slice)
                continue
            if p_type == "function_call_output":
                call_id = str(payload.get("call_id") or "")
                out_bytes = _content_byte_size(payload.get("output"))
                if call_id in pending_tools:
                    t_idx, t_name, target, cmd_str, has_slice = pending_tools.pop(call_id)
                else:
                    t_idx, t_name, target, cmd_str, has_slice = (max(0, len(turns) - 1), "tool", "<output>", "", False)
                cat, is_waste, reason = classify_injection(t_name, target, cmd_str, out_bytes, has_slice=has_slice)
                host_turn = _ensure_turn_for_injection(t_idx, ts if isinstance(ts, str) else None)
                host_turn.injections.append(
                    ToolInjection(
                        turn_index=host_turn.turn_index,
                        tool_name=t_name,
                        target=target,
                        command_or_arg=cmd_str,
                        payload_bytes=out_bytes,
                        estimated_tokens=estimate_tokens_from_bytes(out_bytes),
                        category=cat,
                        is_waste=is_waste,
                        waste_reason=reason,
                        timestamp=ts if isinstance(ts, str) else None,
                        has_slice=has_slice,
                    )
                )
                continue

        # Usage => create a new TurnRecord
        usage = _extract_usage_dict(rec)
        created_turn: Optional[TurnRecord] = None
        if usage is not None:
            turn_idx = len(turns)
            is_comp = bool(rec.get("is_compaction") or pending_compaction)
            pending_compaction = False
            created_turn = TurnRecord(
                turn_index=turn_idx,
                timestamp=ts if isinstance(ts, str) else None,
                model=current_model,
                input_tokens=usage["input_tokens"],
                output_tokens=usage["output_tokens"],
                cache_read_tokens=usage["cache_read_tokens"],
                cache_creation_tokens=usage["cache_creation_tokens"],
                is_compaction=is_comp,
            )
            turns.append(created_turn)

        # Compact schema: inline tool_events / injections
        inline_events = rec.get("tool_events") or rec.get("injections")
        if isinstance(inline_events, list):
            host_turn = created_turn if created_turn is not None else _ensure_turn_for_injection(len(turns) - 1, ts if isinstance(ts, str) else None)
            for ev in inline_events:
                if not isinstance(ev, dict):
                    continue
                t_name = str(ev.get("tool_name") or ev.get("name") or "tool")
                args_dict = ev.get("tool_input") or ev.get("input") or ev
                target = str(ev.get("target") or "")
                cmd_str = str(ev.get("command") or target)
                has_slice = bool(ev.get("has_slice", False))
                if not target and isinstance(args_dict, dict):
                    target, cmd_str, has_slice = _extract_tool_target_and_slice(t_name, args_dict)
                p_bytes = int(ev.get("payload_bytes") or _content_byte_size(ev.get("content")))
                est_tok = int(ev.get("estimated_tokens") or estimate_tokens_from_bytes(p_bytes))
                cat, is_waste, reason = classify_injection(t_name, target, cmd_str, p_bytes, has_slice=has_slice)
                host_turn.injections.append(
                    ToolInjection(
                        turn_index=host_turn.turn_index,
                        tool_name=t_name,
                        target=target,
                        command_or_arg=cmd_str,
                        payload_bytes=p_bytes,
                        estimated_tokens=est_tok,
                        category=cat,
                        is_waste=is_waste,
                        waste_reason=reason,
                        timestamp=ts if isinstance(ts, str) else None,
                        has_slice=has_slice,
                    )
                )

        # Claude Code message.content blocks: tool_use and tool_result
        content_blocks = msg_obj.get("content") if isinstance(msg_obj.get("content"), list) else rec.get("content")
        if isinstance(content_blocks, list):
            for blk in content_blocks:
                if not isinstance(blk, dict):
                    continue
                b_type = str(blk.get("type") or "").lower()
                if b_type == "tool_use":
                    tid = str(blk.get("id") or f"tu_{len(pending_tools)}")
                    t_name = str(blk.get("name") or "tool")
                    t_inp = blk.get("input") if isinstance(blk.get("input"), dict) else {}
                    target, cmd_str, has_slice = _extract_tool_target_and_slice(t_name, t_inp)
                    t_idx = created_turn.turn_index if created_turn is not None else max(0, len(turns) - 1)
                    pending_tools[tid] = (t_idx, t_name, target, cmd_str, has_slice)
                elif b_type == "tool_result":
                    tid = str(blk.get("tool_use_id") or "")
                    if "payload_bytes" in blk and isinstance(blk["payload_bytes"], int):
                        p_bytes = max(0, blk["payload_bytes"])
                    else:
                        p_bytes = _content_byte_size(blk.get("content"))
                    if tid in pending_tools:
                        t_idx, t_name, target, cmd_str, has_slice = pending_tools.pop(tid)
                    else:
                        t_idx, t_name, target, cmd_str, has_slice = (max(0, len(turns) - 1), "tool", "<tool_result>", "", False)
                    raw_content = blk.get("content")
                    is_vision_image = (
                        Path(target).suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".heic"}
                        or (
                            isinstance(raw_content, list)
                            and any(isinstance(c, dict) and str(c.get("type", "")).lower() == "image" for c in raw_content)
                        )
                    )
                    if is_vision_image:
                        # Vision API bills images by tile resolution (~1,600 tok), NOT raw base64 byte length
                        est_tok = int(blk.get("estimated_tokens") or 1600)
                        cat, is_waste, reason = ("vision_image", False, "Image billed by vision tiles (~1.6k tok)")
                    else:
                        est_tok = int(blk.get("estimated_tokens") or estimate_tokens_from_bytes(p_bytes))
                        cat, is_waste, reason = classify_injection(t_name, target, cmd_str, p_bytes, has_slice=has_slice)
                    host_turn = _ensure_turn_for_injection(t_idx, ts if isinstance(ts, str) else None)
                    host_turn.injections.append(
                        ToolInjection(
                            turn_index=host_turn.turn_index,
                            tool_name=t_name,
                            target=target,
                            command_or_arg=cmd_str,
                            payload_bytes=p_bytes,
                            estimated_tokens=est_tok,
                            category=cat,
                            is_waste=is_waste,
                            waste_reason=reason,
                            timestamp=ts if isinstance(ts, str) else None,
                            has_slice=has_slice,
                        )
                    )

    return SessionRecord(
        session_id=session_id,
        source=source_kind,
        source_path=str(path),
        model=current_model,
        turns=turns,
        start_time=start_ts,
        end_time=end_ts,
    )


def parse_cursor_vscdb(db_path: Path, max_rows: int = 200) -> List[SessionRecord]:
    """Read-only probe of Cursor state.vscdb SQLite store to estimate composer/chat token sessions."""
    if not db_path.is_file():
        return []
    sessions: List[SessionRecord] = []
    conn: Optional[sqlite3.Connection] = None
    try:
        # Strict read-only SQLite URI so we never mutate or lock Cursor's live database
        uri = f"file:{db_path.as_posix()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=0.5)
        cur = conn.cursor()
        tables = {row[0] for row in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        table_name = "ItemTable" if "ItemTable" in tables else ("cursorDiskKV" if "cursorDiskKV" in tables else None)
        if not table_name:
            return []

        rows = cur.execute(
            f"SELECT key, value FROM {table_name} "
            "WHERE key LIKE '%composer%' OR key LIKE '%aichat%' OR key LIKE '%chatdata%' "
            "LIMIT ?",
            (max_rows,),
        ).fetchall()

        for key, raw_val in rows:
            if not raw_val:
                continue
            text = raw_val.decode("utf-8", errors="replace") if isinstance(raw_val, (bytes, bytearray)) else str(raw_val)
            try:
                data = json.loads(text)
            except Exception:
                continue
            if not isinstance(data, dict):
                continue

            # Extract conversation bubbles/tabs heuristically
            conv_list = data.get("allComposers") or data.get("tabs") or data.get("conversation") or [data]
            if not isinstance(conv_list, list):
                conv_list = [data]
            for idx, conv in enumerate(conv_list):
                if not isinstance(conv, dict):
                    continue
                bubbles = conv.get("bubbles") or conv.get("messages") or []
                if not isinstance(bubbles, list) or not bubbles:
                    continue
                turns: List[TurnRecord] = []
                running_ctx = 0
                for b_idx, bubble in enumerate(bubbles):
                    if not isinstance(bubble, dict):
                        continue
                    b_text = str(bubble.get("text") or bubble.get("rawText") or bubble.get("content") or "")
                    b_bytes = len(b_text.encode("utf-8", errors="replace"))
                    b_toks = estimate_tokens_from_bytes(b_bytes)
                    running_ctx += b_toks
                    is_ai = str(bubble.get("type") or bubble.get("role") or "").lower() in {"ai", "assistant", "2"}
                    turns.append(
                        TurnRecord(
                            turn_index=b_idx,
                            model=str(conv.get("model") or "claude-sonnet-4"),
                            input_tokens=b_toks if not is_ai else max(100, running_ctx // 10),
                            output_tokens=b_toks if is_ai else 0,
                            cache_read_tokens=max(0, running_ctx - b_toks) if b_idx > 0 else 0,
                        )
                    )
                if turns:
                    cid = str(conv.get("composerId") or conv.get("id") or f"{key}_{idx}")
                    sessions.append(
                        SessionRecord(
                            session_id=f"cursor:{cid[:24]}",
                            source="cursor_vscdb",
                            source_path=str(db_path),
                            model=turns[-1].model,
                            turns=turns,
                        )
                    )
    except Exception:
        return []
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
    return sessions


def _default_cursor_vscdb_paths(home: Path) -> List[Path]:
    candidates = [
        home / "Library" / "Application Support" / "Cursor" / "User" / "globalStorage" / "state.vscdb",
        home / ".config" / "Cursor" / "User" / "globalStorage" / "state.vscdb",
    ]
    appdata = os.environ.get("APPDATA")
    if appdata:
        candidates.append(Path(appdata) / "Cursor" / "User" / "globalStorage" / "state.vscdb")
    return [p for p in candidates if p.is_file()]


def discover_sessions(
    days: int = 7,
    home: Optional[Path] = None,
    include_cursor: bool = True,
    max_files: int = 200,
) -> List[SessionRecord]:
    """Discover local Claude Code, Codex, and Cursor session logs modified within `days`."""
    base_home = home or Path.home()
    cutoff = time.time() - max(1, days) * 86400.0
    jsonl_files: List[Tuple[float, Path]] = []

    search_roots = [
        base_home / ".claude" / "projects",
        base_home / ".codex" / "sessions",
    ]
    per_source_cap = max(20, max_files // max(1, len(search_roots)))
    for root in search_roots:
        if not root.is_dir():
            continue
        source_files: List[Tuple[float, Path]] = []
        for dirpath, _dirnames, filenames in os.walk(root):
            for fname in filenames:
                if not fname.endswith(".jsonl"):
                    continue
                fpath = Path(dirpath) / fname
                try:
                    mtime = fpath.stat().st_mtime
                except OSError:
                    continue
                if mtime >= cutoff:
                    source_files.append((mtime, fpath))
        source_files.sort(key=lambda item: item[0], reverse=True)
        jsonl_files.extend(source_files[:per_source_cap])

    jsonl_files.sort(key=lambda item: item[0], reverse=True)
    sessions: List[SessionRecord] = []
    for _mtime, fpath in jsonl_files[:max_files]:
        sess = parse_jsonl_session(fpath)
        if sess.turns:
            sessions.append(sess)

    if include_cursor:
        for db_path in _default_cursor_vscdb_paths(base_home):
            try:
                if db_path.stat().st_mtime >= cutoff:
                    sessions.extend(parse_cursor_vscdb(db_path))
            except OSError:
                continue

    return sessions


def _load_ignore_patterns(root: Path) -> Tuple[List[str], bool, bool]:
    patterns: List[str] = []
    has_claude = (root / ".claudeignore").is_file()
    has_cursor = (root / ".cursorignore").is_file()
    for fname in (".claudeignore", ".cursorignore"):
        fp = root / fname
        if not fp.is_file():
            continue
        try:
            with fp.open("r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    stripped = line.strip()
                    if stripped and not stripped.startswith("#"):
                        patterns.append(stripped)
        except OSError:
            continue
    return patterns, has_claude, has_cursor


def _matches_ignore(rel_posix: str, is_dir: bool, patterns: Sequence[str]) -> bool:
    parts = rel_posix.split("/")
    basename = parts[-1]
    for pat in patterns:
        norm = pat.strip().lstrip("/")
        if not norm:
            continue
        dir_only = norm.endswith("/")
        clean = norm.rstrip("/")
        if dir_only:
            if clean in parts:
                return True
            if is_dir and fnmatch.fnmatch(rel_posix, clean):
                return True
        else:
            if fnmatch.fnmatch(rel_posix, clean) or fnmatch.fnmatch(basename, clean):
                return True
            if clean in parts:
                return True
    return False


def _dir_size_bounded(dir_path: Path, max_entries: int = 2000) -> int:
    total = 0
    seen = 0
    for dp, _dns, fns in os.walk(dir_path):
        for fn in fns:
            seen += 1
            if seen > max_entries:
                return total
            try:
                total += (Path(dp) / fn).stat().st_size
            except OSError:
                continue
    return total


def analyze_workspace_entropy(root: Path, max_files: int = 5000) -> WorkspaceEntropyReport:
    """Fallback static workspace entropy scan when no session logs are found."""
    root = root.resolve()
    patterns, has_claude, has_cursor = _load_ignore_patterns(root)
    findings: List[EntropyFinding] = []
    scanned = 0

    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        # Never walk into .git
        if ".git" in dirnames:
            dirnames.remove(".git")

        # Identify high-bloat directories and avoid descending into them
        pruned: List[str] = []
        for dname in list(dirnames):
            if dname in BLOAT_DIR_NAMES:
                full_d = Path(dirpath) / dname
                rel_p = (rel_dir / dname).as_posix() if str(rel_dir) != "." else dname
                size_b = _dir_size_bounded(full_d)
                ignored = _matches_ignore(rel_p, is_dir=True, patterns=patterns)
                findings.append(
                    EntropyFinding(
                        path=f"{rel_p}/",
                        size_bytes=size_b,
                        estimated_tokens=estimate_tokens_from_bytes(size_b),
                        category="bloat_dir",
                        suggested_pattern=f"{dname}/",
                        ignored=ignored,
                    )
                )
                pruned.append(dname)
        for dname in pruned:
            dirnames.remove(dname)

        for fname in filenames:
            scanned += 1
            if scanned > max_files:
                break
            fpath = Path(dirpath) / fname
            rel_p = (rel_dir / fname).as_posix() if str(rel_dir) != "." else fname
            try:
                size_b = fpath.stat().st_size
            except OSError:
                continue

            fname_lower = fname.lower()
            category: Optional[str] = None
            suggested = fname

            if fname_lower in LOCKFILE_NAMES:
                category = "lockfile"
                suggested = fname
            elif SOURCEMAP_RE.search(fname_lower):
                category = "sourcemap"
                suggested = "*.map"
            elif MINIFIED_RE.search(fname_lower):
                category = "minified"
                suggested = "*.min.js" if fname_lower.endswith(".js") else "*.min.css"
            elif fpath.suffix.lower() in HEAVY_DATA_EXTS and size_b >= 102_400:
                category = "large_asset"
                suggested = rel_p

            if category is not None:
                ignored = _matches_ignore(rel_p, is_dir=False, patterns=patterns)
                findings.append(
                    EntropyFinding(
                        path=rel_p,
                        size_bytes=size_b,
                        estimated_tokens=estimate_tokens_from_bytes(size_b),
                        category=category,
                        suggested_pattern=suggested,
                        ignored=ignored,
                    )
                )
        if scanned > max_files:
            break

    findings.sort(key=lambda f: (f.ignored, -f.size_bytes))
    unignored_bytes = sum(f.size_bytes for f in findings if not f.ignored)
    unignored_tokens = sum(f.estimated_tokens for f in findings if not f.ignored)

    return WorkspaceEntropyReport(
        root_path=str(root),
        findings=findings,
        total_unignored_bytes=unignored_bytes,
        total_unignored_tokens=unignored_tokens,
        has_claudeignore=has_claude,
        has_cursorignore=has_cursor,
    )
