"""
1-Strike Backtick-Safe Patcher for Gemma 4 Developer Skill (gemma4-dev).

Provides deterministic, exact single-match file patching via CLI or --stdin JSON
heredoc. Designed as a reliable fallback across Ollama, llama-server, and vLLM
when model tool-call parsers corrupt backticks or multi-line edit payloads.

Uses strictly the Python standard library and reads zero environment variables.
"""

import argparse
import ast
import json
import os
from pathlib import Path
import secrets
import sys
from typing import Any, Dict, List, Optional, Union


DEFAULT_BACKTICK_TOKEN = "[[BACKTICK]]"


def _expand_backticks(text: str, token: Optional[str]) -> str:
    if not token:
        return text
    return text.replace(token, chr(96))


def _check_python_syntax(source: str, filename: str) -> Optional[str]:
    try:
        ast.parse(source, filename=filename)
        return None
    except SyntaxError as exc:
        return f"SyntaxError at line {exc.lineno}, col {exc.offset}: {exc.msg}"


def _resolve_target_path(
    file_path: Union[str, Path],
    workspace: Optional[Union[str, Path]] = None,
) -> tuple[Optional[Path], Optional[str]]:
    raw = Path(file_path)
    if workspace is None:
        return raw, None

    ws_root = Path(workspace).resolve()
    candidate = (ws_root / raw).resolve() if not raw.is_absolute() else raw.resolve()
    if not candidate.is_relative_to(ws_root):
        return None, f"Target path '{raw.as_posix()}' resolves outside workspace '{ws_root.as_posix()}'"
    return candidate, None


