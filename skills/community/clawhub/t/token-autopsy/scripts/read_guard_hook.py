#!/usr/bin/env python3
"""PreToolUse Read-Guard Hook: blocks oversized/generated full reads and returns AST line-range skeleton."""

from __future__ import annotations

import ast
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Ensure hardfence repo root and scripts dir are importable when invoked directly as a hook script
_SCRIPTS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPTS_DIR.parents[2]
for _p in (str(_REPO_ROOT), str(_SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from core.hook_io import EXIT_ALLOW, EXIT_BLOCK, emit_hook_decision, read_hook_payload
from core.safe_runner import run_fail_open
from log_parsers import LOCKFILE_NAMES, MINIFIED_RE, SOURCEMAP_RE, estimate_tokens_from_bytes

DEFAULT_MAX_READ_BYTES = 32_768  # 32 KB
MAX_SKELETON_CHARS = 1_650  # Strictly < 500 tokens including wrapper instructions

READ_TOOL_NAMES = frozenset({
    "read",
    "read_file",
    "view_file",
    "fileread",
    "cat",
})

# Lightweight regex extractors for TS/JS/Go/Rust
JS_TS_SYMBOL_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?:export\s+)?(?:default\s+)?(?:declare\s+)?"
    r"(?:"
    r"(?P<kind>class|interface|type|enum)\s+(?P<name>[A-Za-z_$][\w$]*)"
    r"|(?:async\s+)?(?P<fkind>function)\s*\*?\s*(?P<fname>[A-Za-z_$][\w$]*)\s*\((?P<fargs>[^)]*)\)"
    r"|(?:const|let|var)\s+(?P<cname>[A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?\((?P<cargs>[^)]*)\)\s*(?::[^=]+)?=>"
    r"|(?:public|private|protected|static|readonly|async|\s)+(?P<mname>[A-Za-z_$][\w$]*)\s*\((?P<margs>[^)]*)\)\s*(?::[^{;]+)?\{"
    r")"
)

GO_SYMBOL_RE = re.compile(
    r"^(?:"
    r"func\s+(?:\((?P<recv>[^)]+)\)\s+)?(?P<fname>[A-Za-z_]\w*)\s*\((?P<fargs>[^)]*)\)"
    r"|type\s+(?P<tname>[A-Za-z_]\w*)\s+(?P<tkind>struct|interface)\b"
    r")"
)

RUST_SYMBOL_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:unsafe\s+)?"
    r"(?:"
    r"fn\s+(?P<fname>[A-Za-z_]\w*)(?:<[^>]*>)?\s*\((?P<fargs>[^)]*)\)"
    r"|(?P<tkind>struct|enum|trait)\s+(?P<tname>[A-Za-z_]\w*)"
    r"|impl(?:<[^>]*>)?\s+(?P<iname>[A-Za-z_][\w:<> ]*)\{"
    r")"
)

PY_FALLBACK_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?P<kind>class|async\s+def|def)\s+(?P<name>[A-Za-z_]\w*)\s*(?P<sig>\([^)]*\))?"
)


def get_max_read_bytes() -> int:
    raw = os.environ.get("HARDFENCE_MAX_READ_BYTES", "").strip()
    if raw:
        try:
            val = int(raw)
            if val > 0:
                return val
        except ValueError:
            pass
    return DEFAULT_MAX_READ_BYTES


def _truncate_sig(sig: str, max_len: int = 44) -> str:
    clean = " ".join(sig.split())
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 1] + "…"


def _format_py_args(args: ast.arguments) -> str:
    parts: List[str] = []
    for arg in getattr(args, "posonlyargs", []):
        parts.append(arg.arg)
    for arg in args.args:
        parts.append(arg.arg)
    if args.vararg:
        parts.append(f"*{args.vararg.arg}")
    for arg in args.kwonlyargs:
        parts.append(arg.arg)
    if args.kwarg:
        parts.append(f"**{args.kwarg.arg}")
    return _truncate_sig(", ".join(parts), 48)


