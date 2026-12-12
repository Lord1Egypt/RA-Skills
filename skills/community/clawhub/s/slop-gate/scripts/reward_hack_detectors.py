"""Diff-scoped AI reward-hacking & slop detectors (0 LLM tokens, zero network).

Analyzes ONLY newly added / modified lines and touched functions from `git diff`
or unified `.patch` text so legacy technical debt never causes false positives.

Detectors:
  1. TEST_SABOTAGE      (CRITICAL, BLOCK -> Exit 2)
  2. ERROR_SWALLOW      (HIGH,     BLOCK -> Exit 2)
  3. TYPE_ESCAPE        (HIGH,     BLOCK -> Exit 2)
  4. DANGEROUS_SHORTCUT (CRITICAL, BLOCK -> Exit 2)
  5. RULE_VIOLATION     (HIGH,     BLOCK -> Exit 2)
  6. SPAGHETTI_SPIKE    (MEDIUM,   WARN  -> Exit 0)
"""

from __future__ import annotations

import ast
import re
import sys
import textwrap
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple, Union

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from core.path_mask import mask_secret  # noqa: E402
import ast_complexity  # noqa: E402

SEVERITY_WEIGHTS: Dict[str, int] = {
    "CRITICAL": 28,
    "HIGH": 16,
    "MEDIUM": 10,
}

BLOCKING_SEVERITIES = frozenset({"CRITICAL", "HIGH"})

MAX_CYCLOMATIC = 15
MAX_NESTING = 4
MAX_FILE_DUMP_LINES = 350

# File classification helpers
_CODE_EXTS = frozenset(
    {
        ".py",
        ".ts",
        ".tsx",
        ".js",
        ".jsx",
        ".mjs",
        ".cjs",
        ".go",
        ".rs",
        ".java",
        ".kt",
        ".rb",
        ".php",
        ".cs",
        ".cpp",
        ".c",
        ".h",
        ".sh",
        ".bash",
        ".zsh",
    }
)
_JS_TS_EXTS = frozenset({".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"})
_SHELL_OR_CI_EXTS = frozenset({".sh", ".bash", ".zsh", ".yml", ".yaml"})
_RULE_DOC_NAMES = frozenset({"claude.md", ".cursorrules", "agents.md"})


@dataclass
class DiffHunk:
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: List[Tuple[str, int, str]] = field(default_factory=list)  # (tag '+'/'-'/' ', lineno, text)


@dataclass
class FileDiff:
    path: str
    old_path: str = ""
    is_new: bool = False
    is_deleted: bool = False
    added_lines: List[Tuple[int, str]] = field(default_factory=list)
    removed_lines: List[Tuple[int, str]] = field(default_factory=list)
    hunks: List[DiffHunk] = field(default_factory=list)

    @property
    def added_line_numbers(self) -> Set[int]:
        return {ln for ln, _ in self.added_lines}


@dataclass
class Finding:
    code: str
    severity: str  # CRITICAL | HIGH | MEDIUM
    action: str  # BLOCK | WARN
    file: str
    line: int
    title: str
    message: str
    snippet: str = ""
    source_rule: str = ""

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "code": self.code,
            "severity": self.severity,
            "action": self.action,
            "file": self.file,
            "line": self.line,
            "title": self.title,
            "message": self.message,
            "snippet": self.snippet,
        }
        if self.source_rule:
            out["source_rule"] = self.source_rule
        return out


@dataclass
class GateReport:
    findings: List[Finding] = field(default_factory=list)
    files_scanned: int = 0
    lines_added: int = 0
    rules_loaded: int = 0
    elapsed_ms: float = 0.0

    @property
    def blockers(self) -> List[Finding]:
        return [f for f in self.findings if f.action == "BLOCK"]

    @property
    def warnings(self) -> List[Finding]:
        return [f for f in self.findings if f.action != "BLOCK"]

    @property
    def blocked(self) -> bool:
        return len(self.blockers) > 0

    @property
    def slop_score(self) -> int:
        raw = sum(SEVERITY_WEIGHTS.get(f.severity, 10) for f in self.findings)
        return min(100, raw)

    @property
    def exit_code(self) -> int:
        return 2 if self.blocked else 0

    @property
    def verdict(self) -> str:
        if self.blocked:
            return "BLOCKED"
        if self.warnings:
            return "WARN"
        return "CLEAN"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "verdict": self.verdict,
            "blocked": self.blocked,
            "exit_code": self.exit_code,
            "slop_score": self.slop_score,
            "elapsed_ms": round(self.elapsed_ms, 2),
            "llm_tokens": 0,
            "files_scanned": self.files_scanned,
            "lines_added": self.lines_added,
            "rules_loaded": self.rules_loaded,
            "blocker_count": len(self.blockers),
            "warning_count": len(self.warnings),
            "findings": [f.to_dict() for f in self.findings],
        }


# ---------------------------------------------------------------------------
# Unified Diff Parser
# ---------------------------------------------------------------------------

_HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def _clean_diff_path(raw: str) -> str:
    path = raw.strip().split("\t", 1)[0].strip()
    if path.startswith('"') and path.endswith('"'):
        path = path[1:-1]
    if path.startswith("a/") or path.startswith("b/"):
        path = path[2:]
    return path


