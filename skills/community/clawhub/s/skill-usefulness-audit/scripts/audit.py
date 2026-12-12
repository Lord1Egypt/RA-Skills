#!/usr/bin/env python3
"""Lightweight, zero-dependency skill inventory, context-tax, and local usage collector."""

from __future__ import annotations

import argparse
import ast
import csv
import json
import math
import os
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

VERSION = "2.0.1"
SELF_SKILL_NAME = "skill-usefulness-audit"

IGNORED_WALK_DIRS = {
    ".git",
    ".tox",
    ".venv",
    "__pycache__",
    "build",
    "dist",
    "node_modules",
    "venv",
}
TEXT_SUFFIXES = {
    ".bash",
    ".cfg",
    ".conf",
    ".env",
    ".fish",
    ".ini",
    ".js",
    ".json",
    ".jsonl",
    ".jsx",
    ".md",
    ".properties",
    ".ps1",
    ".py",
    ".sh",
    ".toml",
    ".ts",
    ".tsx",
    ".txt",
    ".yaml",
    ".yml",
    ".zsh",
}
MAX_SCAN_BYTES = 512 * 1024

SECRET_FILENAME_RE = re.compile(
    r"(?:^|/)(?:\.env(?:\.(?!example$|sample$|template$)[^/]+)?|id_(?:rsa|ed25519))$|\.(?:pem|p12|pfx|key)$",
    re.IGNORECASE,
)
SECRET_CONTENT_PATTERNS = (
    re.compile(r"-----BEGIN ([A-Z ]{0,30}PRIVATE KEY)-----[\s\S]{16,}?-----END \1-----"),
    re.compile(r"\bA[SK]IA[0-9A-Z]{16}\b"),
    re.compile(r"\bsk-(?:proj|ant)-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bgh[po]_[A-Za-z0-9]{30,}\b"),
)
FENCED_BLOCK_RE = re.compile(r"(?m)^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n[\s\S]*?^[ \t]{0,3}\1[ \t]*$")
REF_PATH_RE = re.compile(r"(?<![A-Za-z0-9_/.-])(?:\./)?(references/[A-Za-z0-9_./-]+\.[A-Za-z0-9]{1,10})")
HOST_PROMPT_MARKERS = (
    "available skills",
    "<skills>",
    "<instructions>",
    "# agents.md instructions",
    "### how to use skills",
)
COMMAND_NAME_RE = re.compile(r"<command-name>\s*/?([A-Za-z0-9_.-]+)\s*</command-name>", re.IGNORECASE)
EXPLICIT_INVOKE_RE = re.compile(r"(?:^|[\s(\"'`])[$]([A-Za-z0-9][A-Za-z0-9_.-]{1,63})(?=$|[\s.,;:!?)\"'`])")
SLASH_INVOKE_RE = re.compile(r"(?:^|\s)/([A-Za-z0-9][A-Za-z0-9_.-]{1,63})(?=$|[\s.,;:!?)\"'`])")


@dataclass
class DiscoveredSkill:
    skill_md: Path
    scope: str
    install_paths: list[str]
    is_symlink: bool


@dataclass
class SkillRecord:
    name: str
    description: str
    scope: str
    real_path: str
    install_paths: list[str]
    is_symlink: bool
    description_chars: int
    description_tokens: int
    body_lines: int
    body_tokens: int
    references_count: int
    references_tokens: int
    scripts_count: int
    assets_count: int
    assets_bytes: int
    last_modified: str
    hygiene_flags: list[str] = field(default_factory=list)
    sessions_30d: int = 0
    sessions_window: int = 0
    invocations: int = 0
    last_used: str | None = None
    hosts: list[str] = field(default_factory=list)
    usage_source: str = "none"