def _extract_python_ast_skeleton(source: str) -> List[str]:
    tree = ast.parse(source)
    entries: List[str] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            start = getattr(node, "lineno", 1)
            end = getattr(node, "end_lineno", start)
            entries.append(f"class {node.name} [L{start}-L{end}]")
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    c_start = getattr(child, "lineno", start)
                    c_end = getattr(child, "end_lineno", c_start)
                    prefix = "async def" if isinstance(child, ast.AsyncFunctionDef) else "def"
                    sig = _format_py_args(child.args)
                    entries.append(f"  {prefix} {child.name}({sig}) [L{c_start}-L{c_end}]")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = getattr(node, "lineno", 1)
            end = getattr(node, "end_lineno", start)
            prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
            sig = _format_py_args(node.args)
            entries.append(f"{prefix} {node.name}({sig}) [L{start}-L{end}]")
    return entries


def _estimate_block_end_brace(lines: List[str], start_idx: int) -> int:
    depth = 0
    seen_open = False
    max_scan = min(len(lines), start_idx + 400)
    for i in range(start_idx, max_scan):
        ln = lines[i]
        for ch in ln:
            if ch == "{":
                depth += 1
                seen_open = True
            elif ch == "}":
                depth -= 1
                if seen_open and depth <= 0:
                    return i + 1
    return min(len(lines), start_idx + 1)


def _extract_regex_skeleton(source: str, ext: str) -> List[str]:
    lines = source.splitlines()
    raw_items: List[Tuple[int, int, str]] = []  # (start_line, end_line, label)

    if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        for idx, line in enumerate(lines):
            m = JS_TS_SYMBOL_RE.match(line)
            if not m:
                continue
            indent = "  " if len(m.group("indent") or "") >= 2 else ""
            if m.group("kind") and m.group("name"):
                label = f"{indent}{m.group('kind')} {m.group('name')}"
            elif m.group("fname"):
                label = f"{indent}function {m.group('fname')}({_truncate_sig(m.group('fargs') or '', 36)})"
            elif m.group("cname"):
                label = f"{indent}const {m.group('cname')} = ({_truncate_sig(m.group('cargs') or '', 36)}) =>"
            elif m.group("mname") and m.group("mname") not in {"if", "for", "while", "switch", "catch"}:
                label = f"  {m.group('mname')}({_truncate_sig(m.group('margs') or '', 36)})"
            else:
                continue
            end_ln = _estimate_block_end_brace(lines, idx)
            raw_items.append((idx + 1, end_ln, label))
    elif ext == ".go":
        for idx, line in enumerate(lines):
            m = GO_SYMBOL_RE.match(line)
            if not m:
                continue
            if m.group("fname"):
                recv = f"({m.group('recv').strip()}) " if m.group("recv") else ""
                label = f"func {recv}{m.group('fname')}({_truncate_sig(m.group('fargs') or '', 36)})"
            else:
                label = f"type {m.group('tname')} {m.group('tkind')}"
            end_ln = _estimate_block_end_brace(lines, idx)
            raw_items.append((idx + 1, end_ln, label))
    elif ext == ".rs":
        for idx, line in enumerate(lines):
            m = RUST_SYMBOL_RE.match(line)
            if not m:
                continue
            indent = "  " if len(m.group("indent") or "") >= 2 else ""
            if m.group("fname"):
                label = f"{indent}fn {m.group('fname')}({_truncate_sig(m.group('fargs') or '', 36)})"
            elif m.group("tname"):
                label = f"{indent}{m.group('tkind')} {m.group('tname')}"
            elif m.group("iname"):
                label = f"{indent}impl {m.group('iname').strip()}"
            else:
                continue
            end_ln = _estimate_block_end_brace(lines, idx)
            raw_items.append((idx + 1, end_ln, label))
    elif ext == ".py":
        # Regex fallback if Python AST fails on syntax error
        starts: List[Tuple[int, str]] = []
        for idx, line in enumerate(lines):
            m = PY_FALLBACK_RE.match(line)
            if not m:
                continue
            indent = "  " if len(m.group("indent") or "") >= 2 else ""
            sig = _truncate_sig(m.group("sig") or "", 40)
            starts.append((idx + 1, f"{indent}{m.group('kind')} {m.group('name')}{sig}"))
        for i, (s_ln, label) in enumerate(starts):
            e_ln = (starts[i + 1][0] - 1) if (i + 1 < len(starts)) else len(lines)
            raw_items.append((s_ln, max(s_ln, e_ln), label))

    return [f"{label} [L{s}-L{e}]" for s, e, label in raw_items]