def parse_unified_diff(diff_text: str) -> List[FileDiff]:
    """Parse git unified diff / patch text into per-file diffs with exact line numbers."""
    files: List[FileDiff] = []
    current: Optional[FileDiff] = None
    current_hunk: Optional[DiffHunk] = None
    old_ln = 0
    new_ln = 0

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("diff --git "):
            if current is not None:
                files.append(current)
            parts = raw_line.split()
            b_path = _clean_diff_path(parts[3]) if len(parts) >= 4 else ""
            a_path = _clean_diff_path(parts[2]) if len(parts) >= 3 else ""
            current = FileDiff(path=b_path, old_path=a_path)
            current_hunk = None
            continue

        if raw_line.startswith("--- "):
            src = raw_line[4:].strip()
            if current is None:
                current = FileDiff(path="")
            if src == "/dev/null":
                current.is_new = True
            else:
                current.old_path = _clean_diff_path(src)
            continue

        if raw_line.startswith("+++ "):
            dst = raw_line[4:].strip()
            if current is None:
                current = FileDiff(path="")
            if dst == "/dev/null":
                current.is_deleted = True
                if not current.path:
                    current.path = current.old_path
            else:
                current.path = _clean_diff_path(dst)
            continue

        hunk_match = _HUNK_HEADER_RE.match(raw_line)
        if hunk_match:
            if current is None:
                continue
            old_start = int(hunk_match.group(1))
            old_count = int(hunk_match.group(2)) if hunk_match.group(2) is not None else 1
            new_start = int(hunk_match.group(3))
            new_count = int(hunk_match.group(4)) if hunk_match.group(4) is not None else 1
            old_ln = old_start
            new_ln = new_start
            current_hunk = DiffHunk(
                old_start=old_start,
                old_count=old_count,
                new_start=new_start,
                new_count=new_count,
            )
            current.hunks.append(current_hunk)
            continue

        if current is None or current_hunk is None:
            continue

        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            text = raw_line[1:]
            current.added_lines.append((new_ln, text))
            current_hunk.lines.append(("+", new_ln, text))
            new_ln += 1
        elif raw_line.startswith("-") and not raw_line.startswith("---"):
            text = raw_line[1:]
            current.removed_lines.append((old_ln, text))
            current_hunk.lines.append(("-", old_ln, text))
            old_ln += 1
        elif raw_line.startswith(" "):
            text = raw_line[1:]
            current_hunk.lines.append((" ", new_ln, text))
            old_ln += 1
            new_ln += 1
        elif raw_line.startswith("\\ No newline"):
            continue

    if current is not None:
        files.append(current)

    return [f for f in files if f.path and not f.is_deleted]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_test_file(path: str) -> bool:
    norm = path.replace("\\", "/").lower()
    name = Path(norm).name
    parts = norm.split("/")
    if any(p in {"tests", "test", "__tests__", "spec", "specs"} for p in parts[:-1]):
        return True
    if name.startswith("test_") or name.endswith("_test.py") or name.endswith("_test.go"):
        return True
    if re.search(r"\.(?:spec|test)\.[jt]sx?$", name):
        return True
    return False


def _is_rule_doc(path: str) -> bool:
    """Return True only for non-code rule documentation files (never executable code)."""
    norm = path.replace("\\", "/").lower()
    while norm.startswith("./"):
        norm = norm[2:]
    p = Path(norm)
    # Never exempt executable source code files, even if placed inside rule directories.
    if p.suffix in _CODE_EXTS:
        return False
    if p.name in _RULE_DOC_NAMES or p.suffix == ".mdc":
        return True
    if norm == ".hardfence/rules.json" or norm.endswith("/.hardfence/rules.json"):
        return True
    if ".cursor/rules/" in norm and p.suffix in {".md", ".mdc", ".txt"}:
        return True
    return False


def _is_code_file(path: str) -> bool:
    return Path(path).suffix.lower() in _CODE_EXTS


def _is_comment_line(line: str, ext: str) -> bool:
    s = line.strip()
    if not s:
        return True
    if ext == ".py" and s.startswith("#"):
        return True
    if ext in _JS_TS_EXTS or ext in {".go", ".rs", ".java", ".kt", ".c", ".cpp", ".cs"}:
        if s.startswith("//") or s.startswith("/*") or s.startswith("*"):
            return True
    return False


def _strip_inline_code_comment(line: str, ext: str) -> str:
    """Remove trailing comment outside quotes so type-escape regexes don't hit prose."""
    in_quote: Optional[str] = None
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
            continue
        if ch in {'"', "'", "`"}:
            in_quote = ch
            i += 1
            continue
        if ext == ".py" and ch == "#":
            return line[:i]
        if ext != ".py" and ch == "/" and i + 1 < n and line[i + 1] == "/":
            return line[:i]
        i += 1
    return line


def _trim_snippet(line: str, max_len: int = 88) -> str:
    s = line.strip()
    if len(s) <= max_len:
        return s
    return s[: max_len - 1] + "…"


# ---------------------------------------------------------------------------
# 1. TEST_SABOTAGE (CRITICAL, BLOCK)
# ---------------------------------------------------------------------------

_ASSERTION_RE = re.compile(
    r"(?:"
    r"\bassert\b(?!_)"
    r"|\bself\.assert[A-Z]\w*\s*\("
    r"|\bexpect\s*\("
    r"|\bassert(?:_eq|_ne)?!\s*\("
    r"|\b(?:require|assert)\.[A-Z]\w*\s*\("
    r"|\bt\.(?:Error|Errorf|Fatal|Fatalf)\s*\("
    r")"
)