def normalize_name(value: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", value.strip().lower()).strip("-")


def norm_posix(path: str | Path) -> str:
    return str(path).replace("\\", "/").rstrip("/").lower()


def is_cjk(char: str) -> bool:
    code = ord(char)
    return (
        0x3040 <= code <= 0x30FF
        or 0x3400 <= code <= 0x4DBF
        or 0x4E00 <= code <= 0x9FFF
        or 0xAC00 <= code <= 0xD7AF
        or 0xF900 <= code <= 0xFAFF
    )


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    ascii_chars = 0
    cjk_chars = 0
    other_chars = 0
    for ch in text:
        if ord(ch) < 128:
            ascii_chars += 1
        elif is_cjk(ch):
            cjk_chars += 1
        else:
            other_chars += 1
    return math.ceil(ascii_chars / 4.0 + cjk_chars * 1.0 + other_chars * 0.75)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def parse_frontmatter(text: str) -> tuple[dict[str, object], str]:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text
    end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
    if end is None:
        return {}, text
    raw_yaml = "".join(lines[1:end])
    body = "".join(lines[end + 1 :]).lstrip("\r\n")

    if yaml is not None:
        try:
            parsed = yaml.safe_load(raw_yaml)
            if isinstance(parsed, dict):
                return parsed, body
        except Exception:
            pass

    # Minimal fallback for name / description (including > and | multiline blocks)
    data: dict[str, object] = {}
    yaml_lines = raw_yaml.splitlines()
    i = 0
    while i < len(yaml_lines):
        line = yaml_lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or line.startswith((" ", "\t")) or ":" not in stripped:
            i += 1
            continue
        key, raw_val = stripped.split(":", 1)
        key = key.strip()
        val = raw_val.strip()
        i += 1
        if val in {">", "|", ">-", "|-"}:
            parts: list[str] = []
            while i < len(yaml_lines):
                nxt = yaml_lines[i]
                if nxt.strip() and not nxt.startswith((" ", "\t")):
                    break
                if nxt.strip():
                    parts.append(nxt.strip())
                i += 1
            sep = " " if val.startswith(">") else "\n"
            data[key] = sep.join(parts)
        else:
            if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
                val = val[1:-1]
            data[key] = val
    return data, body


def default_skill_roots() -> list[Path]:
    cwd = Path.cwd()
    home = Path.home()
    candidates: list[Path] = [
        cwd / "skills",
        cwd / ".agents" / "skills",
        cwd / ".claude" / "skills",
        cwd / ".codex" / "skills",
        cwd / ".cursor" / "skills",
        home / ".agents" / "skills",
        home / ".claude" / "skills",
        home / ".claude" / "plugins" / "cache",
    ]
    codex_home = os.environ.get("CODEX_HOME")
    if codex_home:
        candidates.append(Path(codex_home).expanduser() / "skills")
    candidates.extend(
        [
            home / ".codex" / "skills",
            home / ".gemini" / "antigravity" / "builtin" / "skills",
            home / ".gemini" / "config" / "plugins",
            home / ".openclaw" / "skills",
            home / ".hermes" / "skills",
            home / ".cursor" / "skills",
        ]
    )
    roots: list[Path] = []
    seen: set[str] = set()
    for path in candidates:
        if not path.exists():
            continue
        key = norm_posix(os.path.realpath(path))
        if key not in seen:
            seen.add(key)
            roots.append(path)
    return roots


def classify_scope(install_dir: Path, cwd_real: str) -> str:
    lowered = f"/{norm_posix(install_dir)}/"
    if "/.system/" in lowered or "/antigravity/builtin/skills/" in lowered:
        return "builtin"
    if "/plugins/" in lowered:
        return "plugin"
    if norm_posix(os.path.realpath(install_dir)).startswith(cwd_real + "/") or norm_posix(
        os.path.realpath(install_dir)
    ) == cwd_real:
        return "project"
    return "user"


def discover_skills(roots: list[Path], include_builtin: bool = False) -> tuple[list[DiscoveredSkill], int]:
    """Walk roots following directory symlinks safely and deduplicate by real SKILL.md path."""
    cwd_real = norm_posix(os.path.realpath(Path.cwd()))
    by_real: dict[str, DiscoveredSkill] = {}
    builtin_skipped = 0

    for root in roots:
        if not root.exists():
            continue
        visited_inodes: set[tuple[int, int]] = set()
        for dirpath, dirnames, filenames in os.walk(root, followlinks=True):
            try:
                st = os.stat(dirpath)
                inode = (st.st_dev, st.st_ino)
            except OSError:
                dirnames.clear()
                continue
            if inode in visited_inodes:
                dirnames.clear()
                continue
            visited_inodes.add(inode)

            dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_WALK_DIRS)
            if "SKILL.md" not in filenames:
                continue

            install_dir = Path(os.path.abspath(dirpath))
            skill_md = install_dir / "SKILL.md"
            scope = classify_scope(install_dir, cwd_real)
            dirnames.clear()  # Leaf skill directory; don't recurse into bundled assets/fixtures

            if scope == "builtin" and not include_builtin:
                builtin_skipped += 1
                continue

            real_skill_md = Path(os.path.realpath(skill_md))
            real_key = norm_posix(real_skill_md)
            is_symlink = install_dir.is_symlink() or os.path.realpath(install_dir) != str(install_dir)

            if real_key in by_real:
                entry = by_real[real_key]
                install_str = str(install_dir)
                if install_str not in entry.install_paths:
                    entry.install_paths.append(install_str)
                entry.is_symlink = entry.is_symlink or is_symlink
            else:
                by_real[real_key] = DiscoveredSkill(
                    skill_md=real_skill_md,
                    scope=scope,
                    install_paths=[str(install_dir)],
                    is_symlink=is_symlink,
                )

    entries = sorted(by_real.values(), key=lambda item: norm_posix(item.skill_md))
    return entries, builtin_skipped