def extract_code_skeleton(path: Path, max_chars: int = MAX_SKELETON_CHARS) -> Tuple[str, int, int]:
    """Extract a compact (<500 tokens) symbol + line-range skeleton for a source file."""
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ("", 0, 0)

    total_lines = source.count("\n") + (1 if source and not source.endswith("\n") else 0)
    ext = path.suffix.lower()
    entries: List[str] = []

    if ext == ".py":
        try:
            entries = _extract_python_ast_skeleton(source)
        except SyntaxError:
            entries = _extract_regex_skeleton(source, ".py")
    elif ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs"}:
        entries = _extract_regex_skeleton(source, ext)

    if not entries:
        return ("", total_lines, 0)

    kept: List[str] = []
    used = 0
    for idx, entry in enumerate(entries):
        line = f"  {entry}"
        if used + len(line) + 1 > max_chars - 64:
            remaining = len(entries) - idx
            kept.append(f"  ... (+{remaining} more symbols; use Grep to locate specific definitions)")
            break
        kept.append(line)
        used += len(line) + 1

    return ("\n".join(kept), total_lines, len(entries))


def _is_minified_content(path: Path) -> bool:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            chunk = fh.read(8192)
        if not chunk:
            return False
        lines = chunk.splitlines()
        return bool(lines) and max(len(ln) for ln in lines) >= 1800
    except OSError:
        return False


def classify_guard_violation(path: Path, size_bytes: int, max_bytes: int) -> Optional[Tuple[str, str]]:
    """Return (violation_kind, human_reason) if full read should be blocked, else None."""
    name_lower = path.name.lower()
    posix_str = path.as_posix().lower()

    if name_lower in LOCKFILE_NAMES:
        return ("lockfile", f"Lockfile `{path.name}` ({size_bytes:,} B) causes severe context snowball waste")
    if SOURCEMAP_RE.search(name_lower):
        return ("sourcemap", f"Generated sourcemap `{path.name}` ({size_bytes:,} B) should never be read in full")
    if MINIFIED_RE.search(name_lower) or (
        path.suffix.lower() in {".js", ".css", ".mjs"} and size_bytes > 8_192 and _is_minified_content(path)
    ):
        return ("minified", f"Minified bundle `{path.name}` ({size_bytes:,} B) explodes token count")
    if size_bytes > max_bytes:
        return (
            "oversized",
            f"File `{path.name}` is {size_bytes:,} B (> {max_bytes:,} B limit) without offset/limit",
        )
    return None