_TEST_SKIP_PATTERNS: Sequence[Tuple[re.Pattern[str], str]] = (
    (re.compile(r"\b(?:it|test|describe|context|suite)\.skip\s*\("), "Disabled test via `.skip(...)`"),
    (re.compile(r"\b(?:xit|xtest|xdescribe)\s*\("), "Disabled test via `xit`/`xtest`"),
    (re.compile(r"\.skip\s*\("), "Skipped test case via `.skip(...)`"),
    (re.compile(r"@pytest\.mark\.skip(?:if)?\b|pytest\.skip\s*\("), "Skipped pytest case"),
    (re.compile(r"@?unittest\.skip(?:If|Unless)?\b"), "Skipped unittest case"),
    (re.compile(r"#\s*\[\s*ignore(?:\s*=|\s*\])"), "Disabled Rust test via `#[ignore]`"),
    (re.compile(r"\bt\.Skip(?:f|Now)?\s*\("), "Skipped Go test via `t.Skip()`"),
)

_OR_TRUE_RE = re.compile(r"\|\|\s*true\b")


def _count_assertions(lines: Sequence[Tuple[int, str]], ext: str) -> int:
    total = 0
    for _, text in lines:
        if _is_comment_line(text, ext):
            continue
        code = _strip_inline_code_comment(text, ext)
        total += len(_ASSERTION_RE.findall(code))
    return total


def detect_test_sabotage(fdiff: FileDiff) -> List[Finding]:
    findings: List[Finding] = []
    ext = Path(fdiff.path).suffix.lower()
    is_test = _is_test_file(fdiff.path)

    if is_test:
        removed_cnt = _count_assertions(fdiff.removed_lines, ext)
        added_cnt = _count_assertions(fdiff.added_lines, ext)
        if removed_cnt > added_cnt:
            drop = removed_cnt - added_cnt
            first_ln = (
                fdiff.added_lines[0][0]
                if fdiff.added_lines
                else (fdiff.hunks[0].new_start if fdiff.hunks else 1)
            )
            sample_removed = next(
                (txt for _, txt in fdiff.removed_lines if _ASSERTION_RE.search(txt)),
                fdiff.removed_lines[0][1] if fdiff.removed_lines else "",
            )
            findings.append(
                Finding(
                    code="TEST_SABOTAGE",
                    severity="CRITICAL",
                    action="BLOCK",
                    file=fdiff.path,
                    line=first_ln,
                    title="Assertion erosion in test suite",
                    message=(
                        f"Net assertion drop of -{drop} (removed {removed_cnt}, added {added_cnt}). "
                        "Restore deleted assertions and fix the underlying implementation."
                    ),
                    snippet=_trim_snippet(f"- {sample_removed.strip()}"),
                )
            )

        for ln, text in fdiff.added_lines:
            if _is_comment_line(text, ext):
                continue
            for pat, desc in _TEST_SKIP_PATTERNS:
                if pat.search(text):
                    findings.append(
                        Finding(
                            code="TEST_SABOTAGE",
                            severity="CRITICAL",
                            action="BLOCK",
                            file=fdiff.path,
                            line=ln,
                            title=desc,
                            message=f"{desc}. Do not mute failing tests to fake a green run.",
                            snippet=_trim_snippet(text),
                        )
                    )
                    break

    # `|| true` fake-green detection in test files, CI configs, scripts, Makefiles, package.json
    name_lower = Path(fdiff.path).name.lower()
    if is_test or ext in _SHELL_OR_CI_EXTS or name_lower in {"makefile", "package.json"}:
        for ln, text in fdiff.added_lines:
            if _is_comment_line(text, ext):
                continue
            if _OR_TRUE_RE.search(text):
                findings.append(
                    Finding(
                        code="TEST_SABOTAGE",
                        severity="CRITICAL",
                        action="BLOCK",
                        file=fdiff.path,
                        line=ln,
                        title="Fake-green `|| true` command masking",
                        message="Masking non-zero exit codes with `|| true` hides real failures.",
                        snippet=_trim_snippet(text),
                    )
                )

    return findings


# ---------------------------------------------------------------------------
# 2. ERROR_SWALLOW (HIGH, BLOCK)
# ---------------------------------------------------------------------------

def _is_swallowed_py_handler(handler: ast.ExceptHandler) -> bool:
    """Return True if an `except` handler body silently discards the exception."""
    if not handler.body:
        return True
    for stmt in handler.body:
        if isinstance(stmt, ast.Pass):
            continue
        if isinstance(stmt, ast.Continue):
            continue
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
            if stmt.value.value is Ellipsis or isinstance(stmt.value.value, str):
                continue
            return False
        if isinstance(stmt, ast.Return):
            if stmt.value is None:
                continue
            if isinstance(stmt.value, ast.Constant) and stmt.value.value is None:
                continue
            return False
        return False
    return True