def iter_subfiles(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    result: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(directory):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_WALK_DIRS)
        for name in sorted(filenames):
            if name.endswith((".pyc", ".pyo")):
                continue
            result.append(Path(dirpath) / name)
    return result


def inspect_skill(entry: DiscoveredSkill) -> SkillRecord:
    skill_md = entry.skill_md
    skill_dir = skill_md.parent
    raw_text = read_text(skill_md)
    fm, body = parse_frontmatter(raw_text)

    name = str(fm.get("name") or skill_dir.name).strip()
    description = re.sub(r"\s+", " ", str(fm.get("description") or "").strip())

    ref_files = iter_subfiles(skill_dir / "references")
    script_files = iter_subfiles(skill_dir / "scripts")
    asset_files = iter_subfiles(skill_dir / "assets")

    ref_tokens = 0
    for path in ref_files:
        if path.suffix.lower() in TEXT_SUFFIXES and path.stat().st_size <= MAX_SCAN_BYTES:
            ref_tokens += estimate_tokens(read_text(path))

    assets_bytes = sum(p.stat().st_size for p in asset_files if p.exists())

    # Latest mtime across SKILL.md and scripts/references
    mtimes = [skill_md.stat().st_mtime]
    for p in (*ref_files, *script_files):
        try:
            mtimes.append(p.stat().st_mtime)
        except OSError:
            pass
    last_modified = datetime.fromtimestamp(max(mtimes), tz=timezone.utc).date().isoformat()

    hygiene_flags: list[str] = []
    if len(description) < 10:
        hygiene_flags.append("empty-description")

    # Check references hygiene (strip fenced code blocks so examples don't false-positive)
    prose_body = FENCED_BLOCK_RE.sub("", body)
    broken_refs: list[str] = []
    for match in REF_PATH_RE.finditer(prose_body):
        rel = match.group(1).rstrip(".,;:")
        if not (skill_dir / rel).exists() and rel not in broken_refs:
            broken_refs.append(rel)
    if broken_refs:
        hygiene_flags.append(f"broken-ref:{','.join(broken_refs[:3])}")

    if ref_files:
        body_lower = body.lower()
        disclosed = any(
            (p.name.lower() in body_lower) or (p.relative_to(skill_dir).as_posix().lower() in body_lower)
            for p in ref_files
        )
        if not disclosed:
            hygiene_flags.append("orphan-refs")

    # Python script syntax validation
    syntax_bad: list[str] = []
    for path in script_files:
        if path.suffix.lower() != ".py" or path.stat().st_size > MAX_SCAN_BYTES:
            continue
        try:
            ast.parse(read_text(path), filename=str(path))
        except SyntaxError:
            syntax_bad.append(path.relative_to(skill_dir).as_posix())
    if syntax_bad:
        hygiene_flags.append(f"syntax-error:{','.join(syntax_bad[:3])}")

    # Secret / private-file leak check (never echoes matched content)
    root_files = [p for p in skill_dir.iterdir() if p.is_file()]
    secret_hits: list[str] = []
    for path in (*root_files, *script_files, *ref_files, *asset_files):
        rel = path.relative_to(skill_dir).as_posix()
        if SECRET_FILENAME_RE.search(rel):
            secret_hits.append(rel)
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            if path.stat().st_size > MAX_SCAN_BYTES:
                continue
            content = read_text(path)
        except OSError:
            continue
        if any(pat.search(content) for pat in SECRET_CONTENT_PATTERNS):
            secret_hits.append(rel)
    if secret_hits:
        hygiene_flags.append(f"secret-leak:{','.join(dict.fromkeys(secret_hits[:3]))}")

    return SkillRecord(
        name=name,
        description=description,
        scope=entry.scope,
        real_path=str(skill_dir),
        install_paths=list(entry.install_paths),
        is_symlink=entry.is_symlink,
        description_chars=len(description),
        description_tokens=estimate_tokens(description),
        body_lines=len(body.splitlines()),
        body_tokens=estimate_tokens(body),
        references_count=len(ref_files),
        references_tokens=ref_tokens,
        scripts_count=len(script_files),
        assets_count=len(asset_files),
        assets_bytes=assets_bytes,
        last_modified=last_modified,
        hygiene_flags=hygiene_flags,
    )


