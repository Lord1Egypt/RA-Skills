"""Soft-Rule Hardening Compiler: compiles prose rules into `.hardfence/rules.json`.

Scans repository instruction files (`CLAUDE.md`, `.cursorrules`, `.cursor/rules/*.mdc`,
`.cursor/rules/*.md`) and deterministically extracts explicit Chinese & English
prohibitions into enforceable regex rules with exact `source_file:source_line` provenance.
Zero LLM tokens. Zero external dependencies.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

DEFAULT_OUTPUT_REL = Path(".hardfence") / "rules.json"

# Clauses introducing a recommended replacement (never treat right-hand side as forbidden).
_REPLACEMENT_SPLIT_RE = re.compile(
    r"(?:"
    r";\s*(?:use|prefer|call|import|switch\s+to)\b"
    r"|,\s*(?:use|prefer|call|instead\s+use)\b"
    r"|\buse\s+[^.;,\n]+\s+instead\b"
    r"|\bprefer\s+"
    r"|\binstead\s+of\b"
    r"|[，,；;。]\s*(?:统一使用|改用|请使用|应使用|应当使用|使用|换成|替换为|优先使用|而是使用|而是用)"
    r"|(?:统一使用|改用|请使用|应使用|替换为)"
    r")",
    re.IGNORECASE,
)

# Chinese & English prohibition triggers.
_PROHIBITION_TRIGGER_RE = re.compile(
    r"(?:"
    r"(?:严禁|禁止|不得|不可|不要|切勿|严厉禁止)\s*(?:使用|调用|引入|导入|写|直接调用|直接使用|滥用)?"
    r"|禁用"
    r"|\b(?:forbid|forbidden|prohibit|prohibited|disallow|disallowed|ban|banned)\b"
    r"|\b(?:never|do\s+not|don't|must\s+not|mustn't|should\s+not|shouldn't|cannot|can't)\s+"
    r"(?:use|call|import|invoke|write|introduce|allow)\b"
    r"|\bavoid\s+(?:using|calling|importing)\b"
    r"|\bno\s+(?:raw|direct|bare)\b"
    r")",
    re.IGNORECASE,
)

# Direct extraction right after a prohibition trigger when no backticks exist.
_UNQUOTED_AFTER_TRIGGER_RE = re.compile(
    r"(?:"
    r"(?:严禁|禁止|不得|不可|不要|切勿)\s*(?:直接|裸)?(?:使用|调用|引入|导入|写)\s*(?:裸\s*)?"
    r"|禁用\s*"
    r"|\b(?:forbid|prohibit|disallow|ban)\s+(?:raw\s+|direct\s+|bare\s+|using\s+|calling\s+)?"
    r"|\b(?:never|do\s+not|don't|must\s+not|mustn't|should\s+not|cannot)\s+"
    r"(?:use|call|import|invoke)\s+(?:raw\s+|direct\s+|bare\s+)?"
    r"|\bavoid\s+(?:using|calling|importing)\s+(?:raw\s+|direct\s+)?"
    r"|\bno\s+(?:raw|direct|bare)\s+"
    r")"
    r"([@`#]?[A-Za-z_$][A-Za-z0-9_$.:-]*(?:\(\s*\)|\()?)",
    re.IGNORECASE,
)

_BACKTICK_RE = re.compile(r"`([^`\n]{1,80})`")

_CALL_VERB_RE = re.compile(r"(?:\bcall(?:ing)?\b|\binvoke\b|调用)", re.IGNORECASE)
_RAW_MODIFIER_RE = re.compile(r"(?:\b(?:raw|bare|direct)\b|裸|直接)", re.IGNORECASE)

# Words too generic to compile as unquoted standalone bans.
_STOPWORDS = frozenset(
    {
        "the",
        "a",
        "an",
        "this",
        "that",
        "these",
        "those",
        "it",
        "them",
        "code",
        "file",
        "files",
        "function",
        "functions",
        "method",
        "methods",
        "library",
        "libraries",
        "package",
        "packages",
        "module",
        "modules",
        "api",
        "apis",
        "raw",
        "direct",
        "bare",
        "deprecated",
        "legacy",
        "unsafe",
        "external",
        "third-party",
        "global",
        "local",
        "sync",
        "async",
        "blocking",
        "inline",
        "hardcoded",
        "dynamic",
        "default",
        "new",
        "old",
        "or",
        "and",
        "in",
        "on",
        "to",
        "for",
        "with",
        "from",
    }
)

_VALID_SYMBOL_RE = re.compile(
    r"^(?:@[A-Za-z0-9_/-]+|#[ \t]*[A-Za-z][A-Za-z0-9_ :.-]*|[A-Za-z_$][A-Za-z0-9_$.:-]*(?:\(\s*\)|\()?)$"
)


@dataclass
class CompiledRule:
    id: str
    source_file: str
    source_line: int
    pattern: str
    message: str
    severity: str = "HIGH"
    symbol: str = ""
    raw_directive: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "symbol": self.symbol,
            "source_file": self.source_file,
            "source_line": self.source_line,
            "pattern": self.pattern,
            "message": self.message,
            "severity": self.severity,
            "raw_directive": self.raw_directive,
        }


def _strip_replacement_clause(line: str) -> str:
    """Keep only the prohibition portion of a rule line, dropping positive alternatives."""
    match = _REPLACEMENT_SPLIT_RE.search(line)
    if match:
        prefix = line[: match.start()].strip()
        if prefix:
            return prefix
    return line


def _clean_candidate(raw: str) -> str:
    token = raw.strip().strip(".,;:'\"()[]{}")
    # Restore trailing `(` or `()` if original had call syntax
    stripped = raw.strip()
    if stripped.endswith("()"):
        base = stripped[:-2].strip()
        return f"{base}()"
    if stripped.endswith("("):
        base = stripped[:-1].strip()
        return f"{base}("
    return token


def _symbol_to_regex(symbol: str, *, is_call: bool = False, is_raw: bool = False) -> Optional[str]:
    sym = symbol.strip()
    if not sym:
        return None

    # Special-case TypeScript `any` so English words or identifiers aren't falsely flagged.
    if sym.lower() == "any":
        return r"(?::\s*any\b|\bas\s+any\b|<\s*any\s*>)"

    # Annotations / directives like `@ts-ignore`, `# type: ignore`, `# noqa`
    if sym.startswith("@") or sym.startswith("#"):
        return re.escape(sym)

    # Call form: `fetch()` or `fetch(` or `console.log()`
    if sym.endswith("()") or sym.endswith("("):
        base = sym[:-2] if sym.endswith("()") else sym[:-1]
        base = base.strip()
        if not base:
            return None
        escaped = re.escape(base)
        if "." in base:
            return rf"(?<![.\w]){escaped}\s*\("
        # Prevent matching `obj.fetch(` or `myFetch(` for bare/raw calls
        return rf"(?<![.\w]){escaped}\s*\("

    # Dotted member: `console.log`, `os.system`, `child_process.exec`
    if "." in sym:
        escaped = re.escape(sym)
        if is_call:
            return rf"(?<![.\w]){escaped}\s*\("
        return rf"(?<![.\w]){escaped}\b"

    # Bare identifier: `axios`, `eval`, `lodash`
    escaped = re.escape(sym)
    if is_call:
        return rf"(?<![.\w]){escaped}\s*\("
    if is_raw:
        return rf"(?<![.\w]){escaped}\s*\("
    return rf"\b{escaped}\b"


def _extract_symbols_from_line(line: str) -> List[Tuple[str, bool, bool]]:
    """Return list of `(symbol, is_call, is_raw)` extracted from a prohibition line."""
    if not _PROHIBITION_TRIGGER_RE.search(line):
        return []

    prohibition_part = _strip_replacement_clause(line)
    # Re-verify trigger is still in the left-hand clause
    if not _PROHIBITION_TRIGGER_RE.search(prohibition_part):
        prohibition_part = line

    is_call = bool(_CALL_VERB_RE.search(prohibition_part))
    is_raw = bool(_RAW_MODIFIER_RE.search(prohibition_part))

    results: List[Tuple[str, bool, bool]] = []
    seen = set()

    # 1. Prefer explicit backtick-wrapped tokens in the prohibition clause.
    backticks = _BACKTICK_RE.findall(prohibition_part)
    for raw_tok in backticks:
        tok = _clean_candidate(raw_tok)
        if not tok or not _VALID_SYMBOL_RE.match(tok):
            continue
        if tok.lower() in _STOPWORDS and tok.lower() != "any":
            continue
        key = tok.lower()
        if key not in seen:
            seen.add(key)
            results.append((tok, is_call, is_raw))

    if results:
        return results

    # 2. Fallback to unquoted symbol immediately following a prohibition trigger.
    for match in _UNQUOTED_AFTER_TRIGGER_RE.finditer(prohibition_part):
        raw_tok = match.group(1)
        tok = _clean_candidate(raw_tok)
        if not tok or not _VALID_SYMBOL_RE.match(tok):
            continue
        if tok.lower() in _STOPWORDS and tok.lower() != "any":
            continue
        key = tok.lower()
        if key not in seen:
            seen.add(key)
            results.append((tok, is_call, is_raw))

    return results


def compile_rules_from_text(
    text: str,
    source_file: str,
    start_index: int = 1,
) -> List[CompiledRule]:
    """Compile explicit prohibition lines from a single rule document."""
    rules: List[CompiledRule] = []
    seen_patterns = set()
    lines = text.splitlines()

    in_frontmatter = False
    in_code_fence = False
    rule_idx = start_index

    for lineno, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()

        # Skip YAML frontmatter at top of `.mdc` / `.md` files
        if lineno == 1 and stripped == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            if stripped == "---":
                in_frontmatter = False
            continue

        # Skip fenced code examples (``` ... ```)
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_code_fence = not in_code_fence
            continue
        if in_code_fence:
            continue

        if not stripped or stripped.startswith("#"):
            # Headings alone rarely contain concrete symbol bans unless explicit
            if not _PROHIBITION_TRIGGER_RE.search(stripped):
                continue

        extracted = _extract_symbols_from_line(stripped)
        for symbol, is_call, is_raw in extracted:
            pattern = _symbol_to_regex(symbol, is_call=is_call, is_raw=is_raw)
            if not pattern or pattern in seen_patterns:
                continue
            try:
                re.compile(pattern)
            except re.error:
                continue
            seen_patterns.add(pattern)

            rule_id = f"RULE-{rule_idx:03d}"
            rule_idx += 1
            msg = f"Forbidden `{symbol}` per {source_file}:{lineno}"
            rules.append(
                CompiledRule(
                    id=rule_id,
                    source_file=source_file,
                    source_line=lineno,
                    pattern=pattern,
                    message=msg,
                    severity="HIGH",
                    symbol=symbol,
                    raw_directive=stripped[:160],
                )
            )

    return rules


def discover_rule_files(repo_dir: Union[str, Path]) -> List[Path]:
    """Locate natural-language rule files in a repository in deterministic order."""
    root = Path(repo_dir).resolve()
    candidates: List[Path] = []
    seen = set()

    for rel in ("CLAUDE.md", ".cursorrules", "AGENTS.md"):
        p = root / rel
        if p.is_file():
            seen.add(p.resolve())
            candidates.append(p)

    cursor_rules_dir = root / ".cursor" / "rules"
    if cursor_rules_dir.is_dir():
        for ext in ("*.mdc", "*.md"):
            for p in sorted(cursor_rules_dir.rglob(ext)):
                if p.is_file() and p.resolve() not in seen:
                    seen.add(p.resolve())
                    candidates.append(p)

    return candidates


def compile_repo_rules(
    repo_dir: Union[str, Path],
    extra_files: Optional[Sequence[Union[str, Path]]] = None,
    output_path: Optional[Union[str, Path]] = None,
    write_output: bool = True,
) -> Dict[str, Any]:
    """Scan repo rule files, compile rules, and optionally persist `.hardfence/rules.json`."""
    root = Path(repo_dir).resolve()
    files: List[Path] = discover_rule_files(root)
    seen = {p.resolve() for p in files}

    if extra_files:
        for ef in extra_files:
            p = Path(ef)
            if not p.is_absolute():
                p = (root / p).resolve()
            else:
                p = p.resolve()
            if p.is_file() and p not in seen:
                seen.add(p)
                files.append(p)

    all_rules: List[CompiledRule] = []
    scanned_rel: List[str] = []
    global_seen_patterns = set()
    next_id = 1

    for path in files:
        try:
            rel_str = path.relative_to(root).as_posix()
        except ValueError:
            rel_str = path.name
        scanned_rel.append(rel_str)
        text = path.read_text(encoding="utf-8", errors="replace")
        compiled = compile_rules_from_text(text, source_file=rel_str, start_index=next_id)
        for rule in compiled:
            dedup_key = (rule.pattern, rule.source_file)
            if dedup_key in global_seen_patterns:
                continue
            global_seen_patterns.add(dedup_key)
            rule.id = f"RULE-{next_id:03d}"
            next_id += 1
            all_rules.append(rule)

    payload: Dict[str, Any] = {
        "schema_version": "1.0",
        "compiler": "hardfence/slop-gate",
        "scanned_files": scanned_rel,
        "rule_count": len(all_rules),
        "rules": [r.to_dict() for r in all_rules],
    }

    if write_output:
        target = Path(output_path) if output_path else (root / DEFAULT_OUTPUT_REL)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            errors="replace",
        )
        payload["output_path"] = str(target)

    return payload


def load_compiled_rules(rules_path: Union[str, Path]) -> List[Dict[str, Any]]:
    """Load rules array from a compiled `.hardfence/rules.json` file."""
    path = Path(rules_path)
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return []
    if isinstance(raw, dict) and isinstance(raw.get("rules"), list):
        return [r for r in raw["rules"] if isinstance(r, dict) and r.get("pattern")]
    if isinstance(raw, list):
        return [r for r in raw if isinstance(r, dict) and r.get("pattern")]
    return []