def apply_patch(
    file_path: Union[str, Path],
    old_text: str,
    new_text: str,
    *,
    backtick_token: Optional[str] = None,
    check_syntax: bool = False,
    preserve_lf: bool = True,
    workspace: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """
    Applies an exact single-match replacement to file_path.

    Guarantees:
      - Enforces workspace containment when workspace is specified.
      - Fails closed if old_text occurs 0 times or >1 times (never silent partial edits).
      - Optional backtick token substitution (e.g. [[BACKTICK]] -> '`').
      - Optional Python syntax validation via ast.parse() before writing to disk.
      - Atomic file replacement with LF line-ending preservation.
    """
    target, containment_err = _resolve_target_path(file_path, workspace=workspace)
    if containment_err is not None or target is None:
        return {
            "status": "error",
            "reason": "path_outside_workspace",
            "detail": containment_err,
            "file": Path(file_path).as_posix(),
            "matches": 0,
        }

    if not target.exists():
        return {
            "status": "error",
            "reason": "file_not_found",
            "file": target.as_posix(),
            "matches": 0,
        }

    old_resolved = _expand_backticks(old_text, backtick_token)
    new_resolved = _expand_backticks(new_text, backtick_token)

    if not old_resolved:
        return {
            "status": "error",
            "reason": "empty_old_text",
            "file": target.as_posix(),
            "matches": 0,
        }

    raw_content = target.read_text(encoding="utf-8")
    normalized_content = raw_content.replace("\r\n", "\n") if preserve_lf else raw_content
    normalized_old = old_resolved.replace("\r\n", "\n") if preserve_lf else old_resolved
    normalized_new = new_resolved.replace("\r\n", "\n") if preserve_lf else new_resolved

    match_count = normalized_content.count(normalized_old)
    if match_count == 0:
        return {
            "status": "error",
            "reason": "not_found",
            "file": target.as_posix(),
            "matches": 0,
        }
    if match_count > 1:
        return {
            "status": "error",
            "reason": "ambiguous_match",
            "file": target.as_posix(),
            "matches": match_count,
        }

    updated = normalized_content.replace(normalized_old, normalized_new, 1)

    syntax_checked = False
    if check_syntax and target.suffix == ".py":
        syntax_checked = True
        syntax_err = _check_python_syntax(updated, target.as_posix())
        if syntax_err is not None:
            return {
                "status": "error",
                "reason": "syntax_error",
                "detail": syntax_err,
                "file": target.as_posix(),
                "matches": 1,
            }

    tmp_path = target.parent / f".gemma4_patch_{secrets.token_hex(8)}.tmp"
    open_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        open_flags |= os.O_NOFOLLOW
    fd = os.open(str(tmp_path), open_flags, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n" if preserve_lf else "") as handle:
            handle.write(updated)
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    return {
        "status": "ok",
        "file": target.as_posix(),
        "matches": 1,
        "syntax_checked": syntax_checked,
        "bytes_written": len(updated.encode("utf-8")),
    }


def apply_patch_spec(
    spec: Union[Dict[str, Any], List[Dict[str, Any]]],
    *,
    default_backtick_token: Optional[str] = None,
    default_check_syntax: bool = False,
    workspace: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Applies a single JSON patch spec or a list of patch specs."""
    specs = spec if isinstance(spec, list) else [spec]
    results: List[Dict[str, Any]] = []
    all_ok = True

    for item in specs:
        if not isinstance(item, dict):
            results.append({"status": "error", "reason": "invalid_spec_item"})
            all_ok = False
            continue
        file_arg = item.get("file")
        old_arg = item.get("old")
        new_arg = item.get("new")
        if not file_arg or old_arg is None or new_arg is None:
            results.append(
                {
                    "status": "error",
                    "reason": "missing_required_fields",
                    "required": ["file", "old", "new"],
                }
            )
            all_ok = False
            continue

        token = item.get("backtick_token", default_backtick_token)
        check_syntax = bool(item.get("check_syntax", default_check_syntax))
        res = apply_patch(
            file_arg,
            str(old_arg),
            str(new_arg),
            backtick_token=token,
            check_syntax=check_syntax,
            workspace=workspace,
        )
        results.append(res)
        if res.get("status") != "ok":
            all_ok = False

    if len(results) == 1 and not isinstance(spec, list):
        return results[0]
    return {
        "status": "ok" if all_ok else "error",
        "results": results,
    }


def _load_json_payload(raw_or_path: str) -> Any:
    candidate = Path(raw_or_path)
    if candidate.exists() and candidate.is_file():
        return json.loads(candidate.read_text(encoding="utf-8"))
    return json.loads(raw_or_path)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="1-Strike Backtick-Safe Patcher for gemma4-dev."
    )
    parser.add_argument(
        "--workspace",
        type=str,
        default=None,
        help="Optional workspace root; rejects target files outside this directory.",
    )
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="Read JSON patch spec (object or list) from stdin (ideal for heredoc).",
    )
    parser.add_argument(
        "--json",
        dest="json_spec",
        type=str,
        help="Path to JSON patch file or inline JSON patch string.",
    )
    parser.add_argument("--file", type=str, help="Target file path to patch.")
    parser.add_argument("--old", type=str, help="Exact old text block to replace.")
    parser.add_argument("--old-file", type=str, help="File containing exact old text block.")
    parser.add_argument("--new", type=str, help="Replacement text block.")
    parser.add_argument("--new-file", type=str, help="File containing replacement text block.")
    parser.add_argument(
        "--backtick-token",
        type=str,
        default=None,
        help=(
            f"Placeholder token replaced with backtick (chr(96)), e.g. '{DEFAULT_BACKTICK_TOKEN}'."
        ),
    )
    parser.add_argument(
        "--check-syntax",
        action="store_true",
        help="Validate Python syntax via ast.parse() before writing .py files.",
    )

    args = parser.parse_args()

    if args.stdin:
        raw_stdin = sys.stdin.read()
        try:
            payload = json.loads(raw_stdin)
        except json.JSONDecodeError as exc:
            print(json.dumps({"status": "error", "reason": "invalid_json", "detail": str(exc)}, indent=2))
            sys.exit(1)
        result = apply_patch_spec(
            payload,
            default_backtick_token=args.backtick_token,
            default_check_syntax=args.check_syntax,
            workspace=args.workspace,
        )
    elif args.json_spec:
        try:
            payload = _load_json_payload(args.json_spec)
        except (OSError, json.JSONDecodeError) as exc:
            print(json.dumps({"status": "error", "reason": "invalid_json", "detail": str(exc)}, indent=2))
            sys.exit(1)
        result = apply_patch_spec(
            payload,
            default_backtick_token=args.backtick_token,
            default_check_syntax=args.check_syntax,
            workspace=args.workspace,
        )
    elif args.file:
        old_text = args.old
        if args.old_file:
            old_text = Path(args.old_file).read_text(encoding="utf-8")
        new_text = args.new
        if args.new_file:
            new_text = Path(args.new_file).read_text(encoding="utf-8")
        if old_text is None or new_text is None:
            print(
                json.dumps(
                    {"status": "error", "reason": "missing_old_or_new_text"},
                    indent=2,
                )
            )
            sys.exit(1)
        result = apply_patch(
            args.file,
            old_text,
            new_text,
            backtick_token=args.backtick_token,
            check_syntax=args.check_syntax,
            workspace=args.workspace,
        )
    else:
        parser.print_help()
        sys.exit(2)

    print(json.dumps(result, indent=2))
    if result.get("status") != "ok":
        sys.exit(1)


if __name__ == "__main__":
    main()