def default_log_sources() -> list[tuple[str, list[Path]]]:
    home = Path.home()
    sources: list[tuple[str, list[Path]]] = []

    agy_brain = home / ".gemini" / "antigravity" / "brain"
    if agy_brain.is_dir():
        files = sorted(agy_brain.glob("*/.system_generated/logs/transcript.jsonl"))
        if files:
            sources.append(("antigravity", files))

    for host, base, pattern in (
        ("claude-code", home / ".claude" / "projects", "**/*.jsonl"),
        ("codex", home / ".codex" / "sessions", "**/*.jsonl"),
        ("codex", home / ".codex" / "archived_sessions", "*.jsonl"),
        ("openclaw", home / ".openclaw" / "sessions", "**/*.jsonl"),
        ("hermes", home / ".hermes" / "sessions", "**/*.jsonl"),
    ):
        if base.is_dir():
            files = sorted(base.glob(pattern))
            if files:
                sources.append((host, files))
    return sources


def parse_iso_date(value: object) -> date | None:
    if not isinstance(value, str) or len(value) < 10:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def looks_like_host_prompt(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in HOST_PROMPT_MARKERS)


def extract_text_content(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        return "\n".join(parts)
    return ""


def extract_record_signals(obj: dict[str, object]) -> tuple[date | None, list[str], list[str], list[str]]:
    """Return (event_date, tool_texts, explicit_skill_names, user_texts) from one JSONL event."""
    ev_date = parse_iso_date(obj.get("created_at") or obj.get("timestamp"))
    tool_texts: list[str] = []
    explicit_names: list[str] = []
    user_texts: list[str] = []

    ev_type = obj.get("type")

    # 1. Antigravity transcript.jsonl
    if ev_type == "PLANNER_RESPONSE" and isinstance(obj.get("tool_calls"), list):
        for tc in obj["tool_calls"]:
            if not isinstance(tc, dict):
                continue
            args = tc.get("args") or tc.get("arguments")
            if isinstance(args, dict):
                tool_texts.append(json.dumps(args, ensure_ascii=False))
            elif isinstance(args, str):
                tool_texts.append(args)
        return ev_date, tool_texts, explicit_names, user_texts
    if ev_type == "USER_INPUT":
        text = extract_text_content(obj.get("content"))
        if text and not looks_like_host_prompt(text):
            user_texts.append(text)
        return ev_date, tool_texts, explicit_names, user_texts

    # 2. Codex rollout JSONL
    if ev_type in {"event_msg", "session_meta", "turn_context", "world_state", "compacted"}:
        return ev_date, tool_texts, explicit_names, user_texts
    if ev_type == "response_item" and isinstance(obj.get("payload"), dict):
        pl = obj["payload"]
        pt = pl.get("type")
        if pt in {"function_call", "custom_tool_call"}:
            for key in ("arguments", "input"):
                val = pl.get(key)
                if isinstance(val, str):
                    tool_texts.append(val)
                elif isinstance(val, dict):
                    tool_texts.append(json.dumps(val, ensure_ascii=False))
        elif pt == "message" and pl.get("role") == "user":
            text = extract_text_content(pl.get("content"))
            if text and not looks_like_host_prompt(text):
                user_texts.append(text)
        return ev_date, tool_texts, explicit_names, user_texts

    # 3. Claude Code projects JSONL
    if ev_type == "assistant" and isinstance(obj.get("message"), dict):
        content = obj["message"].get("content")
        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                inp = block.get("input")
                if block.get("name") == "Skill" and isinstance(inp, dict) and isinstance(inp.get("skill"), str):
                    explicit_names.append(inp["skill"])
                elif isinstance(inp, dict):
                    tool_texts.append(json.dumps(inp, ensure_ascii=False))
        return ev_date, tool_texts, explicit_names, user_texts
    if ev_type == "user" and isinstance(obj.get("message"), dict):
        text = extract_text_content(obj["message"].get("content"))
        if text and not looks_like_host_prompt(text):
            user_texts.append(text)
        return ev_date, tool_texts, explicit_names, user_texts

    # 4. Generic OpenClaw / Hermes / custom JSONL fallback
    role = str(obj.get("role") or "").lower()
    if role in {"system", "developer"}:
        return ev_date, tool_texts, explicit_names, user_texts
    if isinstance(obj.get("tool_calls"), list):
        for tc in obj["tool_calls"]:
            if isinstance(tc, dict):
                tool_texts.append(json.dumps(tc, ensure_ascii=False))
    if role == "user":
        text = extract_text_content(obj.get("content"))
        if text and not looks_like_host_prompt(text):
            user_texts.append(text)
    return ev_date, tool_texts, explicit_names, user_texts


def collect_local_usage(
    skills: list[SkillRecord],
    days: int,
    extra_log_roots: list[Path] | None = None,
    use_default_logs: bool = True,
) -> dict[str, object]:
    """Scan local JSONL session logs (read-only) to count real skill loads and explicit invocations."""
    sources: list[tuple[str, list[Path]]] = default_log_sources() if use_default_logs else []
    for root in extra_log_roots or []:
        if root.is_dir():
            sources.append(("custom", sorted(root.glob("**/*.jsonl"))))
        elif root.is_file():
            sources.append(("custom", [root]))

    if not skills or not sources:
        return {"log_files_scanned": 0, "log_hosts": []}

    # Build path & explicit-name lookup tables
    path_to_idx: list[tuple[str, int]] = []
    dir_counts: Counter[str] = Counter()
    name_to_idx: dict[str, int] = {}

    for idx, skill in enumerate(skills):
        dir_names = {Path(skill.real_path).name.lower()}
        for install_path in skill.install_paths:
            dir_names.add(Path(install_path).name.lower())
        for dn in dir_names:
            dir_counts[dn] += 1

    for idx, skill in enumerate(skills):
        candidates = {f"{norm_posix(skill.real_path)}/skill.md"}
        for install_path in skill.install_paths:
            candidates.add(f"{norm_posix(install_path)}/skill.md")
        # Unique directory suffix catches relative reads like "my-skill/SKILL.md"
        for dn in {Path(skill.real_path).name.lower(), *(Path(p).name.lower() for p in skill.install_paths)}:
            if dir_counts[dn] == 1:
                candidates.add(f"/{dn}/skill.md")
        for marker in candidates:
            path_to_idx.append((marker, idx))

        for alias in {normalize_name(skill.name), normalize_name(Path(skill.real_path).name)}:
            if alias and alias not in name_to_idx:
                name_to_idx[alias] = idx

    # Match longest paths first to avoid partial collisions
    path_to_idx.sort(key=lambda pair: -len(pair[0]))

    today = date.today()
    now_ts = datetime.now(tz=timezone.utc).timestamp()
    cutoff_ts = now_ts - days * 86400
    cutoff_date = date.fromordinal(today.toordinal() - days)
    cutoff_30d = date.fromordinal(today.toordinal() - 30)

    files_scanned = 0
    hosts_seen: set[str] = set()
    per_skill_hosts: dict[int, set[str]] = {i: set() for i in range(len(skills))}

    for host, files in sources:
        for path in files:
            try:
                mtime = path.stat().st_mtime
            except OSError:
                continue
            if mtime < cutoff_ts:
                continue
            files_scanned += 1
            hosts_seen.add(host)
            file_date = datetime.fromtimestamp(mtime, tz=timezone.utc).date()

            session_hits: dict[int, int] = {}
            session_dates: dict[int, date] = {}
            is_audit_session = False

            try:
                with path.open("r", encoding="utf-8", errors="replace") as handle:
                    for raw_line in handle:
                        lower_line = raw_line.lower()
                        # Fast pre-filter: skip lines that cannot possibly load or invoke a skill
                        if (
                            "skill.md" not in lower_line
                            and '"skill"' not in lower_line
                            and "command-name" not in lower_line
                            and "$" not in raw_line
                            and "/" not in raw_line
                        ):
                            continue
                        try:
                            obj = json.loads(raw_line)
                        except json.JSONDecodeError:
                            continue
                        if not isinstance(obj, dict):
                            continue

                        ev_date, tool_texts, explicit_names, user_texts = extract_record_signals(obj)
                        hit_date = ev_date or file_date
                        if hit_date < cutoff_date:
                            continue

                        matched_indices: list[int] = []
                        for text in tool_texts:
                            norm_text = text.replace("\\\\", "/").replace("\\", "/").lower()
                            if (
                                f"{SELF_SKILL_NAME}/skill.md" in norm_text
                                or f"{SELF_SKILL_NAME}/scripts/audit.py" in norm_text
                                or (
                                    "scripts/audit.py" in norm_text
                                    and any(
                                        tok in norm_text
                                        for tok in (SELF_SKILL_NAME, "--skills-root", "--no-logs", "--include-builtin")
                                    )
                                )
                            ):
                                is_audit_session = True
                            if "skill.md" not in norm_text:
                                continue
                            seen_in_text: set[int] = set()
                            for marker, idx in path_to_idx:
                                if idx not in seen_in_text and marker in norm_text:
                                    matched_indices.append(idx)
                                    seen_in_text.add(idx)

                        for raw_name in explicit_names:
                            norm_name = normalize_name(raw_name)
                            if norm_name == SELF_SKILL_NAME:
                                is_audit_session = True
                            idx = name_to_idx.get(norm_name)
                            if idx is not None:
                                matched_indices.append(idx)

                        for utext in user_texts:
                            for pattern in (COMMAND_NAME_RE, EXPLICIT_INVOKE_RE, SLASH_INVOKE_RE):
                                for m in pattern.finditer(utext):
                                    norm_name = normalize_name(m.group(1))
                                    if norm_name == SELF_SKILL_NAME:
                                        is_audit_session = True
                                    idx = name_to_idx.get(norm_name)
                                    if idx is not None:
                                        matched_indices.append(idx)

                        for idx in matched_indices:
                            session_hits[idx] = session_hits.get(idx, 0) + 1
                            prev = session_dates.get(idx)
                            if prev is None or hit_date > prev:
                                session_dates[idx] = hit_date
            except OSError:
                continue

            if is_audit_session:
                session_hits = {
                    idx: count
                    for idx, count in session_hits.items()
                    if normalize_name(skills[idx].name) == SELF_SKILL_NAME
                }

            for idx, count in session_hits.items():
                skill = skills[idx]
                s_date = session_dates[idx]
                skill.invocations += count
                skill.sessions_window += 1
                if s_date >= cutoff_30d:
                    skill.sessions_30d += 1
                if skill.last_used is None or s_date.isoformat() > skill.last_used:
                    skill.last_used = s_date.isoformat()
                per_skill_hosts[idx].add(host)

    for idx, skill in enumerate(skills):
        skill.hosts = sorted(per_skill_hosts[idx])
        if files_scanned > 0:
            skill.usage_source = "local-logs"

    return {
        "log_files_scanned": files_scanned,
        "log_hosts": sorted(hosts_seen),
    }


def apply_manual_usage(skills: list[SkillRecord], usage_file: Path) -> None:
    if not usage_file.exists():
        raise FileNotFoundError(f"Usage file not found: {usage_file}")

    records: dict[str, dict[str, object]] = {}
    if usage_file.suffix.lower() == ".csv":
        with usage_file.open("r", encoding="utf-8", errors="replace", newline="") as handle:
            for row in csv.DictReader(handle):
                name = normalize_name(row.get("name") or row.get("skill") or "")
                if not name:
                    continue
                records[name] = {
                    "calls": int(float(row.get("calls") or 0)),
                    "sessions_30d": int(float(row["sessions_30d"])) if row.get("sessions_30d") else None,
                    "last_used": row.get("last_used") or row.get("last_used_at") or None,
                }
    else:
        payload = json.loads(read_text(usage_file))
        if isinstance(payload, dict):
            for key, val in payload.items():
                if isinstance(val, (int, float)):
                    records[normalize_name(str(key))] = {"calls": int(val)}
                elif isinstance(val, dict):
                    records[normalize_name(str(key))] = val
        elif isinstance(payload, list):
            for item in payload:
                if not isinstance(item, dict):
                    continue
                name = normalize_name(str(item.get("name") or item.get("skill") or ""))
                if name:
                    records[name] = item

    for skill in skills:
        entry = records.get(normalize_name(skill.name)) or records.get(normalize_name(Path(skill.real_path).name))
        if not entry:
            continue
        calls = int(entry.get("calls") or entry.get("invocations") or 0)
        skill.invocations = max(skill.invocations, calls)
        if entry.get("sessions_30d") is not None:
            skill.sessions_30d = max(skill.sessions_30d, int(entry["sessions_30d"]))
        elif entry.get("recent_30d_calls") is not None:
            skill.sessions_30d = max(skill.sessions_30d, int(entry["recent_30d_calls"]))
        last_used = parse_iso_date(entry.get("last_used") or entry.get("last_used_at"))
        if last_used and (skill.last_used is None or last_used.isoformat() > skill.last_used):
            skill.last_used = last_used.isoformat()
        skill.usage_source = "logs+manual" if skill.usage_source == "local-logs" else "manual"


def render_markdown(summary: dict[str, object], skills: list[SkillRecord]) -> str:
    days = summary["lookback_days"]
    lines = [
        "# Skill Usefulness Audit",
        "",
        f"- **Skills audited**: {summary['skills_count']} (built-in skipped: {summary['builtin_skipped']})",
        f"- **Always-on entry context tax**: {summary['total_description_chars']} chars (~{summary['total_description_tokens']} tokens / turn)",
        f"- **Local session logs scanned**: {summary['log_files_scanned']} files across {', '.join(summary['log_hosts']) or 'none'} (last {days}d)",
        "",
        f"| Skill | Scope | Desc Tok | Body Tok | Refs | Scripts | 30d Sess | {days}d Sess | Calls | Last Used | Hygiene |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for s in skills:
        sym = " (symlink)" if s.is_symlink else ""
        flags = ", ".join(s.hygiene_flags) if s.hygiene_flags else "-"
        last_used = s.last_used or ("never" if s.usage_source != "none" else "unknown")
        lines.append(
            f"| `{s.name}`{sym} | {s.scope} | {s.description_tokens} | {s.body_tokens} | "
            f"{s.references_count} | {s.scripts_count} | {s.sessions_30d} | {s.sessions_window} | "
            f"{s.invocations} | {last_used} | {flags} |"
        )
    return "\n".join(lines) + "\n"


def run(args: argparse.Namespace) -> int:
    roots = [Path(p).expanduser() for p in args.skills_root] if args.skills_root else default_skill_roots()
    entries, builtin_skipped = discover_skills(roots, include_builtin=args.include_builtin)
    if not entries:
        print("No skills found.", file=sys.stderr)
        for root in roots:
            print(f"  searched: {root}", file=sys.stderr)
        return 1

    skills = [inspect_skill(e) for e in entries]

    log_stats: dict[str, object] = {"log_files_scanned": 0, "log_hosts": []}
    if not args.no_logs:
        extra_roots = [Path(p).expanduser() for p in (args.logs_root or [])]
        log_stats = collect_local_usage(
            skills,
            days=args.days,
            extra_log_roots=extra_roots,
            use_default_logs=not args.logs_root,
        )

    if args.usage_file:
        apply_manual_usage(skills, Path(args.usage_file).expanduser())

    skills.sort(key=lambda s: (-s.sessions_30d, -s.sessions_window, -s.invocations, -s.description_tokens, s.name))

    summary = {
        "version": VERSION,
        "skills_count": len(skills),
        "builtin_skipped": builtin_skipped,
        "total_description_chars": sum(s.description_chars for s in skills),
        "total_description_tokens": sum(s.description_tokens for s in skills),
        "lookback_days": args.days,
        **log_stats,
    }
    payload = {"summary": summary, "skills": [asdict(s) for s in skills]}
    markdown = render_markdown(summary, skills)

    if args.markdown_out:
        out = Path(args.markdown_out).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(markdown, encoding="utf-8")

    if args.json_out:
        out = Path(args.json_out).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(markdown, end="")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Audit installed agent skills: context tax, real local usage, and hygiene.")
    p.add_argument("--version", action="version", version=f"skill-usefulness-audit {VERSION}")
    p.add_argument("--skills-root", action="append", help="Skill root directory to scan (repeatable).")
    p.add_argument("--include-builtin", action="store_true", help="Include host built-in/system skills.")
    p.add_argument("--days", type=int, default=90, help="Lookback window in days for local session logs (default: 90).")
    p.add_argument("--no-logs", action="store_true", help="Skip local session log scanning.")
    p.add_argument("--logs-root", action="append", help="Custom directory or JSONL file for session log scanning.")
    p.add_argument("--usage-file", help="Optional manual JSON/CSV usage file to merge.")
    p.add_argument("--json", action="store_true", help="Print structured JSON to stdout instead of Markdown.")
    p.add_argument("--json-out", help="Write structured JSON to file.")
    p.add_argument("--markdown-out", help="Write Markdown table to file.")
    return p


def main(argv: list[str] | None = None) -> int:
    return run(build_parser().parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