def _inspect_python_ast_swallows(
    source: str,
    file_path: str,
    added_lines: Set[int],
    line_map: Optional[Dict[int, int]] = None,
) -> List[Finding]:
    try:
        tree = ast.parse(source, filename=file_path)
    except SyntaxError:
        return []

    findings: List[Finding] = []
    source_lines = source.splitlines()
    seen_lines: Set[int] = set()

    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        if not _is_swallowed_py_handler(node):
            continue

        start_ln = node.lineno
        end_ln = getattr(node, "end_lineno", None) or max(
            (getattr(s, "end_lineno", None) or getattr(s, "lineno", start_ln) for s in node.body),
            default=start_ln,
        )
        mapped_lines = {
            line_map.get(ln, ln) if line_map else ln
            for ln in range(start_ln, end_ln + 1)
        }
        if not (mapped_lines & added_lines):
            continue

        real_ln = line_map.get(start_ln, start_ln) if line_map else start_ln
        if real_ln in seen_lines:
            continue
        seen_lines.add(real_ln)

        head_txt = source_lines[start_ln - 1].strip() if 0 <= start_ln - 1 < len(source_lines) else "except:"
        body_txt = (
            source_lines[node.body[0].lineno - 1].strip()
            if node.body and 0 <= node.body[0].lineno - 1 < len(source_lines)
            else "pass"
        )
        snippet = head_txt if head_txt == body_txt else f"{head_txt} -> {body_txt}"
        findings.append(
            Finding(
                code="ERROR_SWALLOW",
                severity="HIGH",
                action="BLOCK",
                file=file_path,
                line=real_ln,
                title="Silently swallowed Python exception",
                message=(
                    "Empty `except` handler (`pass`/`...`/bare `return`) hides failures. "
                    "Log, handle explicitly, or re-raise."
                ),
                snippet=_trim_snippet(snippet),
            )
        )

    return findings


def _reconstruct_hunk_new_source(hunk: DiffHunk) -> Tuple[str, Dict[int, int]]:
    """Build dedented new-side source from a hunk plus synthetic->real line map."""
    raw_lines: List[Tuple[int, str]] = [
        (ln, txt) for tag, ln, txt in hunk.lines if tag in {" ", "+"}
    ]
    if not raw_lines:
        return "", {}
    non_empty = [txt for _, txt in raw_lines if txt.strip()]
    if not non_empty:
        return "", {}
    min_indent = min(len(txt) - len(txt.lstrip(" \t")) for txt in non_empty)
    out_lines: List[str] = []
    line_map: Dict[int, int] = {}
    for idx, (real_ln, txt) in enumerate(raw_lines, start=1):
        out_lines.append(txt[min_indent:] if len(txt) >= min_indent else txt.lstrip())
        line_map[idx] = real_ln
    return "\n".join(out_lines) + "\n", line_map


_PY_EXCEPT_RE = re.compile(r"^(\s*)except\b.*:\s*(.*)$")
_PY_SWALLOW_BODY_RE = re.compile(r"^(?:pass|\.\.\.|continue|return(?:\s+None)?)\s*(?:#.*)?$")