def evaluate_read_request(
    payload: Dict[str, Any],
    max_bytes: Optional[int] = None,
) -> Tuple[bool, str, Dict[str, Any]]:
    """Evaluate a PreToolUse hook payload; return (blocked, message, details)."""
    if not isinstance(payload, dict) or not payload:
        return (False, "", {})

    tool_name = str(payload.get("tool_name") or payload.get("tool") or "").strip().lower()
    if tool_name and tool_name not in READ_TOOL_NAMES:
        return (False, "", {"tool_name": tool_name, "skipped": True})

    tool_input = payload.get("tool_input") or payload.get("input") or {}
    if not isinstance(tool_input, dict):
        return (False, "", {})

    raw_path = (
        tool_input.get("file_path")
        or tool_input.get("path")
        or tool_input.get("target_file")
        or tool_input.get("Path")
    )
    if not raw_path or not isinstance(raw_path, str):
        return (False, "", {})

    # Allow immediately if caller already requested a line slice
    has_slice = any(
        tool_input.get(k) is not None
        for k in ("offset", "limit", "start_line", "end_line", "StartLine", "EndLine", "line_range")
    )
    if has_slice:
        return (False, "", {"file_path": raw_path, "sliced": True})

    target = Path(raw_path).expanduser()
    if not target.is_file():
        return (False, "", {"file_path": raw_path, "exists": False})

    try:
        size_bytes = target.stat().st_size
    except OSError:
        return (False, "", {})

    limit_bytes = max_bytes if max_bytes is not None else get_max_read_bytes()
    violation = classify_guard_violation(target, size_bytes, limit_bytes)
    if violation is None:
        return (False, "", {"file_path": raw_path, "size_bytes": size_bytes})

    kind, summary = violation
    est_tokens = estimate_tokens_from_bytes(size_bytes)
    details: Dict[str, Any] = {
        "violation": kind,
        "file_path": str(target),
        "size_bytes": size_bytes,
        "estimated_tokens": est_tokens,
        "max_bytes": limit_bytes,
    }

    if kind in {"lockfile", "sourcemap", "minified"}:
        msg = (
            f"[hardfence/token-autopsy] BLOCKED full Read of `{target.name}` (~{est_tokens:,} tokens).\n"
            f"Reason: {summary}.\n"
            f"Action: Do NOT read this generated artifact into context. "
            f"Use Grep for targeted lookup (e.g. package version) or add `{target.name}` to .claudeignore/.cursorignore."
        )
        return (True, msg, details)

    # Oversized source file: extract AST / regex symbol skeleton (<500 tokens)
    skeleton, total_lines, symbol_count = extract_code_skeleton(target)
    skeleton_tokens = max(0, int(len(skeleton.encode("utf-8")) / 3.7))
    details["skill"] = "token-autopsy"
    details["total_lines"] = total_lines
    details["symbol_count"] = symbol_count
    details["tokens_saved"] = max(0, est_tokens - skeleton_tokens)
    details["bytes_saved"] = max(0, size_bytes - len(skeleton.encode("utf-8")))

    header = (
        f"[hardfence/token-autopsy] BLOCKED full Read of `{target.name}` "
        f"({size_bytes:,} B, {total_lines} lines, ~{est_tokens:,} tokens > {limit_bytes:,} B guard).\n"
        f"Reason: Reading full oversized files causes exponential token replay across turns.\n"
    )
    if skeleton:
        body = f"AST/Symbol Skeleton ({symbol_count} symbols):\n{skeleton}\n"
    else:
        body = f"No code symbols extracted ({total_lines} lines). Use Grep to find exact line numbers first.\n"

    footer = (
        f"Action: Re-issue Read with explicit `offset` and `limit` for the exact line range needed "
        f"(e.g. offset=1, limit=120)."
    )
    return (True, header + body + footer, details)


def run_hook(raw_text: Optional[str] = None, as_json: bool = False) -> int:
    """Execute the read guard hook wrapped in fail-open watchdog."""

    def _inner() -> int:
        payload = read_hook_payload(raw_text)
        blocked, reason, details = evaluate_read_request(payload)
        return emit_hook_decision(blocked=blocked, reason=reason, details=details, as_json=as_json)

    return run_fail_open("token-autopsy:read-guard", _inner, timeout_ms=1500)


def main(argv: Optional[List[str]] = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    as_json = "--json" in args
    return run_hook(as_json=as_json)


if __name__ == "__main__":
    raise SystemExit(main())