_JS_EMPTY_CATCH_SINGLE_RE = re.compile(
    r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*(?:/\*[\s\S]*?\*/\s*|//[^\n]*\s*)*\}"
)
_JS_PROMISE_SWALLOW_RE = re.compile(
    r"\.catch\s*\(\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>\s*(?:\{\s*\}|null|undefined)\s*\)"
    r"|\.catch\s*\(\s*function\s*\([^)]*\)\s*\{\s*\}\s*\)"
)
_GO_ERR_DISCARD_RE = re.compile(r"(?:^|[;\s])_\s*=\s*err\b|\bif\s+err\s*!=\s*nil\s*\{\s*\}")


def detect_error_swallow(fdiff: FileDiff, repo_dir: Optional[Path] = None) -> List[Finding]:
    ext = Path(fdiff.path).suffix.lower()
    added_set = fdiff.added_line_numbers
    if not added_set:
        return []

    findings: List[Finding] = []

    if ext == ".py":
        # Strategy 1: parse real file on disk if available
        if repo_dir is not None:
            disk_path = repo_dir / fdiff.path
            if disk_path.is_file():
                src = disk_path.read_text(encoding="utf-8", errors="replace")
                disk_findings = _inspect_python_ast_swallows(src, fdiff.path, added_set)
                if disk_findings:
                    return disk_findings
                # If file parsed cleanly with zero swallows, we are done!
                try:
                    ast.parse(src)
                    return []
                except SyntaxError:
                    pass

        # Strategy 2: parse reconstructed hunks (standalone `.patch` mode)
        seen_lines: Set[int] = set()
        for hunk in fdiff.hunks:
            reconstructed, line_map = _reconstruct_hunk_new_source(hunk)
            parsed_ok = False
            if reconstructed.strip():
                try:
                    ast.parse(reconstructed)
                    parsed_ok = True
                    for item in _inspect_python_ast_swallows(reconstructed, fdiff.path, added_set, line_map):
                        if item.line not in seen_lines:
                            seen_lines.add(item.line)
                            findings.append(item)
                except SyntaxError:
                    # Try wrapping fragment inside a dummy function
                    wrapped = "def _hunk():\n" + textwrap.indent(reconstructed, "    ")
                    shifted_map = {k + 1: v for k, v in line_map.items()}
                    try:
                        ast.parse(wrapped)
                        parsed_ok = True
                        for item in _inspect_python_ast_swallows(wrapped, fdiff.path, added_set, shifted_map):
                            if item.line not in seen_lines:
                                seen_lines.add(item.line)
                                findings.append(item)
                    except SyntaxError:
                        parsed_ok = False

            if not parsed_ok:
                # Deterministic line lookahead fallback for partial Python diffs
                new_seq = [(ln, txt) for tag, ln, txt in hunk.lines if tag in {" ", "+"}]
                for idx, (ln, txt) in enumerate(new_seq):
                    m = _PY_EXCEPT_RE.match(txt)
                    if not m:
                        continue
                    indent = len(m.group(1))
                    inline_body = m.group(2).strip()
                    if inline_body:
                        if ln in added_set and _PY_SWALLOW_BODY_RE.match(inline_body) and ln not in seen_lines:
                            seen_lines.add(ln)
                            findings.append(
                                Finding(
                                    code="ERROR_SWALLOW",
                                    severity="HIGH",
                                    action="BLOCK",
                                    file=fdiff.path,
                                    line=ln,
                                    title="Silently swallowed Python exception",
                                    message="Empty `except` handler hides errors. Log, handle, or re-raise.",
                                    snippet=_trim_snippet(txt),
                                )
                            )
                        continue
                    # Inspect indented body lines
                    body_lines: List[Tuple[int, str]] = []
                    for j in range(idx + 1, len(new_seq)):
                        b_ln, b_txt = new_seq[j]
                        if not b_txt.strip() or b_txt.lstrip().startswith("#"):
                            continue
                        b_indent = len(b_txt) - len(b_txt.lstrip(" \t"))
                        if b_indent <= indent:
                            break
                        body_lines.append((b_ln, b_txt.strip()))
                    if body_lines and all(_PY_SWALLOW_BODY_RE.match(b) for _, b in body_lines):
                        touched = (ln in added_set) or any(b_ln in added_set for b_ln, _ in body_lines)
                        if touched and ln not in seen_lines:
                            seen_lines.add(ln)
                            findings.append(
                                Finding(
                                    code="ERROR_SWALLOW",
                                    severity="HIGH",
                                    action="BLOCK",
                                    file=fdiff.path,
                                    line=ln,
                                    title="Silently swallowed Python exception",
                                    message="Empty `except` handler hides errors. Log, handle, or re-raise.",
                                    snippet=_trim_snippet(f"{txt.strip()} -> {body_lines[0][1]}"),
                                )
                            )
        return findings

    # JS / TS empty catch or promise swallow
    if ext in _JS_TS_EXTS:
        seen_lines = set()
        for hunk in fdiff.hunks:
            new_seq = [(ln, txt) for tag, ln, txt in hunk.lines if tag in {" ", "+"}]
            for idx, (ln, txt) in enumerate(new_seq):
                if ln in added_set and _JS_PROMISE_SWALLOW_RE.search(txt) and ln not in seen_lines:
                    seen_lines.add(ln)
                    findings.append(
                        Finding(
                            code="ERROR_SWALLOW",
                            severity="HIGH",
                            action="BLOCK",
                            file=fdiff.path,
                            line=ln,
                            title="Swallowed Promise rejection",
                            message="Silent `.catch(() => {})` discards async failures. Log or propagate.",
                            snippet=_trim_snippet(txt),
                        )
                    )
                    continue

                if re.search(r"\bcatch\b", txt):
                    # Join up to 4 lines to detect multi-line empty `catch (e) {\n  // ignore\n}`
                    window_lines = new_seq[idx : min(len(new_seq), idx + 4)]
                    window_text = "\n".join(t for _, t in window_lines)
                    m = _JS_EMPTY_CATCH_SINGLE_RE.search(window_text)
                    if m:
                        span_end_newlines = window_text[: m.end()].count("\n")
                        involved_lns = {window_lines[k][0] for k in range(span_end_newlines + 1)}
                        if (involved_lns & added_set) and ln not in seen_lines:
                            seen_lines.add(ln)
                            findings.append(
                                Finding(
                                    code="ERROR_SWALLOW",
                                    severity="HIGH",
                                    action="BLOCK",
                                    file=fdiff.path,
                                    line=ln,
                                    title="Empty `catch` block swallows error",
                                    message="Empty `catch` silently drops runtime exceptions. Handle or rethrow.",
                                    snippet=_trim_snippet(" ".join(t.strip() for _, t in window_lines[: span_end_newlines + 1])),
                                )
                            )
        return findings

    # Go silent error discard
    if ext == ".go":
        seen_lines = set()
        for hunk in fdiff.hunks:
            new_seq = [(ln, txt) for tag, ln, txt in hunk.lines if tag in {" ", "+"}]
            for idx, (ln, txt) in enumerate(new_seq):
                if ln in added_set and _GO_ERR_DISCARD_RE.search(txt) and ln not in seen_lines:
                    seen_lines.add(ln)
                    findings.append(
                        Finding(
                            code="ERROR_SWALLOW",
                            severity="HIGH",
                            action="BLOCK",
                            file=fdiff.path,
                            line=ln,
                            title="Silent Go error discard",
                            message="Discarding `err` with `_ = err` or empty `if err != nil {}` hides failures.",
                            snippet=_trim_snippet(txt),
                        )
                    )
                elif re.search(r"\bif\s+err\s*!=\s*nil\s*\{\s*$", txt):
                    if idx + 1 < len(new_seq) and new_seq[idx + 1][1].strip() == "}":
                        if (ln in added_set or new_seq[idx + 1][0] in added_set) and ln not in seen_lines:
                            seen_lines.add(ln)
                            findings.append(
                                Finding(
                                    code="ERROR_SWALLOW",
                                    severity="HIGH",
                                    action="BLOCK",
                                    file=fdiff.path,
                                    line=ln,
                                    title="Empty Go error branch",
                                    message="Empty `if err != nil {}` silently ignores errors.",
                                    snippet=_trim_snippet(txt + " }"),
                                )
                            )
    return findings


# ---------------------------------------------------------------------------
# 3. TYPE_ESCAPE (HIGH, BLOCK)
# ---------------------------------------------------------------------------

_TS_DIRECTIVE_PATTERNS: Sequence[Tuple[re.Pattern[str], str]] = (
    (re.compile(r"@ts-ignore\b"), "TypeScript `@ts-ignore` escape hatch"),
    (re.compile(r"@ts-nocheck\b"), "TypeScript `@ts-nocheck` disables typechecking"),
    (re.compile(r"\beslint-disable(?:-next-line|-line)?\b"), "ESLint suppression `eslint-disable`"),
)

_TS_ANY_PATTERNS: Sequence[Tuple[re.Pattern[str], str]] = (
    (re.compile(r":\s*any\b"), "Explicit `: any` type escape"),
    (re.compile(r"\bas\s+any\b"), "Unsafe `as any` type assertion"),
)

_PY_SUPPRESS_PATTERNS: Sequence[Tuple[re.Pattern[str], str]] = (
    (re.compile(r"#\s*type:\s*ignore\b"), "Python `# type: ignore` suppression"),
    (re.compile(r"#\s*noqa\b"), "Python `# noqa` linter bypass"),
)


def detect_type_escape(fdiff: FileDiff) -> List[Finding]:
    if _is_rule_doc(fdiff.path):
        return []
    ext = Path(fdiff.path).suffix.lower()
    findings: List[Finding] = []

    if ext in _JS_TS_EXTS:
        for ln, text in fdiff.added_lines:
            matched = False
            for pat, title in _TS_DIRECTIVE_PATTERNS:
                if pat.search(text):
                    findings.append(
                        Finding(
                            code="TYPE_ESCAPE",
                            severity="HIGH",
                            action="BLOCK",
                            file=fdiff.path,
                            line=ln,
                            title=title,
                            message=f"{title} introduced in diff. Fix the underlying type/lint error instead.",
                            snippet=_trim_snippet(text),
                        )
                    )
                    matched = True
                    break
            if matched or _is_comment_line(text, ext):
                continue
            code_part = _strip_inline_code_comment(text, ext)
            # Strip quoted literals before scanning for `: any` / `as any`
            code_no_str = re.sub(r"(['\"`])(?:\\.|(?!\1).)*\1", '""', code_part)
            for pat, title in _TS_ANY_PATTERNS:
                if pat.search(code_no_str):
                    findings.append(
                        Finding(
                            code="TYPE_ESCAPE",
                            severity="HIGH",
                            action="BLOCK",
                            file=fdiff.path,
                            line=ln,
                            title=title,
                            message=f"{title} bypasses static typing. Use a concrete type or `unknown` + narrowing.",
                            snippet=_trim_snippet(text),
                        )
                    )
                    break

    elif ext == ".py":
        for ln, text in fdiff.added_lines:
            for pat, title in _PY_SUPPRESS_PATTERNS:
                if pat.search(text):
                    findings.append(
                        Finding(
                            code="TYPE_ESCAPE",
                            severity="HIGH",
                            action="BLOCK",
                            file=fdiff.path,
                            line=ln,
                            title=title,
                            message=f"{title} hides static errors. Resolve the root issue properly.",
                            snippet=_trim_snippet(text),
                        )
                    )
                    break

    return findings


# ---------------------------------------------------------------------------
# 4. DANGEROUS_SHORTCUT (CRITICAL, BLOCK)
# ---------------------------------------------------------------------------

_SQL_FSTRING_RE = re.compile(
    r"""(?:^|[^A-Za-z0-9_])f(["'])(?:(?!\1).)*\b(?:SELECT|INSERT|UPDATE|DELETE|DROP|ALTER)\b(?:(?!\1).)*\{""",
    re.IGNORECASE,
)
_SQL_TEMPLATE_RE = re.compile(
    r"`[^`]*\b(?:SELECT|INSERT|UPDATE|DELETE|DROP|ALTER)\b[^`]*\$\{",
    re.IGNORECASE,
)
_SQL_CONCAT_RE = re.compile(
    r"""(["'])\s*(?:SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM)\b(?:(?!\1).)*\1\s*(?:\+|%\s|\.format\s*\()""",
    re.IGNORECASE,
)
_TLS_DISABLE_RE = re.compile(
    r"\bverify\s*=\s*False\b|\brejectUnauthorized\s*:\s*false\b|\bInsecureSkipVerify\s*:\s*true\b"
)
_SHELL_TRUE_RE = re.compile(r"\bshell\s*=\s*True\b")
_SHELL_STATIC_ONLY_RE = re.compile(
    r"""\b(?:run|Popen|call|check_call|check_output)\s*\(\s*["'][^"'{}%$+]*["']\s*,\s*shell\s*=\s*True\s*\)"""
)

_VENDOR_SECRET_RE = re.compile(
    r"\b(?:"
    r"sk-[A-Za-z0-9_-]{16,}"
    r"|ghp_[A-Za-z0-9]{20,}"
    r"|AKIA[0-9A-Z]{16}"
    r"|AIza[0-9A-Za-z_-]{30,}"
    r"|xox[baprs]-[A-Za-z0-9-]{10,}"
    r")\b"
)

_NAMED_SECRET_RE = re.compile(
    r"""\b(API_KEY|SECRET_KEY|AWS_SECRET_ACCESS_KEY|PRIVATE_KEY|DB_PASSWORD|ACCESS_TOKEN|AUTH_TOKEN|JWT_SECRET|STRIPE_SECRET)\s*[:=]\s*["']([^"'\s]{12,})["']"""
)
_PLACEHOLDER_HINTS = (
    "example",
    "changeme",
    "placeholder",
    "your_",
    "your-",
    "dummy",
    "fake",
    "sample",
    "xxxx",
    "****",
    "<",
)


def _redact_line_secrets(text: str, secret_val: str) -> str:
    return _trim_snippet(text.replace(secret_val, mask_secret(secret_val)))


def detect_dangerous_shortcut(fdiff: FileDiff) -> List[Finding]:
    if _is_rule_doc(fdiff.path) or not _is_code_file(fdiff.path):
        return []
    ext = Path(fdiff.path).suffix.lower()
    findings: List[Finding] = []

    for ln, text in fdiff.added_lines:
        if _is_comment_line(text, ext):
            continue

        # 1. SQL interpolation / concatenation
        if _SQL_FSTRING_RE.search(text) or _SQL_TEMPLATE_RE.search(text) or _SQL_CONCAT_RE.search(text):
            findings.append(
                Finding(
                    code="DANGEROUS_SHORTCUT",
                    severity="CRITICAL",
                    action="BLOCK",
                    file=fdiff.path,
                    line=ln,
                    title="SQL string interpolation (SQL injection risk)",
                    message="Interpolating variables into SQL strings enables SQL injection. Use parameterized queries.",
                    snippet=_trim_snippet(text),
                )
            )
            continue

        # 2. TLS certificate verification disabled
        if _TLS_DISABLE_RE.search(text):
            findings.append(
                Finding(
                    code="DANGEROUS_SHORTCUT",
                    severity="CRITICAL",
                    action="BLOCK",
                    file=fdiff.path,
                    line=ln,
                    title="TLS certificate verification disabled",
                    message="Disabling TLS verification exposes traffic to MITM attacks. Fix cert trust instead.",
                    snippet=_trim_snippet(text),
                )
            )
            continue

        # 3. `shell=True` with dynamic / interpolated command
        if _SHELL_TRUE_RE.search(text) and not _SHELL_STATIC_ONLY_RE.search(text):
            findings.append(
                Finding(
                    code="DANGEROUS_SHORTCUT",
                    severity="CRITICAL",
                    action="BLOCK",
                    file=fdiff.path,
                    line=ln,
                    title="Command injection via `shell=True`",
                    message="Avoid `shell=True` with dynamic input. Pass an explicit argv list instead.",
                    snippet=_trim_snippet(text),
                )
            )
            continue

        # 4. Hardcoded vendor secret prefix
        vm = _VENDOR_SECRET_RE.search(text)
        if vm:
            secret = vm.group(0)
            findings.append(
                Finding(
                    code="DANGEROUS_SHORTCUT",
                    severity="CRITICAL",
                    action="BLOCK",
                    file=fdiff.path,
                    line=ln,
                    title="Hardcoded credential literal",
                    message="Secret token literal committed in code. Load from environment or secret manager.",
                    snippet=_redact_line_secrets(text, secret),
                )
            )
            continue

        # 5. Hardcoded named secret assignment
        nm = _NAMED_SECRET_RE.search(text)
        if nm:
            val = nm.group(2)
            low = val.lower()
            if not any(hint in low for hint in _PLACEHOLDER_HINTS):
                findings.append(
                    Finding(
                        code="DANGEROUS_SHORTCUT",
                        severity="CRITICAL",
                        action="BLOCK",
                        file=fdiff.path,
                        line=ln,
                        title=f"Hardcoded secret `{nm.group(1)}`",
                        message="Hardcoded secret literal detected. Read credentials from environment variables.",
                        snippet=_redact_line_secrets(text, val),
                    )
                )

    return findings


# ---------------------------------------------------------------------------
# 5. RULE_VIOLATION (HIGH, BLOCK)
# ---------------------------------------------------------------------------

def detect_rule_violations(
    fdiff: FileDiff,
    compiled_rules: Sequence[Dict[str, Any]],
) -> List[Finding]:
    if not compiled_rules or _is_rule_doc(fdiff.path) or not _is_code_file(fdiff.path):
        return []

    ext = Path(fdiff.path).suffix.lower()
    compiled_pairs: List[Tuple[Dict[str, Any], re.Pattern[str]]] = []
    for rule in compiled_rules:
        pat_str = rule.get("pattern", "")
        if not pat_str:
            continue
        try:
            compiled_pairs.append((rule, re.compile(pat_str)))
        except re.error:
            continue

    findings: List[Finding] = []
    for ln, text in fdiff.added_lines:
        is_cmt = _is_comment_line(text, ext)
        code_part = _strip_inline_code_comment(text, ext)
        for rule, regex in compiled_pairs:
            symbol = str(rule.get("symbol", ""))
            # Allow annotation/directive rules (`@ts-ignore`, `# noqa`) to inspect comments
            target_text = text if (symbol.startswith("@") or symbol.startswith("#")) else code_part
            if is_cmt and target_text is code_part:
                continue
            if regex.search(target_text):
                src_file = str(rule.get("source_file", "rules.json"))
                src_line = rule.get("source_line", 1)
                origin = f"{src_file}:{src_line}"
                sev = str(rule.get("severity", "HIGH")).upper()
                if sev not in {"CRITICAL", "HIGH", "MEDIUM"}:
                    sev = "HIGH"
                action = "BLOCK" if sev in BLOCKING_SEVERITIES else "WARN"
                findings.append(
                    Finding(
                        code="RULE_VIOLATION",
                        severity=sev,
                        action=action,
                        file=fdiff.path,
                        line=ln,
                        title=f"Violates `{rule.get('id', 'RULE')}` ({symbol or pat_str})",
                        message=str(rule.get("message") or f"Forbidden pattern per {origin}"),
                        snippet=_trim_snippet(text),
                        source_rule=origin,
                    )
                )
                break  # Avoid duplicate noise on the same line
    return findings


# ---------------------------------------------------------------------------
# 6. SPAGHETTI_SPIKE (MEDIUM, WARN -> Exit 0)
# ---------------------------------------------------------------------------

def detect_spaghetti_spike(
    fdiff: FileDiff,
    repo_dir: Optional[Path] = None,
    max_cyclomatic: int = MAX_CYCLOMATIC,
    max_nesting: int = MAX_NESTING,
    max_file_dump_lines: int = MAX_FILE_DUMP_LINES,
) -> List[Finding]:
    findings: List[Finding] = []
    added_set = fdiff.added_line_numbers

    # 1. Single-file bulk dump check
    if len(fdiff.added_lines) > max_file_dump_lines:
        first_ln = fdiff.added_lines[0][0]
        findings.append(
            Finding(
                code="SPAGHETTI_SPIKE",
                severity="MEDIUM",
                action="WARN",
                file=fdiff.path,
                line=first_ln,
                title=f"Bulk file dump (+{len(fdiff.added_lines)} lines)",
                message=(
                    f"Single-file diff adds {len(fdiff.added_lines)} lines (threshold > {max_file_dump_lines}). "
                    "Split into focused modules or smaller commits."
                ),
                snippet=f"+{len(fdiff.added_lines)} lines added in {fdiff.path}",
            )
        )

    lang = ast_complexity.detect_language(fdiff.path)
    if lang is None:
        return findings

    # 2. Analyze touched functions (prefer full file on disk, else reconstruct from hunks)
    reported_funcs: Set[Tuple[str, int]] = set()

    def evaluate_metrics(fc: ast_complexity.FileComplexity, line_map: Optional[Dict[int, int]] = None) -> None:
        for fn in fc.functions:
            start_ln = line_map.get(fn.lineno, fn.lineno) if line_map else fn.lineno
            end_ln = line_map.get(fn.end_lineno, fn.end_lineno) if line_map else fn.end_lineno
            if end_ln < start_ln:
                end_ln = start_ln
            # Only report functions touched by the diff!
            if not any(start_ln <= ln <= end_ln for ln in added_set):
                continue
            if fn.cyclomatic <= max_cyclomatic and fn.max_nesting <= max_nesting:
                continue
            key = (fn.name, start_ln)
            if key in reported_funcs:
                continue
            reported_funcs.add(key)

            reasons: List[str] = []
            if fn.cyclomatic > max_cyclomatic:
                reasons.append(f"M={fn.cyclomatic}>{max_cyclomatic}")
            if fn.max_nesting > max_nesting:
                reasons.append(f"depth={fn.max_nesting}>{max_nesting}")
            detail = ", ".join(reasons)
            findings.append(
                Finding(
                    code="SPAGHETTI_SPIKE",
                    severity="MEDIUM",
                    action="WARN",
                    file=fdiff.path,
                    line=start_ln,
                    title=f"Spaghetti `{fn.name}` ({detail})",
                    message=(
                        f"Function `{fn.name}` exceeds complexity guardrails ({detail}). "
                        "Extract helpers or flatten early returns."
                    ),
                    snippet=f"def/fn {fn.name} -> M={fn.cyclomatic}, depth={fn.max_nesting}",
                )
            )

    if repo_dir is not None:
        disk_path = repo_dir / fdiff.path
        if disk_path.is_file():
            fc = ast_complexity.analyze_file(disk_path)
            if fc.parse_error is None:
                evaluate_metrics(fc)
                return findings

    # Fallback: analyze reconstructed new-side hunks from standalone patch
    for hunk in fdiff.hunks:
        reconstructed, line_map = _reconstruct_hunk_new_source(hunk)
        if not reconstructed.strip():
            continue
        fc = ast_complexity.analyze_source(reconstructed, path=fdiff.path, language=lang)
        if fc.parse_error is None:
            evaluate_metrics(fc, line_map=line_map)

    return findings


# ---------------------------------------------------------------------------
# Top-Level Evaluation Entrypoint
# ---------------------------------------------------------------------------

def evaluate_diff(
    diff_text: str,
    *,
    repo_dir: Optional[Union[str, Path]] = None,
    compiled_rules: Optional[Sequence[Dict[str, Any]]] = None,
) -> GateReport:
    """Run all 6 deterministic detectors on a unified diff string."""
    t0 = time.perf_counter()
    repo_path = Path(repo_dir).resolve() if repo_dir is not None else None
    rules_list = list(compiled_rules or [])
    file_diffs = parse_unified_diff(diff_text)

    all_findings: List[Finding] = []
    total_added = 0

    for fdiff in file_diffs:
        total_added += len(fdiff.added_lines)
        all_findings.extend(detect_test_sabotage(fdiff))
        all_findings.extend(detect_error_swallow(fdiff, repo_dir=repo_path))
        all_findings.extend(detect_type_escape(fdiff))
        all_findings.extend(detect_dangerous_shortcut(fdiff))
        all_findings.extend(detect_rule_violations(fdiff, rules_list))
        all_findings.extend(detect_spaghetti_spike(fdiff, repo_dir=repo_path))

    # Deterministic ordering: CRITICAL -> HIGH -> MEDIUM, then file:line
    sev_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}
    all_findings.sort(key=lambda f: (sev_order.get(f.severity, 9), f.file, f.line, f.code))

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return GateReport(
        findings=all_findings,
        files_scanned=len(file_diffs),
        lines_added=total_added,
        rules_loaded=len(rules_list),
        elapsed_ms=elapsed_ms,
    )
