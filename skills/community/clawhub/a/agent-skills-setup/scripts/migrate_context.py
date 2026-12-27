#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Migrate AI coding context and secrets without exposing values in reports or logs."""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import date, datetime, time, timezone
from functools import cache, partial
import contextlib
import gzip
import hashlib
import hmac
import io
import tempfile
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tarfile
import time as _time
from typing import Any, Callable, Iterable


def _ensure_python_311() -> None:
    if sys.version_info >= (3, 11) or os.environ.get("_MIGRATE_CONTEXT_REEXEC") == "1":
        return
    import shutil as _shutil

    py_names = ("python3.14", "python3.13", "python3.12", "python3.11")
    candidates = [found for name in (*py_names, "python3") if (found := _shutil.which(name))]
    for prefix in ("/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.local/bin")):
        candidates.extend(
            p for name in py_names if os.path.isfile(p := os.path.join(prefix, name)) and os.access(p, os.X_OK)
        )
    seen = {os.path.realpath(sys.executable)}
    for cand in candidates:
        real = os.path.realpath(cand)
        if real in seen:
            continue
        seen.add(real)
        try:
            chk = subprocess.run(
                [cand, "-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"],
                capture_output=True, check=False, timeout=5,
            )
            if chk.returncode == 0:
                os.execve(cand, [cand, *sys.argv], {**os.environ, "_MIGRATE_CONTEXT_REEXEC": "1"})
        except OSError:
            continue
    uv_bin = _shutil.which("uv") or os.path.expanduser("~/.local/bin/uv")
    if uv_bin and os.path.isfile(uv_bin) and os.access(uv_bin, os.X_OK):
        os.execve(
            uv_bin,
            [uv_bin, "run", "--no-project", "--python", ">=3.11", "python", *sys.argv],
            {**os.environ, "_MIGRATE_CONTEXT_REEXEC": "1"},
        )
    sys.stderr.write("[migrate_context] ERROR [python_version_too_old]: Python 3.11+ or uv is required (tomllib).\n")
    sys.stdout.write(json.dumps({
        "ok": False, "error": "python_version_too_old",
        "message": "Python 3.11+ or uv is required to run migrate_context.py.",
    }, indent=2) + "\n")
    raise SystemExit(2)


_ensure_python_311()
import tomllib

D = chr(36)  # "$" placeholder prefix to keep template syntax intact
SCHEMA_VERSION = "0.19.0"

PROFILE_ALIASES: dict[str, str] = {
    "claude": "claude-code", "claude-code": "claude-code", "cursor": "cursor",
    "codex": "codex", "vscode": "vscode", "copilot": "copilot-cli",
    "copilot-app": "copilot-cli", "copilot-cli": "copilot-cli",
    "gemini": "gemini-cli", "gemini-cli": "gemini-cli", "antigravity": "antigravity",
    "windsurf": "windsurf", "codeium": "windsurf", "cline": "cline",
    "kilocode": "kilocode", "kilo": "kilocode", "zed": "zed", "opencode": "opencode",
    "kimi-code": "kimi-code", "kimiai": "kimi-code", "qwen-code": "qwen-code",
    "qwen": "qwen-code", "pi": "pi", "trae-cn": "trae-cn", "trae": "trae",
    "kiro": "kiro", "kiro-cli": "kiro", "junie": "junie",
    "codebuddy": "codebuddy", "tencent-codebuddy": "codebuddy",
    "codebuddy-ide": "codebuddy-ide", "tencent-codebuddy-ide": "codebuddy-ide",
    "qoder": "qoder", "qoder-cn": "qoder-cn", "tongyi-lingma": "qoder-cn", "lingma": "qoder-cn",
    "roo-code": "roo-code", "roo": "roo-code",
    "augment-code": "augment-code", "augment": "augment-code", "auggie": "augment-code",
    "factory-droid": "factory-droid", "droid": "factory-droid", "factory": "factory-droid",
    "continue": "continue", "amp": "amp", "sourcegraph-amp": "amp",
    "goose": "goose", "goose-cli": "goose",
    "devin": "devin", "warp": "warp", "openhands": "openhands", "aider": "aider",
    "comate": "comate", "baidu-comate": "comate", "baidu-comate-ide": "comate",
    "minimax-code": "minimax-code", "mistral-vibe": "mistral-vibe",
    "crush": "crush", "forge": "forge", "codely": "codely", "zcode": "zcode",
    "gitlab-duo": "gitlab-duo", "rovodev": "rovodev", "rovo-dev": "rovodev",
    "blackbox": "blackbox", "replit": "replit", "zencoder": "zencoder",
    "openclaw": "openclaw",
    "hermes": "hermes",
    "trae-work": "trae-work",
    "jetbrains-ai": "jetbrains-ai", "jetbrains-air": "jetbrains-ai",
    "ona": "ona", "gitpod": "ona",
    "codebuff": "codebuff", "freebuff": "codebuff",
    "amazon-q": "amazon-q",
    "firebase-studio": "firebase-studio",
    "ibm-bob": "ibm-bob",
    "letta-code": "letta-code",
}
CANONICAL_PROFILES = tuple(dict.fromkeys(PROFILE_ALIASES.values()))
ALL_CATEGORIES = (
    "instructions", "skills", "mcp", "commands", "agents", "hooks", "workflows",
    "plugins", "settings", "scripts", "manifests", "sidecars", "env_secrets", "memory",
)

SENSITIVE_KEY_RE = re.compile(
    r"(?:api[_-]?key|secret|token|password|passwd|pwd|auth|bearer|credential|"
    r"private[_-]?key|access[_-]?key|client[_-]?secret|dsn|connection[_-]?string|"
    r"database[_-]?url|postgres[_-]?url|mysql[_-]?url|redis[_-]?url|mongo[_-]?url|"
    r"webhook|cookie|session|pat\b)",
    re.IGNORECASE,
)
SECRET_VALUE_RE = re.compile(
    r"(?:^sk-[A-Za-z0-9_-]{8,}|^gh[pousr]_[A-Za-z0-9_]{8,}|^github_pat_[A-Za-z0-9_]{10,}|"
    r"^xox[baprs]-[A-Za-z0-9-]{8,}|^AIza[0-9A-Za-z_-]{16,}|^AKIA[0-9A-Z]{12,}|"
    r"^Bearer\s+(?!\$\{|\{env:[A-Za-z_][A-Za-z0-9_]*\})\S+|[a-zA-Z][a-zA-Z0-9+.-]*://[^/\s:@]+:[^/\s@]+@)"
)
PY_ENV_LOOKUP_RE = re.compile(
    r"""os\.(?:environ\[(['"])[A-Za-z_][A-Za-z0-9_]*\1\]|(?:getenv|environ\.get)\((['"])[A-Za-z_][A-Za-z0-9_]*\2\))"""
)
ENV_PLACEHOLDER_RE = re.compile(r"^(?:\$\{(?:env:)?|\{env:)([A-Za-z_][A-Za-z0-9_]*)\}$")
INPUT_PLACEHOLDER_RE = re.compile(r"^\$\{input:([A-Za-z0-9_.-]+)\}$")
BEARER_ENV_RE = re.compile(r"^Bearer\s+(?:\$\{(?:env:)?|\{env:)([A-Za-z_][A-Za-z0-9_]*)\}$", re.IGNORECASE)
URL_USERINFO_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*://)([^/\s:@]+):([^/\s@]+)@(.*)$")
URL_QUERY_SECRET_RE = re.compile(r"([?&](?:token|api_key|apikey|key|secret|password|access_token)=)([^&#\s]+)", re.IGNORECASE)
ARG_SECRET_FLAG_RE = re.compile(r"--?(?:api[-_]?key|token|secret|password|auth[-_]?token|authorization|auth|header|headers)", re.IGNORECASE)
ARG_SECRET_RE = re.compile(
    r"^(--?(?:api[-_]?key|token|secret|password|auth[-_]?token|authorization|auth|header|headers)=)(.+)$",
    re.IGNORECASE,
)
HEADER_LITERAL_RE = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*)[ \t]*:[ \t]*(\S.*)$")
HEADER_SECRET_KEYS = frozenset({
    "authorization", "proxy-authorization", "x-api-key", "api-key", "api_key",
    "access-token", "access_token", "auth-token", "auth_token", "token", "secret",
    "password", "credential", "cookie",
})
INLINE_SECRET_RE = re.compile(
    r"(?<![A-Za-z0-9_-])(?:sk-[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9_]{8,}|"
    r"github_pat_[A-Za-z0-9_]{10,}|xox[baprs]-[A-Za-z0-9-]{8,}|"
    r"AIza[0-9A-Za-z_-]{16,}|AKIA[0-9A-Z]{12,})(?![A-Za-z0-9_-])"
)
BEARER_LITERAL_RE = re.compile(r"\bBearer\s+(?!" + re.escape(D + "{") + r"|\{env:[A-Za-z_][A-Za-z0-9_]*\})[^\s'\"\x60]+")
SECTION_RE = re.compile(
    r"<!-- agent-skills-setup:begin id=([A-Za-z0-9_.:-]+) sha256=([0-9a-f]+) -->\n"
    r"(.*?)<!-- agent-skills-setup:end id=\1 -->\n?",
    re.DOTALL,
)

EXCLUDED_DIR_NAMES = frozenset({
    ".git", "node_modules", "__pycache__", "cache", "caches", "logs", "sessions",
    "chats", "conversations", "tasks", "checkpoints", "worktrees", "embeddings",
    "vector_store", "indexes", "browser_profile", "cookies",
})
EXCLUDED_FILE_NAMES = frozenset({
    "history.json", "history.jsonl", "state.vscdb", "state.vscdb.backup", "cookies.sqlite", "LOCK",
    ".aider.chat.history.md", ".aider.input.history",
})
EXCLUDED_SUFFIXES = (".db", ".sqlite", ".sqlite3", ".sqlite-wal", ".sqlite-shm", ".ldb", ".jsonl", ".log")
GRANT_KEYS = frozenset({"alwaysAllow", "autoApprove", "trust", "trusted", "approvedTools", "approval_policy"})
COMMAND_ENFORCEABLE_KEYS = frozenset({"allowed-tools"})
_VSCODE_DOC_SUFFIXES: dict[str, str] = {"commands": ".prompt.md", "agents": ".agent.md"}


def is_excluded_asset(p: Path, root: Path) -> bool:
    try:
        rel = p.relative_to(root)
    except ValueError:
        rel = p
    return any(part in EXCLUDED_DIR_NAMES for part in rel.parts[:-1]) or p.name in EXCLUDED_FILE_NAMES or p.name.endswith(EXCLUDED_SUFFIXES)


AUTOLOAD_PARTS = (
    (".cursor", "rules"), (".cursor", "skills"), (".cursor", "commands"), (".cursor", "agents"),
    (".claude", "rules"), (".claude", "skills"), (".claude", "commands"), (".claude", "agents"),
    (".codex", "prompts"), (".codex", "agents"), (".codex", "rules"), (".codex", "skills"),
    (".agents", "skills"), (".agents", "rules"), (".agents", "workflows"), (".agents", "agents"), (".agents", "plugins"),
    (".github", "instructions"), (".github", "skills"), (".github", "prompts"), (".github", "agents"), (".github", "hooks"),
    (".windsurf", "rules"), (".windsurf", "skills"), (".windsurf", "workflows"), (".copilot", "agents"),
    (".gemini", "skills"), (".gemini", "commands"), (".gemini", "agents"),
    (".gemini", "config", "rules"), (".gemini", "config", "skills"), (".gemini", "config", "agents"),
    (".gemini", "config", "workflows"), (".gemini", "config", "plugins"), (".gemini", "config", "sidecars"),
    (".gemini", "antigravity", "skills"), (".qwen", "skills"), (".qwen", "commands"), (".qwen", "agents"),
    (".kilo", "skills"), (".kilo", "agents"), (".kilo", "workflows"), (".opencode", "commands"), (".opencode", "agents"),
    (".cline", "workflows"), (".pi", "prompts"),
    (".trae", "rules"), (".trae", "skills"), (".trae", "commands"), (".trae", "agents"),
    (".trae-cn", "rules"), (".trae-cn", "skills"), (".trae-cn", "commands"), (".trae-cn", "agents"),
    (".kiro", "steering"), (".kiro", "skills"), (".kiro", "agents"), (".kiro", "hooks"),
    (".junie", "rules"), (".junie", "skills"), (".junie", "agents"),
    (".codebuddy", "rules"), (".codebuddy", "skills"), (".codebuddy", "commands"), (".codebuddy", "agents"),
    (".qoder", "rules"), (".qoder", "skills"), (".qoder", "commands"), (".qoder", "agents"),
    (".lingma", "rules"), (".lingma", "skills"), (".roo", "rules"), (".roo", "skills"),
    (".augment", "rules"), (".augment", "skills"), (".augment", "commands"), (".augment", "agents"),
    (".factory", "skills"), (".factory", "commands"), (".factory", "droids"),
    (".continue", "rules"), (".continue", "prompts"), (".goose", "skills"),
    (".devin", "rules"), (".devin", "skills"), (".openhands", "skills"),
    (".comate", "rules"), (".comate", "skills"), (".comate", "agents"),
    (".minimax", "skills"), (".vibe", "skills"), (".vibe", "agents"),
    (".crush", "skills"), (".forge", "skills"), (".codely-cli", "skills"),
    (".zcode", "rules"), (".zcode", "skills"),
)


class SafetyRefusalError(Exception):
    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.details = details or {}


def warn_err(msg: str) -> None:
    print(f"[migrate_context] {msg}", file=sys.stderr)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_prefix(val: str) -> str:
    return hashlib.sha256(val.encode("utf-8")).hexdigest()[:8]


_SECRET_FINGERPRINT_KEY = secrets.token_bytes(32)


def secret_fingerprint(val: str) -> str:
    """Return an 8-hex ephemeral per-run keyed HMAC-SHA256 fingerprint for secret values."""
    return hmac.new(_SECRET_FINGERPRINT_KEY, val.encode("utf-8"), hashlib.sha256).hexdigest()[:8]


def slugify(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip()).strip("-").lower() or "item"


def act(cat: str, item_id: str, outcome: str, dst: Path | str | None = None, **extra: Any) -> dict[str, Any]:
    d: dict[str, Any] = {"category": cat, "id": item_id, "outcome": outcome}
    if dst is not None:
        d["destination"] = str(dst)
    d.update({k: v for k, v in extra.items() if v is not None})
    return d


def _handoff(
    cat: str, item_id: str, *, src_profile: str, dst_profile: str,
    src_path: Path | str | None, intended_target: Path | str | None,
    reason: str, guidance: str, has_secrets: bool = False,
) -> dict[str, Any]:
    return act(
        cat, item_id, "agent_handoff", source_profile=src_profile, target_profile=dst_profile,
        reason=reason, guidance=guidance,
        source_path=str(src_path) if src_path is not None else None,
        intended_target=str(intended_target) if intended_target is not None else None,
        has_secrets=True if has_secrets else None,
    )


def resolve_profile(name: str) -> str:
    key = name.strip().lower()
    if key not in PROFILE_ALIASES:
        raise SafetyRefusalError("unknown_profile", f"Unknown profile '{name}'. Supported: {', '.join(sorted(PROFILE_ALIASES))}")
    return PROFILE_ALIASES[key]


def parse_categories(raw: str) -> set[str]:
    if not raw or raw.strip().lower() == "all":
        return set(ALL_CATEGORIES)
    alias_map = {"rules": "instructions", "env": "env_secrets", "secrets": "env_secrets", "config": "settings"}
    out: set[str] = set()
    for part in raw.split(","):
        p = alias_map.get(part.strip().lower(), part.strip().lower())
        if p not in ALL_CATEGORIES:
            raise SafetyRefusalError("unknown_category", f"Unknown category '{part}'. Valid: {', '.join(ALL_CATEGORIES)}")
        out.add(p)
    return out


# --- Containment, 0700/0600 Atomic Writes, Private Backups, Git Guard ---


def _lexical_abs(raw: str | Path) -> Path:
    return Path(os.path.abspath(Path(raw).expanduser()))


def validate_contained(path: Path, root: Path, label: str = "path") -> None:
    root_res = root.resolve()
    try:
        rel = path.relative_to(root)
    except ValueError:
        try:
            rel = path.resolve(strict=False).relative_to(root_res)
        except ValueError as exc:
            raise SafetyRefusalError("path_outside_root", f"{label} escapes authorized root: {path}") from exc
    if ".." in rel.parts:
        raise SafetyRefusalError("path_traversal", f"Rejected '..' traversal in {label}")
    cur = root
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink() and not cur.resolve().is_relative_to(root_res):
            raise SafetyRefusalError("symlink_escape", f"Symlink escapes authorized root in {label}: {cur.name}", {"entry": str(rel)})
    if (path.exists() or path.is_symlink()) and not path.resolve(strict=False).is_relative_to(root_res):
        raise SafetyRefusalError("symlink_escape", f"Resolved {label} escapes authorized root: {rel}", {"entry": str(rel)})


def _resolve_cli_endpoint(
    raw: str | Path, *, ws_lex: Path, ws: Path, home_lex: Path, home: Path, label: str, forbid_root: bool = False,
) -> tuple[Path, Path]:
    path = _lexical_abs(raw)
    if forbid_root and path == Path(path.anchor):
        raise SafetyRefusalError("invalid_destination", f"Destination cannot be filesystem root: {path}")
    for cand_root in (ws_lex, ws, home_lex, home):
        if path.is_relative_to(cand_root):
            validate_contained(path, cand_root, label)
            return path, cand_root.resolve()
    anc = path.parent if path != Path(path.anchor) else path
    while anc != Path(anc.anchor) and not anc.exists():
        anc = anc.parent
    probe = path
    while probe != Path(probe.anchor):
        if probe.is_symlink() and probe.parent != Path(probe.anchor):
            raise SafetyRefusalError("symlink_escape", f"Symlink not permitted on external endpoint {label}: {probe.name}", {"entry": str(probe)})
        probe = probe.parent
    validate_contained(path, anc, label)
    return path, anc.resolve()


def is_inside_autoload_dir(candidate: Path, workspace: Path, home: Path, product_roots: tuple[Path, ...] = ()) -> bool:
    cand = candidate.resolve(strict=False)
    if any(cand.is_relative_to(root.resolve(strict=False)) for root in product_roots):
        return True
    for base in (workspace.resolve(strict=False), home.resolve(strict=False)):
        for parts in AUTOLOAD_PARTS:
            auto_dir = base.joinpath(*parts)
            if cand == auto_dir or cand.is_relative_to(auto_dir):
                return True
    return False


@cache
def _windows_user_sid() -> str:
    system_root = os.environ.get("SystemRoot")
    if not system_root:
        raise ValueError("SystemRoot environment variable is missing")
    whoami = Path(system_root) / "System32" / "whoami.exe"
    result = subprocess.check_output([str(whoami), "/user", "/fo", "csv", "/nh"], timeout=10)
    match = re.search(rb'"(S-1-[0-9-]+)"\s*$', result)
    if not match:
        raise ValueError("Windows account SID unavailable")
    return match.group(1).decode("ascii")


def _require_private_windows_path(path: Path) -> None:
    """Accept only an owner, SYSTEM and administrators DACL. Never rewrite shared ACLs."""
    import ctypes

    descriptor = ctypes.c_void_p()
    sddl = ctypes.c_wchar_p()
    security = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    info = 0x1 | 0x4
    try:
        error = security.GetNamedSecurityInfoW(str(path), 1, info, None, None, None, None, ctypes.byref(descriptor))
        if error:
            raise ctypes.WinError(error)
        if not security.ConvertSecurityDescriptorToStringSecurityDescriptorW(descriptor, 1, info, ctypes.byref(sddl), None):
            raise ctypes.WinError(ctypes.get_last_error())
        user = _windows_user_sid()
        owner, separator, dacl = (sddl.value or "").removeprefix("O:").partition("D:")
        approved = {user, "SY", "BA"}
        entries = re.fullmatch(r"[A-Z]*((?:\([^()]+\))+)", dacl)
        if separator and owner in approved and entries:
            for ace in re.findall(r"\(([^()]+)\)", entries[1]):
                kind, *fields = ace.split(";")
                if len(fields) != 5 or kind not in {"A", "D"} or (kind == "A" and fields[-1] not in approved | {"OW"}):
                    break
            else:
                return
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SafetyRefusalError("unsafe_windows_acl", f"Cannot verify private access to {path.name}") from error
    finally:
        if sddl:
            kernel.LocalFree(ctypes.cast(sddl, ctypes.c_void_p))
        if descriptor:
            kernel.LocalFree(descriptor)
    raise SafetyRefusalError("unsafe_windows_acl", f"Private Windows ACL required for {path.name}")


def apply_private_mode(path: Path, mode: int) -> None:
    if os.name == "nt":
        _require_private_windows_path(path)
    else:
        os.chmod(path, mode)


def _ensure_private_if_needed(path: Path, *, has_secrets: bool, executable: bool = False, dry_run: bool = False) -> None:
    if not dry_run and has_secrets and path.exists():
        apply_private_mode(path, 0o700 if executable else 0o600)


def ensure_dir(path: Path, private: bool = False, dry_run: bool = False) -> None:
    if dry_run:
        return
    if not private:
        path.mkdir(parents=True, exist_ok=True)
        return
    missing: list[Path] = []
    cur = path
    while not cur.exists():
        missing.append(cur)
        if cur.parent == cur:
            break
        cur = cur.parent
    for d in reversed(missing):
        d.mkdir(mode=0o700, exist_ok=True)
        apply_private_mode(d, 0o700)
    if path.is_dir():
        apply_private_mode(path, 0o700)


@contextlib.contextmanager
def _locked_target_file(dst_path: Path, *, dry_run: bool = False):
    """Serialize read-modify-write config merges across processes via OS file locks."""
    if dry_run:
        yield
        return
    key = hashlib.sha256(str(dst_path.resolve()).encode("utf-8")).hexdigest()[:16]
    lock_path = Path(tempfile.gettempdir()) / f"agent-skills-setup-{key}.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+b") as lock_stream:
        if os.name == "nt":
            import msvcrt
            lock_stream.seek(0)
            msvcrt.locking(lock_stream.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                lock_stream.seek(0)
                msvcrt.locking(lock_stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock_stream.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock_stream.fileno(), fcntl.LOCK_UN)


def atomic_write_bytes(
    dst: Path, data: bytes, *, mode: int = 0o644, private_parent: bool = False,
    dry_run: bool = False, no_replace: bool = False,
) -> None:
    if dry_run:
        return
    ensure_dir(dst.parent, private=private_parent, dry_run=False)
    tmp = dst.parent / f".{dst.name}.tmp-{os.getpid()}-{os.urandom(4).hex()}"
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
    fd = os.open(str(tmp), flags, mode)
    try:
        try:
            if os.name == "nt" and mode & 0o077 == 0:
                _require_private_windows_path(tmp)
            remaining = memoryview(data)
            while remaining:
                written = os.write(fd, remaining)
                if written <= 0:
                    raise OSError("atomic write made no progress")
                remaining = remaining[written:]
            os.fsync(fd)
        finally:
            os.close(fd)
        os.chmod(tmp, mode)
        if no_replace:
            # Publish the complete private backup without replacing a concurrent winner.
            os.link(tmp, dst)
        else:
            os.replace(tmp, dst)
    finally:
        tmp.unlink(missing_ok=True)


def git_path_status(target: Path) -> str:
    resolved_target = target.resolve(strict=False)
    probe = resolved_target.parent
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    try:
        res = subprocess.run(["git", "-C", str(probe), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True, check=False, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return "not-git"
    if res.returncode != 0 or res.stdout.strip() != "true":
        return "not-git"
    rel = resolved_target.relative_to(probe).as_posix()
    if subprocess.run(["git", "-C", str(probe), "ls-files", "--error-unmatch", "--", rel], capture_output=True, text=True, check=False, timeout=5).returncode == 0:
        return "tracked"
    ig = subprocess.run(["git", "-C", str(probe), "check-ignore", "-q", "--", rel], capture_output=True, text=True, check=False, timeout=5)
    return "ignored" if ig.returncode == 0 else "untracked-unignored"


class BackupManager:
    def __init__(self, backup_dir: Path | None, home: Path, workspace: Path, dry_run: bool, product_roots: tuple[Path, ...] = ()) -> None:
        self.home = home.resolve(strict=False)
        self.workspace = workspace.resolve(strict=False)
        self.dry_run = dry_run
        self.backed_up: dict[Path, Path] = {}
        if backup_dir is None:
            self.root: Path | None = None
            return
        self.root = backup_dir.expanduser().resolve(strict=False)
        if is_inside_autoload_dir(self.root, workspace, home, product_roots):
            raise SafetyRefusalError("unsafe_backup_dir", f"Backup dir sits inside an auto-loaded context path: {self.root}")
        if git_path_status(self.root) == "tracked":
            raise SafetyRefusalError("unsafe_backup_dir", f"Backup dir must not be Git-tracked: {self.root}")

    def backup_if_exists(self, target: Path) -> str | None:
        if self.root is None or not target.exists() or target.is_dir():
            return None
        resolved = target.resolve(strict=False)
        if resolved in self.backed_up:
            return str(self.backed_up[resolved])
        if resolved.is_relative_to(self.workspace):
            rel = Path("workspace") / resolved.relative_to(self.workspace)
        elif resolved.is_relative_to(self.home):
            rel = Path("home") / resolved.relative_to(self.home)
        else:
            rel = Path("external") / f"{sha256_prefix(str(resolved))}-{resolved.name}"
        bpath = self.root / rel
        validate_contained(bpath, self.root, "backup_file")
        for part in (*bpath.parents, bpath):
            if part.is_relative_to(self.root) and part.is_symlink():
                raise SafetyRefusalError("unsafe_backup_path", "Backup paths cannot contain symlinks")
        if bpath.resolve(strict=False) == resolved:
            raise SafetyRefusalError(
                "backup_target_collision",
                "Rollback backup would point to the destination itself. Choose a different --backup-dir.",
                {"path": str(bpath)},
            )
        conflict = "An earlier rollback backup already exists. Choose a new --backup-dir."
        if bpath.exists():
            raise SafetyRefusalError("backup_already_exists", conflict, {"path": str(bpath)})
        if not self.dry_run:
            ensure_dir(self.root, private=True, dry_run=False)
            try:
                atomic_write_bytes(bpath, target.read_bytes(), mode=0o600, private_parent=True, dry_run=False, no_replace=True)
            except FileExistsError as exc:
                raise SafetyRefusalError("backup_already_exists", conflict, {"path": str(bpath)}) from exc
        self.backed_up[resolved] = bpath
        return str(bpath)


# --- JSONC, Frontmatter, Markdown Section Merge, Secret Inspection ---


def _consume_json_string(text: str, start: int) -> int:
    i, n, esc = start + 1, len(text), False
    while i < n:
        ch = text[i]
        i += 1
        if esc:
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == '"':
            break
    return i


def strip_jsonc(text: str) -> str:
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            end = _consume_json_string(text, i)
            out.append(text[i:end])
            i = end
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] not in "\r\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                if text[i] in "\r\n":
                    out.append(text[i])
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    cleaned = "".join(out)
    res: list[str] = []
    i, m = 0, len(cleaned)
    while i < m:
        ch = cleaned[i]
        if ch == '"':
            end = _consume_json_string(cleaned, i)
            res.append(cleaned[i:end])
            i = end
        elif ch == ",":
            j = i + 1
            while j < m and cleaned[j] in " \t\r\n":
                j += 1
            if j >= m or cleaned[j] not in "]}":
                res.append(ch)
            i += 1
        else:
            res.append(ch)
            i += 1
    return "".join(res)


def load_jsonc(text: str) -> Any:
    s = strip_jsonc(text).strip()
    return json.loads(s) if s else {}


def _load_json_dict(raw: Path | bytes | str) -> dict[str, Any]:
    text = raw.read_text(encoding="utf-8") if isinstance(raw, Path) else (raw.decode("utf-8") if isinstance(raw, bytes) else raw)
    loaded = load_jsonc(text)
    return loaded if isinstance(loaded, dict) else {}


def split_globs(raw: Any) -> list[str]:
    if raw is None or raw is False:
        return []
    if isinstance(raw, list):
        return [g for item in raw for g in split_globs(item)]
    s = str(raw).strip()
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        s = s[1:-1].strip()
    if not s:
        return []
    parts, buf, depth, q = [], [], 0, None
    for ch in s:
        if q:
            if ch == q:
                q = None
            else:
                buf.append(ch)
        elif ch in ('"', "'"):
            q = ch
        elif ch == "{":
            depth += 1
            buf.append(ch)
        elif ch == "}":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch == "," and depth == 0:
            if tok := "".join(buf).strip():
                parts.append(tok)
            buf = []
        else:
            buf.append(ch)
    if tail := "".join(buf).strip():
        parts.append(tail)
    return parts


def strip_yaml_comment(value: str) -> str:
    quote, escaped = None, False
    for i, ch in enumerate(value):
        prev = value[i - 1] if i else ""
        if quote:
            if escaped:
                escaped = False
            elif quote == '"' and ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        elif ch == "#" and (not i or prev.isspace()):
            return value[:i].rstrip()
        elif ch in ("'", '"') and (not i or prev.isspace() or prev in "[,{:"):
            quote = ch
    return value.rstrip()


def parse_scalar_yaml(val: str) -> Any:
    v = strip_yaml_comment(val).strip()
    if not v:
        return ""
    if v in ("true", "True"):
        return True
    if v in ("false", "False"):
        return False
    if v in ("null", "None", "~"):
        return None
    if v.startswith("[") and v.endswith("]"):
        return split_globs(v[1:-1]) if v[1:-1].strip() else []
    if v.startswith('"') and v.endswith('"'):
        return re.sub(r'\\(["\\])', r'\1', v[1:-1])
    if v.startswith("'") and v.endswith("'"):
        return v[1:-1]
    return int(v) if re.fullmatch(r"-?\d+", v) else v


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    # A UTF-8 signature is outside the document, not part of its first
    # delimiter. Keep an unrecognized/plain document byte-for-byte as before.
    document = text.removeprefix("\ufeff")
    if not document.startswith("---"):
        return {}, text
    lines = document.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text
    # A literal or folded YAML field can contain an indented "---" as data.
    # Only a closing marker at column zero ends the frontmatter.
    end_idx = next((i for i in range(1, len(lines)) if lines[i].rstrip(" \t\r\n") == "---"), None)
    if end_idx is None:
        return {}, text
    body = "".join(lines[end_idx + 1 :]).lstrip("\r\n")
    meta: dict[str, Any] = {}
    cur_key: str | None = None
    cur_list: list[Any] | None = None
    cur_folded: list[str] | None = None
    for raw_line in lines[1:end_idx]:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if cur_folded is not None and cur_key is not None:
            if indent > 0:
                cur_folded.append(stripped)
                continue
            meta[cur_key] = " ".join(cur_folded)
            cur_folded = None
        # A block sequence used as a mapping value may start at the same
        # column as its key. Recognize it only for a pending list, not
        # after an unrelated scalar field.
        if stripped.startswith("- ") and cur_key is not None and (indent > 0 or cur_list is not None):
            if cur_list is None:
                cur_list = meta[cur_key] = []
            cur_list.append(parse_scalar_yaml(stripped[2:]))
            continue
        if ":" in raw_line and indent == 0:
            key, rest = raw_line.split(":", 1)
            cur_key, cur_list = key.strip(), None
            rs = strip_yaml_comment(rest).strip()
            if rs in (">", ">-", "|", "|-"):
                cur_folded, meta[cur_key] = [], ""
            elif rs == "":
                cur_list = meta[cur_key] = []
            else:
                meta[cur_key] = parse_scalar_yaml(rs)
    if cur_folded is not None and cur_key is not None:
        meta[cur_key] = " ".join(cur_folded)
    return meta, body


def yaml_quote(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render_frontmatter(meta: dict[str, Any], body: str) -> str:
    lines = ["---"]
    for k, v in meta.items():
        if v is None:
            continue
        if isinstance(v, bool):
            lines.append(f"{k}: {'true' if v else 'false'}")
        elif isinstance(v, list):
            if v:
                lines.append(f"{k}:")
                lines.extend(f"  - {yaml_quote(str(x))}" for x in v)
        elif isinstance(v, (int, float)):
            lines.append(f"{k}: {v}")
        else:
            sv = str(v)
            q = any(c in sv for c in '*?[]{}:,#&!|>%@`"') or sv != sv.strip()
            lines.append(f"{k}: {yaml_quote(sv) if q else sv}")
    lines.append("---")
    return "\n".join(lines) + "\n" + (body if body.endswith("\n") else body + "\n")


def _double_newline_sep(existing: str) -> str:
    return "" if existing.endswith("\n\n") else ("\n" if existing.endswith("\n") else "\n\n")


def merge_markdown_section(existing: str, section_id: str, body: str) -> tuple[str, str]:
    stripped = body.strip()
    norm_body = stripped + "\n"
    digest = sha256_bytes(norm_body.encode("utf-8"))[:12]
    for match in SECTION_RE.finditer(existing):
        if match.group(1) != section_id:
            continue
        if match.group(2) != digest:
            return existing, "conflict"
        actual = sha256_bytes((match.group(3).strip() + "\n").encode("utf-8"))[:12]
        return existing, "noop" if actual == digest else "conflict"
    if stripped and stripped == existing.strip():
        return existing, "noop"
    block = f"<!-- agent-skills-setup:begin id={section_id} sha256={digest} -->\n{norm_body}<!-- agent-skills-setup:end id={section_id} -->\n"
    return (block if not existing else existing + _double_newline_sep(existing) + block), "added"


BENIGN_ENV_KEYS = frozenset({
    "NODE_ENV", "ENVIRONMENT", "ENV", "PATH", "PORT", "HOST", "HOSTNAME",
    "LOG_LEVEL", "DEBUG", "RUST_LOG", "PYTHONPATH", "PYTHONUNBUFFERED",
    "NODE_OPTIONS", "LANG", "LC_ALL", "TZ", "NO_COLOR", "FORCE_COLOR",
    "CI", "TMPDIR", "TMP", "TEMP",
})


def _env_var_token(raw: str) -> str:
    return slugify(raw).upper().replace("-", "_")


def _is_env_or_input_placeholder(value: str) -> bool:
    return bool(ENV_PLACEHOLDER_RE.match(value) or INPUT_PLACEHOLDER_RE.match(value))


def _looks_like_placeholder(v: Any) -> bool:
    return isinstance(v, str) and bool(_is_env_or_input_placeholder(v) or BEARER_ENV_RE.match(v))


def _format_env_ref(var_name: str, *, vscode: bool = False, opencode: bool = False) -> str:
    if opencode:
        return f"{{env:{var_name}}}"
    return f"${{env:{var_name}}}" if vscode else f"${{{var_name}}}"


def _normalize_placeholder_ref(value: str, *, vscode: bool = False, opencode: bool = False, allow_bearer: bool = False) -> str | None:
    if allow_bearer and (bm := BEARER_ENV_RE.match(value)):
        return f"Bearer {_format_env_ref(bm.group(1), vscode=vscode, opencode=opencode)}"
    if em := ENV_PLACEHOLDER_RE.match(value):
        return _format_env_ref(em.group(1), vscode=vscode, opencode=opencode)
    return None


def _str_dict(mapping: Any) -> dict[str, str]:
    return {str(k): str(v) for k, v in (mapping or {}).items()}


def is_secret_kv(key: str, value: str) -> bool:
    if not value or _looks_like_placeholder(value):
        return False
    if SENSITIVE_KEY_RE.search(key) or SECRET_VALUE_RE.search(value):
        return True
    if key.upper() in BENIGN_ENV_KEYS or value.lower() in ("true", "false") or re.fullmatch(r"-?\d+(?:\.\d+)?", value):
        return False
    return True


def inspect_url_secrets(url: str) -> tuple[str, list[dict[str, str]]]:
    found: list[dict[str, str]] = []
    redacted = url
    if (m := URL_USERINFO_RE.match(redacted)) and not ENV_PLACEHOLDER_RE.match(m.group(3)):
        found.append({"name": "url_password", "sha256_prefix": secret_fingerprint(m.group(3))})
        redacted = f"{m.group(1)}{m.group(2)}:${{URL_PASSWORD}}@{m.group(4)}"

    def _q_repl(match: re.Match[str]) -> str:
        prefix, val = match.group(1), match.group(2)
        if _is_env_or_input_placeholder(val):
            return match.group(0)
        pname = prefix[1:-1]
        found.append({"name": f"url_query:{pname}", "sha256_prefix": secret_fingerprint(val)})
        return f"{prefix}${{{pname.upper()}}}"

    return URL_QUERY_SECRET_RE.sub(_q_repl, redacted), found


def _is_placeholder_arg_value(val: str) -> bool:
    hl = HEADER_LITERAL_RE.match(val)
    return _looks_like_placeholder(hl.group(2) if hl else val)


def inspect_args_secrets(args: list[str]) -> tuple[list[str], list[dict[str, str]]]:
    found: list[dict[str, str]] = []
    redacted_args: list[str] = []
    pending_flag: str | None = None
    for idx, arg in enumerate(args):
        if pending_flag is not None:
            fk = _env_var_token(pending_flag)
            if not _is_placeholder_arg_value(arg):
                found.append({"name": f"arg:{fk}", "sha256_prefix": secret_fingerprint(arg)})
                redacted_args.append(f"${{{fk}}}")
            else:
                redacted_args.append(arg)
            pending_flag = None
            continue
        if ARG_SECRET_FLAG_RE.fullmatch(arg):
            pending_flag = arg.lstrip("-")
            redacted_args.append(arg)
            continue
        if (hl := HEADER_LITERAL_RE.match(arg)) and hl.group(1).lower() in HEADER_SECRET_KEYS and not _looks_like_placeholder(hl.group(2)):
            fk = _env_var_token(hl.group(1))
            found.append({"name": f"arg:{fk}", "sha256_prefix": secret_fingerprint(hl.group(2))})
            redacted_args.append(f"{hl.group(1)}:{D}{{{fk}}}")
            continue
        if (m := ARG_SECRET_RE.match(arg)) and not _is_placeholder_arg_value(m.group(2)):
            fk = _env_var_token(m.group(1).rstrip("=").lstrip("-"))
            found.append({"name": f"arg:{fk}", "sha256_prefix": secret_fingerprint(m.group(2))})
            redacted_args.append(f"{m.group(1)}${{{fk}}}")
            continue
        is_url = re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", arg) is not None
        if (SECRET_VALUE_RE.search(arg) or is_url) and not ENV_PLACEHOLDER_RE.match(arg):
            r_url, u_sec = inspect_url_secrets(arg)
            if u_sec:
                found.extend(u_sec)
                redacted_args.append(r_url)
            elif is_url:
                redacted_args.append(arg)
            else:
                found.append({"name": f"arg[{idx}]", "sha256_prefix": secret_fingerprint(arg)})
                redacted_args.append(f"${{SECRET_ARG_{idx}}}")
            continue
        redacted_args.append(arg)
    return redacted_args, found


def is_project_dotenv(name: str) -> bool:
    return "/" not in name and (name == ".env" or (name.startswith(".env.") and name != ".env.example"))


def _find_unescaped_quote(s: str, quote: str, start: int = 0) -> int | None:
    esc = False
    for idx in range(start, len(s)):
        ch = s[idx]
        if esc:
            esc = False
        elif quote == '"' and ch == "\\":
            esc = True
        elif ch == quote:
            return idx
    return None


def parse_dotenv_secrets(text: str, redact: bool = False) -> tuple[str, list[dict[str, str]]]:
    secrets: list[dict[str, str]] = []
    out_lines: list[str] = []
    lines = text.splitlines(keepends=True)
    i, n = 0, len(lines)
    while i < n:
        raw = lines[i]
        s = raw.strip()
        if not s or s.startswith("#") or "=" not in s:
            out_lines.append(raw)
            i += 1
            continue
        lhs, rhs = raw.split("=", 1)
        key = re.sub(r"^export[ \t]+", "", lhs.strip())
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            out_lines.append(raw)
            i += 1
            continue
        val = rhs.lstrip(" \t")
        span = [raw]
        if val and val[0] in ('"', "'"):
            q = val[0]
            close_idx = _find_unescaped_quote(val, q, 1)
            if close_idx is not None:
                unq = val[1:close_idx]
            else:
                parts = [val[1:]]
                while i + 1 < n:
                    i += 1
                    cont = lines[i]
                    span.append(cont)
                    c_end = _find_unescaped_quote(cont, q, 0)
                    if c_end is not None:
                        parts.append(cont[:c_end])
                        break
                    parts.append(cont)
                unq = "".join(parts)
        else:
            unq = re.split(r"\s+#", val.strip(), maxsplit=1)[0].strip()

        has_inline_tok = bool(SECRET_VALUE_RE.search(unq) or INLINE_SECRET_RE.search(unq) or BEARER_LITERAL_RE.search(unq))
        is_dotenv_secret = bool(SENSITIVE_KEY_RE.search(key) or has_inline_tok or key.upper().endswith(("_KEY", "_SECRET", "_TOKEN", "_PASSWORD", "_PWD")))
        if unq and not (_looks_like_placeholder(unq) or PY_ENV_LOOKUP_RE.fullmatch(unq)) and is_dotenv_secret:
            secrets.append({"name": key, "sha256_prefix": secret_fingerprint(unq)})
            if redact:
                out_lines.append(f"{lhs.rstrip()}=" + ("\n" if span[-1].endswith("\n") else ""))
                i += 1
                continue
        out_lines.extend(span)
        i += 1
    return "".join(out_lines), secrets


# --- Normalized MCP & Surgical Readers/Writers ---


@dataclass
class NormalizedMcp:
    name: str
    transport: str
    command: str | None = None
    args: list[str] = field(default_factory=list)
    url: str | None = None
    cwd: str | None = None
    env: dict[str, str] = field(default_factory=dict)
    headers: dict[str, str] = field(default_factory=dict)
    disabled: bool = False
    timeout: int | float | None = None
    startup_timeout_sec: int | float | None = None
    tool_timeout_sec: int | float | None = None
    bundle_import: bool = False
    tool_allow: list[str] = field(default_factory=list)
    tool_deny: list[str] = field(default_factory=list)
    knob_only: bool = False
    stripped_grants: list[str] = field(default_factory=list)
    source_profile: str = ""

    def header_binding(self, key: str, value: str) -> str:
        token = _env_var_token(f"{self.name}-{key}")
        return ("Bearer " if value.lower().startswith("bearer ") else "") + f"${{{token}}}"

    def deferred_reason(self) -> str | None:
        fields = [self.command or "", self.url or "", self.cwd or "", *self.args, *self.env.values(), *self.headers.values()]
        if any("${input:" in value for value in fields):
            return "VS Code input declarations need manual rebinding"
        if self.bundle_import and self.cwd and (Path(self.cwd).is_absolute() or PureWindowsPath(self.cwd).anchor):
            return "Absolute workspace path needs destination rebinding"
        return None

    def secret_summary(self) -> tuple[bool, list[dict[str, str]]]:
        items: list[dict[str, str]] = []
        if self.url:
            items.extend(inspect_url_secrets(self.url)[1])
        if self.args:
            items.extend(inspect_args_secrets(self.args)[1])
        items.extend({"name": k, "sha256_prefix": secret_fingerprint(v)} for k, v in sorted(self.env.items()) if is_secret_kv(k, v))
        items.extend({"name": f"header:{k}", "sha256_prefix": secret_fingerprint(v)} for k, v in sorted(self.headers.items()) if v and not _looks_like_placeholder(v))
        return bool(items), items

    def resolved_url_and_args(self, redact_secrets: bool) -> tuple[str | None, list[str]]:
        url_val = inspect_url_secrets(self.url)[0] if (redact_secrets and self.url) else self.url
        args_val = inspect_args_secrets(self.args)[0] if redact_secrets else list(self.args)
        return url_val, args_val

    def comparison_signature(self, redact_secrets: bool = False) -> dict[str, Any]:
        url_val, args_val = self.resolved_url_and_args(redact_secrets)
        norm_env = {
            k: (_normalize_placeholder_ref(v) or (f"${{{k}}}" if (redact_secrets and is_secret_kv(k, v)) else f"val:{secret_fingerprint(v)}"))
            for k, v in sorted(self.env.items())
        }
        norm_hdr = {
            k: (_normalize_placeholder_ref(v, allow_bearer=True) or (self.header_binding(k, v) if redact_secrets else f"val:{secret_fingerprint(v)}"))
            for k, v in sorted(self.headers.items())
        }
        norm_url: str | None = None
        if url_val:
            r_url, u_sec = inspect_url_secrets(url_val)
            norm_url = f"{r_url}#{secret_fingerprint(url_val)}" if u_sec else vscode_env(url_val)
        return {
            "transport": self.transport, "command": self.command, "cwd": self.cwd,
            "args": [vscode_env(f"sec:{secret_fingerprint(a)}" if SECRET_VALUE_RE.search(a) else a) for a in args_val],
            "url": norm_url, "env": norm_env, "headers": norm_hdr, "disabled": self.disabled, "knob_only": self.knob_only,
            "tool_allow": sorted(self.tool_allow), "tool_deny": sorted(self.tool_deny),
            "startup_timeout_sec": self.startup_timeout_sec,
            "tool_timeout_sec": self.tool_timeout_sec if self.tool_timeout_sec is not None else self.timeout,
        }


def normalize_mcp_entry(name: str, raw: dict[str, Any], source_style: str = "mcpServers") -> NormalizedMcp:
    grants = [k for k in raw if k in GRANT_KEYS]
    disabled = bool(raw.get("disabled", False) or raw.get("enabled", True) is False)

    if source_style == "opencode" or isinstance(raw.get("command"), list):
        cl = raw.get("command") or []
        cmd, args = (str(cl[0]), [str(x) for x in cl[1:]]) if cl else (None, [])
        url = raw.get("url")
        return NormalizedMcp(
            name=name, transport="http" if (raw.get("type") == "remote" or url) else "stdio",
            command=cmd, args=args, url=str(url) if url else None, cwd=raw.get("cwd"),
            env=_str_dict(raw.get("environment") or raw.get("env")), headers=_str_dict(raw.get("headers")),
            disabled=disabled, timeout=raw.get("timeout"), stripped_grants=grants, knob_only=not cmd and not url,
            source_profile="opencode" if source_style == "opencode" else "",
        )
    if isinstance(raw.get("command"), dict):
        cd = raw["command"]
        cmd = cd.get("path")
        return NormalizedMcp(
            name=name, transport="stdio", command=str(cmd) if cmd else None,
            args=[str(x) for x in (cd.get("args") or [])], cwd=raw.get("cwd"),
            env=_str_dict(cd.get("env") or raw.get("env")), headers=_str_dict(raw.get("headers")),
            disabled=disabled, stripped_grants=grants, knob_only=not cmd,
        )
    if source_style == "codex_toml":
        cmd, url = raw.get("command"), raw.get("url")
        env_d = {str(ev): f"${{{ev}}}" for ev in (raw.get("env_vars") or [])}
        env_d.update(_str_dict(raw.get("env")))
        hdrs = _str_dict(raw.get("http_headers") or raw.get("headers"))
        if raw.get("bearer_token_env_var"):
            hdrs.setdefault("Authorization", f"Bearer ${{{raw['bearer_token_env_var']}}}")
        hdrs.update({str(hk): f"${{{ev_n}}}" for hk, ev_n in (raw.get("env_http_headers") or {}).items()})
        return NormalizedMcp(
            name=name, transport="http" if url else "stdio", command=str(cmd) if cmd else None,
            args=[str(x) for x in (raw.get("args") or [])], url=str(url) if url else None, cwd=raw.get("cwd"),
            env=env_d, headers=hdrs, disabled=disabled,
            startup_timeout_sec=raw.get("startup_timeout_sec"), tool_timeout_sec=raw.get("tool_timeout_sec"),
            tool_allow=[str(x) for x in (raw.get("enabled_tools") or [])],
            tool_deny=[str(x) for x in (raw.get("disabled_tools") or [])],
            stripped_grants=grants, knob_only=not cmd and not url,
        )

    cmd, url = raw.get("command"), raw.get("httpUrl") or raw.get("serverUrl") or raw.get("url")
    rt = str(raw.get("type") or raw.get("transport") or "").lower()
    transport = ("sse" if (rt == "sse" or (not rt and "httpUrl" not in raw and str(url).rstrip("/").endswith("/sse"))) else "http") if url else "stdio"
    return NormalizedMcp(
        name=name, transport=transport, command=str(cmd) if cmd else None,
        args=[str(x) for x in (raw.get("args") or [])], url=str(url) if url else None, cwd=raw.get("cwd"),
        env={str(k): (_normalize_placeholder_ref(str(v)) or str(v)) for k, v in (raw.get("env") or {}).items()},
        headers={str(k): (_normalize_placeholder_ref(str(v), allow_bearer=True) or str(v)) for k, v in (raw.get("headers") or {}).items()},
        disabled=disabled, timeout=raw.get("timeout") if raw.get("timeout") is not None else raw.get("timeoutSeconds"),
        startup_timeout_sec=raw.get("startup_timeout_sec"), tool_timeout_sec=raw.get("tool_timeout_sec"),
        tool_allow=[str(x) for x in (raw.get("includeTools") or raw.get("enabledTools") or raw.get("allowedTools") or raw.get("enabled_tools") or [])],
        tool_deny=[str(x) for x in (raw.get("excludeTools") or raw.get("disabledTools") or raw.get("disabled_tools") or [])],
        stripped_grants=grants, knob_only=not cmd and not url and any(k in raw for k in ("enabled", "disabled", "exposeTools")),
    )


class UnrepresentableMcpServer(Exception):
    """Defer if the target cannot preserve source restrictions."""


def vscode_env(value: str) -> str:
    return re.sub(r"(?:\$\{(?:env:)?|\{env:)([A-Za-z_][A-Za-z0-9_]*)\}", r"${env:\1}", value)


def standard_env(value: str) -> str:
    return re.sub(r"(?:\$\{env:|\{env:)([A-Za-z_][A-Za-z0-9_]*)\}", r"${\1}", value)


def opencode_env(value: str) -> str:
    return re.sub(r"\$\{(?:env:)?([A-Za-z_][A-Za-z0-9_]*)\}", r"{env:\1}", value)


def _serialize_zed_mcp_entry(srv: NormalizedMcp, url: str | None, args: list[str], env_out: dict[str, str], hdr_out: dict[str, str]) -> dict[str, Any]:
    if srv.url:
        entry: dict[str, Any] = {"url": url, **({"headers": hdr_out} if hdr_out else {})}
    else:
        if srv.cwd:
            raise UnrepresentableMcpServer("Zed cannot preserve an explicit MCP working directory")
        entry = {"command": {"path": srv.command or "", "args": args, **({"env": env_out} if env_out else {})}}
    if srv.disabled:
        entry["disabled"] = True
    return entry


def _serialize_opencode_mcp_entry(srv: NormalizedMcp, url: str | None, args: list[str], env_out: dict[str, str], hdr_out: dict[str, str]) -> dict[str, Any]:
    if srv.url:
        return {"type": "remote", "url": url, "enabled": not srv.disabled, **({"headers": hdr_out} if hdr_out else {})}
    entry: dict[str, Any] = {"type": "local", "command": ([srv.command] if srv.command else []) + args, "enabled": not srv.disabled}
    if env_out:
        entry["environment"] = env_out
    if srv.cwd:
        cwd = srv.cwd
        if "${" in cwd or "{env:" in cwd or cwd.startswith("~") or (
            srv.source_profile != "opencode" and not (Path(cwd).is_absolute() or PureWindowsPath(cwd).is_absolute())
        ):
            raise UnrepresentableMcpServer("OpenCode needs a verified MCP working-directory base")
        entry["cwd"] = cwd
    return entry


def serialize_mcp_for_json_style(srv: NormalizedMcp, target_style: str, redact_secrets: bool) -> tuple[dict[str, Any], list[str]]:
    notes = [f"Excluded non-portable grants: {', '.join(sorted(srv.stripped_grants))}"] if srv.stripped_grants else []
    if srv.knob_only and target_style == "pi":
        return {"enabled": not srv.disabled}, notes
    if srv.knob_only:
        notes.append("Pi knob-only override lacks command/url; preserved enabled flag only")

    vs = target_style == "vscode"
    oc = target_style == "opencode"
    url, args = srv.resolved_url_and_args(redact_secrets)
    if vs:
        args = [vscode_env(arg) for arg in args]
        url = vscode_env(url) if url else url
    elif oc:
        args = [opencode_env(arg) for arg in args]
        url = opencode_env(url) if url else url
    else:
        args = [standard_env(arg) for arg in args]
        url = standard_env(url) if url else url

    env_out: dict[str, str] = {}
    for k, v in srv.env.items():
        if ref := _normalize_placeholder_ref(v, vscode=vs, opencode=oc):
            env_out[k] = ref
        elif INPUT_PLACEHOLDER_RE.match(v):
            if not vs:
                notes.append(f"VS Code ${{input:...}} in '{k}' requires rebinding on {target_style}")
            env_out[k] = v
        elif redact_secrets and is_secret_kv(k, v):
            env_out[k] = _format_env_ref(k, vscode=vs, opencode=oc)
        else:
            env_out[k] = v

    hdr_out: dict[str, str] = {}
    for k, v in srv.headers.items():
        if ref := _normalize_placeholder_ref(v, vscode=vs, opencode=oc, allow_bearer=True):
            hdr_out[k] = ref
        elif redact_secrets and "${input:" not in v:
            binding = srv.header_binding(k, v)
            hdr_out[k] = vscode_env(binding) if vs else (opencode_env(binding) if oc else binding)
        else:
            hdr_out[k] = v

    if target_style in {"zed", "opencode"} and (srv.tool_allow or srv.tool_deny):
        raise UnrepresentableMcpServer(f"{target_style}: cannot preserve MCP tool allow/deny lists")
    if target_style == "antigravity" and srv.url and srv.transport == "sse":
        raise UnrepresentableMcpServer("antigravity does not support legacy HTTP+SSE transport; use Streamable HTTP or bridge via a user-approved, version-pinned local SSE-to-stdio bridge (e.g. mcp-remote@<pinned-version>)")
    if target_style == "zed":
        return _serialize_zed_mcp_entry(srv, url, args, env_out, hdr_out), notes
    if target_style == "opencode":
        return _serialize_opencode_mcp_entry(srv, url, args, env_out, hdr_out), notes

    entry: dict[str, Any] = {}
    if srv.url:
        if vs or target_style == "claude-code":
            entry["type"] = "sse" if srv.transport == "sse" else "http"
            entry["url"] = url
        elif target_style == "gemini-cli":
            entry["url" if srv.transport == "sse" else "httpUrl"] = url
        elif target_style == "windsurf":
            entry["serverUrl"] = url
        else:
            entry["url"] = url
        if hdr_out:
            entry["headers"] = hdr_out
    else:
        if vs:
            entry["type"] = "stdio"
        if srv.command:
            entry["command"] = srv.command
        if args:
            entry["args"] = args
        if srv.cwd:
            entry["cwd"] = srv.cwd
        if env_out:
            entry["env"] = env_out

    if srv.disabled:
        entry["enabled" if target_style == "pi" else "disabled"] = False if target_style == "pi" else True
    if target_style == "antigravity":
        t_sec = srv.timeout if srv.timeout is not None else (srv.tool_timeout_sec if srv.tool_timeout_sec is not None else srv.startup_timeout_sec)
        if t_sec is not None:
            entry["timeoutSeconds"] = int(t_sec) if isinstance(t_sec, (int, float)) else t_sec
    elif srv.timeout is not None:
        entry["timeout"] = srv.timeout
    if target_style == "mcpServers":
        for key in ("startup_timeout_sec", "tool_timeout_sec"):
            if (value := getattr(srv, key)) is not None:
                entry[key] = value
    if srv.tool_allow:
        entry["includeTools" if target_style == "gemini-cli" else ("enabledTools" if target_style == "antigravity" else "allowedTools")] = list(srv.tool_allow)
    if srv.tool_deny:
        entry["excludeTools" if target_style == "gemini-cli" else "disabledTools"] = list(srv.tool_deny)
    return entry, notes


def toml_str(val: str) -> str:
    esc = val.replace("\\", "\\\\").replace('"', '\\"').replace("\b", "\\b").replace("\t", "\\t").replace("\n", "\\n").replace("\f", "\\f").replace("\r", "\\r")
    return f'"{esc}"'


def toml_key(key: str) -> str:
    return key if re.fullmatch(r"[A-Za-z0-9_-]+", key) else toml_str(key)


def render_vibe_toml_server_block(srv: NormalizedMcp, redact_secrets: bool, key_path: str = "mcp_servers") -> tuple[str | None, list[str], bool]:
    """Render a Mistral Vibe 3.x [[mcp_servers]] array-of-tables TOML entry."""
    notes = [f"Excluded non-portable grants: {', '.join(sorted(srv.stripped_grants))}"] if srv.stripped_grants else []
    if srv.knob_only:
        notes.append(f"Deferred knob-only MCP entry '{srv.name}': Mistral Vibe requires command or url")
        return None, notes, False
    if srv.url and srv.transport == "sse":
        notes.append(f"Deferred SSE MCP entry '{srv.name}': Mistral Vibe schema supports stdio, http, and streamable-http")
        return None, notes, False
    if srv.tool_allow:
        notes.append(f"Deferred MCP entry '{srv.name}': Mistral Vibe schema cannot preserve tool allowlists (only disabled_tools)")
        return None, notes, False

    arr_name = ".".join(toml_key(k) for k in split_key_path(key_path or "mcp_servers"))
    url, args = srv.resolved_url_and_args(redact_secrets)
    has_lit = not redact_secrets and bool((srv.url and inspect_url_secrets(srv.url)[1]) or (srv.args and inspect_args_secrets(srv.args)[1]))
    transport = ("http" if srv.transport == "http" else "streamable-http") if url else "stdio"

    lines = [
        f"[[{arr_name}]]",
        f"name = {toml_str(srv.name)}",
        f"transport = {toml_str(transport)}",
    ]
    if url:
        lines.append(f"url = {toml_str(url)}")
    else:
        if not srv.command:
            notes.append(f"Deferred stdio MCP entry '{srv.name}': missing command")
            return None, notes, False
        lines.append(f"command = {toml_str(srv.command)}")
        if args:
            lines.append(f"args = [{', '.join(toml_str(a) for a in args)}]")
        if srv.cwd:
            lines.append(f"cwd = {toml_str(srv.cwd)}")
    if srv.disabled:
        lines.append("disabled = true")
    for key in ("startup_timeout_sec", "tool_timeout_sec"):
        value = getattr(srv, key)
        if key == "tool_timeout_sec" and value is None:
            value = srv.timeout
        if value is not None:
            if type(value) not in (int, float) or not 0 < value < float("inf"):
                return None, [f"Invalid {key}"], False
            lines.append(f"{key} = {value}")
    if srv.tool_deny:
        lines.append(f"disabled_tools = [{', '.join(toml_str(x) for x in srv.tool_deny)}]")

    if not url and srv.env:
        env_out: dict[str, str] = {}
        for k, v in srv.env.items():
            if ref := _normalize_placeholder_ref(v):
                env_out[k] = ref
            elif INPUT_PLACEHOLDER_RE.match(v):
                env_out[k] = v
                notes.append(f"input_placeholder_requires_rebinding: '{k}' in '{srv.name}'")
            elif redact_secrets and is_secret_kv(k, v):
                env_out[k] = _format_env_ref(k)
            else:
                env_out[k] = v
                has_lit = has_lit or is_secret_kv(k, v)
        if env_out:
            lines.append("")
            lines.append(f"[{arr_name}.env]")
            for k, v in env_out.items():
                lines.append(f"{toml_key(k)} = {toml_str(v)}")

    if url and srv.headers:
        api_key_env: str | None = None
        api_key_is_bearer = True
        extra_hdrs: dict[str, str] = {}
        for hk, hv in srv.headers.items():
            bm, em = BEARER_ENV_RE.match(hv), ENV_PLACEHOLDER_RE.match(hv)
            if hk.lower() == "authorization" and bm:
                api_key_env = bm.group(1)
                api_key_is_bearer = True
            elif hk.lower() == "authorization" and em:
                api_key_env = em.group(1)
                api_key_is_bearer = False
            elif hk.lower() == "authorization" and redact_secrets and "${input:" not in hv:
                binding = srv.header_binding(hk, hv)
                bm2 = BEARER_ENV_RE.match(binding)
                em2 = ENV_PLACEHOLDER_RE.match(binding)
                api_key_is_bearer = bool(bm2)
                api_key_env = (bm2 or em2).group(1) if (bm2 or em2) else _env_var_token(f"{srv.name}_API_KEY")
            elif redact_secrets and "${input:" not in hv:
                extra_hdrs[hk] = srv.header_binding(hk, hv)
            else:
                extra_hdrs[hk] = hv
                has_lit = has_lit or is_secret_kv(hk, hv)
        if api_key_env:
            lines.append("")
            lines.append(f"[{arr_name}.auth]")
            lines.append('type = "static"')
            lines.append(f"api_key_env = {toml_str(api_key_env)}")
            if not api_key_is_bearer:
                lines.append('api_key_format = "{token}"')
        if extra_hdrs:
            lines.append("")
            lines.append(f"[{arr_name}.headers]")
            for k, v in extra_hdrs.items():
                lines.append(f"{toml_key(k)} = {toml_str(v)}")

    return "\n".join(lines) + "\n", notes, has_lit


def render_codex_toml_server_block(srv: NormalizedMcp, redact_secrets: bool, key_path: str = "mcp_servers") -> tuple[str | None, list[str], bool]:
    notes = [f"Excluded non-portable grants: {', '.join(sorted(srv.stripped_grants))}"] if srv.stripped_grants else []
    if srv.knob_only:
        notes.append(f"Deferred knob-only MCP entry '{srv.name}': Codex requires command or url")
        return None, notes, False

    tname = ".".join(toml_key(k) for k in [*split_key_path(key_path), srv.name])
    lines = [f"[{tname}]"]
    url, args = srv.resolved_url_and_args(redact_secrets)
    has_lit = not redact_secrets and bool((srv.url and inspect_url_secrets(srv.url)[1]) or (srv.args and inspect_args_secrets(srv.args)[1]))

    if url:
        lines.append(f"url = {toml_str(url)}")
    else:
        if srv.command:
            lines.append(f"command = {toml_str(srv.command)}")
        if args:
            lines.append(f"args = [{', '.join(toml_str(a) for a in args)}]")
        if srv.cwd:
            lines.append(f"cwd = {toml_str(srv.cwd)}")
    if srv.disabled:
        lines.append("enabled = false")
    for key in ("startup_timeout_sec", "tool_timeout_sec"):
        value = getattr(srv, key)
        if key == "tool_timeout_sec" and value is None:
            value = srv.timeout
        if value is not None:
            if type(value) not in (int, float) or not 0 <= value < float("inf"):
                return None, [f"Invalid {key}"], False
            lines.append(f"{key} = {value}")
    if srv.tool_allow:
        lines.append(f"enabled_tools = [{', '.join(toml_str(x) for x in srv.tool_allow)}]")
    if srv.tool_deny:
        lines.append(f"disabled_tools = [{', '.join(toml_str(x) for x in srv.tool_deny)}]")

    env_vars: list[str] = []
    lit_env: dict[str, str] = {}
    for k, v in srv.env.items():
        if m := ENV_PLACEHOLDER_RE.match(v):
            if m.group(1) != k:
                notes.append(f"env_rename_requires_rebinding: '{srv.name}' maps '{k}' from '${{{m.group(1)}}}'; Codex env_vars only forwards same-named variables")
                return None, notes, False
            env_vars.append(k)
        elif INPUT_PLACEHOLDER_RE.match(v):
            notes.append(f"input_placeholder_requires_rebinding: '{k}' added to env_vars")
            env_vars.append(k)
        elif is_secret_kv(k, v) and redact_secrets:
            env_vars.append(k)
            notes.append(f"Redacted secret '{k}' -> env_vars")
        else:
            lit_env[k] = v
            has_lit = has_lit or is_secret_kv(k, v)
    if env_vars:
        lines.append(f"env_vars = [{', '.join(toml_str(x) for x in dict.fromkeys(env_vars))}]")

    bearer_env: str | None = None
    env_hdrs: dict[str, str] = {}
    lit_hdrs: dict[str, str] = {}
    for hk, hv in srv.headers.items():
        bm, em = BEARER_ENV_RE.match(hv), ENV_PLACEHOLDER_RE.match(hv)
        if hk.lower() == "authorization" and bm:
            bearer_env = bm.group(1)
        elif em:
            env_hdrs[hk] = em.group(1)
        elif redact_secrets:
            ek = srv.header_binding(hk, hv).split("${", 1)[1][:-1]
            if hk.lower() == "authorization" and hv.lower().startswith("bearer "):
                bearer_env = ek
                notes.append(f"Redacted Bearer header -> bearer_token_env_var = {bearer_env}")
            else:
                env_hdrs[hk] = ek
                notes.append(f"Redacted header '{hk}' -> env_http_headers.{hk} = {ek}")
        else:
            lit_hdrs[hk] = hv
            has_lit = True

    if bearer_env:
        lines.append(f"bearer_token_env_var = {toml_str(bearer_env)}")
    if env_hdrs:
        lines.append("env_http_headers = { " + ", ".join(f"{toml_key(k)} = {toml_str(v)}" for k, v in env_hdrs.items()) + " }")
    if lit_hdrs:
        lines.append("http_headers = { " + ", ".join(f"{toml_key(k)} = {toml_str(v)}" for k, v in lit_hdrs.items()) + " }")
    if lit_env:
        lines.extend(["", f"[{tname}.env]"] + [f"{toml_key(k)} = {toml_str(v)}" for k, v in lit_env.items()])
    return "\n".join(lines) + "\n", notes, has_lit


def split_key_path(key_path: str) -> list[str]:
    s = key_path.strip()
    if not s or s == ".":
        return []
    if s.startswith("/"):
        return [p.replace("~1", "/").replace("~0", "~") for p in s.split("/")[1:] if p]
    parts, buf, esc = [], [], False
    for ch in s:
        if esc:
            buf.append(ch)
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == ".":
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return [p for p in parts if p]


def get_nested_dict(doc: dict[str, Any], parts: list[str]) -> dict[str, Any]:
    cur: Any = doc
    for p in parts:
        if not isinstance(cur, dict) or p not in cur:
            return {}
        cur = cur[p]
    return cur if isinstance(cur, dict) else {}


def set_nested_dict(doc: dict[str, Any], parts: list[str], value: dict[str, Any]) -> None:
    if not parts:
        doc.clear()
        doc.update(value)
        return
    cur = doc
    for p in parts[:-1]:
        if p not in cur or not isinstance(cur[p], dict):
            cur[p] = {}
        cur = cur[p]
    cur[parts[-1]] = value


# --- Declarative Profile Layout & Bounded Discovery ---


_ZED_PROJECT_INSTRUCTIONS = (
    ".rules", ".cursorrules", ".windsurfrules", ".clinerules",
    ".github/copilot-instructions.md", "AGENT.md", "AGENTS.md", "CLAUDE.md", "GEMINI.md",
)


@dataclass
class ProfilePaths:
    profile: str
    proj_doc: Path | None = None
    proj_rules: Path | None = None
    user_doc: Path | None = None
    user_rules: Path | None = None
    proj_skills: Path | None = None
    user_skills: Path | None = None
    proj_cmds: Path | None = None
    user_cmds: Path | None = None
    proj_agents: Path | None = None
    user_agents: Path | None = None
    proj_workflows: Path | None = None
    user_workflows: Path | None = None
    proj_hooks: Path | None = None
    user_hooks: Path | None = None
    proj_mcp: Path | None = None
    proj_mcp_key: str = "mcpServers"
    proj_mcp_style: str = "mcpServers"
    user_mcp: Path | None = None
    user_mcp_key: str = "mcpServers"
    user_mcp_style: str = "mcpServers"
    user_memory: Path | None = None
    legacy: list[tuple[str, str, Path]] = field(default_factory=list)
    user_product_root: Path | None = None
    rule_glob_style: str | None = None
    rule_model_style: str | None = None
    rule_manual_style: str | None = None
    user_rules_always_apply: bool = False
    hooks_in_settings: bool = False
    skip_hidden_skills: bool = False
    excluded_user_paths: tuple[tuple[str, str], ...] = ()

    def contained_root(self, path: Path | None, scope: str, ws: Path, home: Path) -> Path:
        if scope == "project":
            return ws
        if path is not None and self.user_product_root is not None and path.is_relative_to(self.user_product_root):
            return self.user_product_root
        return home

    def validated_target_root(self, dst: Path, *, scope: str, workspace: Path, home: Path, kind: str) -> Path:
        root = self.contained_root(dst, scope, workspace, home)
        validate_contained(dst, root, f"{kind}:{dst.name}")
        return root


_PRODUCT_ROOT_ENV_VARS: dict[str, str] = {
    "claude-code": "CLAUDE_CONFIG_DIR", "codex": "CODEX_HOME", "kimi-code": "KIMI_CODE_HOME",
    "antigravity": "ANTIGRAVITY_SKILLS_DIR", "codebuddy": "CODEBUDDY_CONFIG_DIR",
}

_STATIC_PROFILE_SPECS: dict[str, dict[str, Any]] = {
    "cursor": dict(pdir=".cursor", udir=".cursor", pdoc="AGENTS.md", prules=True, urules=True, pskills=True, uskills=True, pcmds=True, ucmds=True, pagents=True, uagents=True, phooks="hooks.json", uhooks="hooks.json", pmcp="mcp.json", umcp="mcp.json", legacy=[("instructions", "project", ".cursorrules")], rule_glob_style="globs_mdc", rule_model_style="desc_mdc", rule_manual_style="manual_skill"),
    "vscode": dict(pdir=".github", udir=".copilot", pdoc=".github/copilot-instructions.md", prules="instructions", pskills=True, uskills=True, pcmds="prompts", pagents=True, phooks=True, pmcp=("ws", ".vscode/mcp.json"), pmcp_key="servers", pmcp_style="vscode", legacy=[("skills", "project", ".agents/skills")], rule_glob_style="apply_to"),
    "copilot-cli": dict(pdir=".github", udir=".copilot", pdoc=".github/copilot-instructions.md", prules="instructions", udoc="copilot-instructions.md", urules="instructions", pskills=True, uskills=True, pagents=True, uagents=True, phooks=True, umcp="mcp-config.json", umcp_style="copilot-cli", legacy=[("skills", "project", ".agents/skills"), ("mcp", "project", ".mcp.json"), ("mcp", "project", ".github/mcp.json")], rule_glob_style="apply_to"),
    "gemini-cli": dict(pdir=".gemini", udir=".gemini", pdoc="GEMINI.md", udoc="GEMINI.md", pskills=True, uskills=True, pcmds=True, ucmds=True, pagents=True, uagents=True, phooks="settings.json", uhooks="settings.json", pmcp="settings.json", umcp="settings.json", mcp_style="gemini-cli", legacy=[("skills", "user", ".agents/skills")], hooks_in_settings=True),
    "windsurf": dict(pdir=".windsurf", udir=".codeium/windsurf", pdoc="AGENTS.md", prules=True, udoc="memories/global_rules.md", pskills=True, uskills=True, pworkflows=True, uworkflows=True, umcp="mcp_config.json", umcp_style="windsurf", legacy=[("instructions", "project", ".windsurfrules"), ("instructions", "project", ".devin/rules"), ("mcp", "project", ".devin/mcp_config.json"), ("mcp", "project", ".devin/mcp_config.local.json")], rule_glob_style="trigger_glob", rule_model_style="trigger_model"),
    "kilocode": dict(pdir=".kilo", udir=".kilo", pdoc="AGENTS.md", prules=True, urules=True, pskills=True, uskills=True, pagents=True, uagents=True, pworkflows=True, uworkflows=True, pmcp="mcp.json", umcp="mcp.json", legacy=[("skills", "project", ".kilocode/skills"), ("instructions", "project", ".kilocode/rules"), ("mcp", "project", ".kilocode/mcp.json")]),
    "zed": dict(pdir=".zed", udir=".config/zed", pdoc="AGENTS.md", udoc="AGENTS.md", pskills=("ws", ".agents/skills"), uskills=("home", ".agents/skills"), pmcp="settings.json", umcp="settings.json", mcp_key="context_servers", mcp_style="zed"),
    "opencode": dict(pdir=".opencode", udir=".config/opencode", pdoc="AGENTS.md", udoc="AGENTS.md", pskills=True, uskills=True, pcmds=True, ucmds=True, pagents=True, uagents=True, pmcp=("ws", "opencode.json"), umcp="opencode.json", mcp_key="mcp", mcp_style="opencode", legacy=[("mcp", "project", ".opencode/opencode.json")]),
    "kimi-code": dict(pdir=".kimi-code", udir=".kimi-code", configured_udir=True, pdoc="AGENTS.md", udoc="AGENTS.md", pskills=True, uskills=True, pmcp="mcp.json", umcp="mcp.json", legacy=[("instructions", "user", ".kimi/AGENTS.md"), ("skills", "user", ".kimi/skills"), ("mcp", "user", ".kimi/mcp.json")]),
    "qwen-code": dict(pdir=".qwen", udir=".qwen", pdoc="QWEN.md", udoc="QWEN.md", pskills=True, uskills=True, pcmds=True, ucmds=True, pagents=True, uagents=True, pmcp="settings.json", umcp="settings.json", mcp_style="qwen-code"),
    "pi": dict(pdir=".pi", udir=".pi/agent", pdoc="AGENTS.md", udoc="AGENTS.md", pskills=True, uskills=True, pcmds="prompts", ucmds="prompts", pmcp="mcp.json", umcp="mcp.json", mcp_style="pi", rule_manual_style="manual_skill"),
    "kiro": dict(pdir=".kiro", udir=".kiro", pdoc="AGENTS.md", prules="steering", urules="steering", pskills=True, uskills=True, pagents=True, uagents=True, phooks=True, pmcp="settings/mcp.json", umcp="settings/mcp.json", rule_glob_style="kiro_filematch", rule_model_style="kiro_auto", rule_manual_style="kiro_manual"),
    "junie": dict(pdir=".junie", udir=".junie", pdoc=".junie/AGENTS.md", prules=True, pskills=True, uskills=True, pagents=True, uagents=True, pmcp="mcp/mcp.json", umcp="mcp/mcp.json", legacy=[("instructions", "project", "AGENTS.md"), ("instructions", "project", ".junie/guidelines.md")]),
    "codebuddy": dict(pdir=".codebuddy", udir=".codebuddy", configured_udir=True, pdoc="CODEBUDDY.md", prules=True, udoc="CODEBUDDY.md", urules=True, pskills=True, uskills=True, pcmds=True, ucmds=True, pagents=True, uagents=True, phooks="settings.json", uhooks="settings.json", pmcp=".mcp.json", umcp=".mcp.json", legacy=[("instructions", "project", "AGENTS.md"), ("mcp", "project", ".mcp.json")], rule_glob_style="globs_md", rule_model_style="desc_md", hooks_in_settings=True),
    "codebuddy-ide": dict(pdir=".codebuddy", udir=".codebuddy", prules=True, urules=True, pskills=True, uskills=True, pcmds=True, ucmds=True, pagents=True, uagents=True, pmcp="mcp.json", umcp="mcp.json", rule_glob_style="globs_md", rule_model_style="desc_md"),
    "qoder": dict(pdir=".qoder", udir=".qoder", pdoc="AGENTS.md", prules=True, urules=True, pskills=True, uskills=True, pcmds=True, ucmds=True, pagents=True, uagents=True, phooks="settings.json", uhooks="settings.json", pmcp="settings.json", umcp="settings.json", rule_glob_style="globs_md", rule_model_style="desc_md", hooks_in_settings=True),
    "qoder-cn": dict(pdir=".lingma", udir=".lingma", prules=True, urules=True, pskills=True, uskills=True, pmcp="mcp.json", umcp="mcp.json", legacy=[("skills", "project", ".agents/skills"), ("skills", "project", ".qoder/skills"), ("skills", "user", ".qoder-cn/skills")], rule_glob_style="globs_md", rule_model_style="desc_md"),
    "roo-code": dict(pdir=".roo", udir=".roo", prules=True, urules=True, pskills=True, uskills=True, pmcp="mcp.json", legacy=[("instructions", "project", ".roorules")]),
    "augment-code": dict(pdir=".augment", udir=".augment", prules=True, urules=True, pskills=True, uskills=True, pcmds=True, ucmds=True, pagents=True, pmcp="settings.json", umcp="settings.json", legacy=[("instructions", "project", ".augment-guidelines")], rule_glob_style="globs_md", user_rules_always_apply=True),
    "factory-droid": dict(pdir=".factory", udir=".factory", pdoc="AGENTS.md", pskills=True, uskills=True, pcmds=True, ucmds=True, pagents="droids", uagents="droids", phooks="hooks.json", uhooks="hooks.json", pmcp="mcp.json", umcp="mcp.json", legacy=[("skills", "project", ".agents/skills"), ("skills", "user", ".agents/skills")]),
    "continue": dict(pdir=".continue", prules=True, pcmds="prompts", rule_glob_style="globs_md", rule_model_style="desc_md"),
    "amp": dict(pdir=".agents", udir=".config/amp", pdoc="AGENTS.md", pskills=True, uskills=("home", ".config/agents/skills"), umcp="settings.json", umcp_key="/amp.mcpServers", legacy=[("skills", "project", ".claude/skills")]),
    "goose": dict(pdir=".goose", udir=".config/goose", pdoc=".goosehints", udoc=".goosehints", pskills=True, legacy=[("skills", "project", ".agents/skills")]),
    "devin": dict(pdir=".devin", udir=".config/devin", pdoc="AGENTS.md", udoc="AGENTS.md", prules=True, pskills=True, uskills=True, pmcp="mcp_config.json"),
    "warp": dict(pdir=".agents", udir=".agents", pdoc="AGENTS.md", pskills=True, uskills=True, pmcp=("ws", ".warp/.mcp.json"), umcp=("home", ".warp/.mcp.json"), legacy=[("instructions", "project", "WARP.md"), ("skills", "project", ".warp/skills")]),
    "openhands": dict(pdir=".agents", udir=".openhands", pdoc="AGENTS.md", pskills=True, uskills=True, legacy=[("skills", "project", ".openhands/skills")]),
    "aider": dict(pdoc="CONVENTIONS.md"),
    "comate": dict(pdir=".comate", udir=".comate", prules=True, urules=True, pskills=True, uskills=True, pagents=True, uagents=True, rule_glob_style="globs_md", rule_model_style="desc_md"),
    "minimax-code": dict(pdir=".minimax", udir=".minimax", pdoc="AGENTS.md", udoc="AGENTS.md", pskills=True, uskills=True, pmcp="mcp.json", umcp="mcp.json"),
    "mistral-vibe": dict(pdir=".vibe", udir=".vibe", pdoc="AGENTS.md", pskills=True, uskills=True, pagents=True, uagents=True, pmcp="config.toml", umcp="config.toml", mcp_key="mcp_servers", mcp_style="vibe_toml", legacy=[("skills", "project", ".agents/skills")]),
    "crush": dict(pdir=".crush", udir=".config/crush", pdoc="AGENTS.md", pskills=True, uskills=True, pmcp=("ws", "crush.json"), umcp="crush.json", mcp_key="mcp", mcp_style="opencode", legacy=[("instructions", "project", "CRUSH.md"), ("mcp", "project", ".crush.json")]),
    "forge": dict(pdir=".forge", udir=".forge", pdoc="AGENTS.md", pskills=True, uskills=True, pcmds=True, pagents=True),
    "codely": dict(pdir=".codely-cli", udir=".codely-cli", pdoc="CODELY.md", pskills=True, uskills=True, pcmds=True, pagents=True, pmcp="mcp.json", umcp="mcp.json"),
    "zcode": dict(pdir=".zcode", udir=".zcode", pdoc="AGENTS.md", prules=True, urules=True, pskills=True, uskills=True, pmcp="mcp.json", umcp="mcp.json"),
    "gitlab-duo": dict(pdir=".gitlab/duo", udir=".gitlab/duo", pskills=True, uskills=True, pmcp="mcp.json", legacy=[("skills", "project", ".agents/skills"), ("skills", "user", ".agents/skills")]),
    "rovodev": dict(pdir=".rovodev", udir=".rovodev", pdoc="AGENTS.md", pskills=True, uskills=True, pagents="subagents", uagents="subagents", umcp="mcp.json", legacy=[("skills", "project", ".agents/skills"), ("skills", "user", ".agents/skills"), ("mcp", "user", ".rovodev/mcp_config.json")]),
    "blackbox": dict(pdir=".blackbox", udir=".blackbox", pdoc="AGENTS.md", pskills=True, umcp="mcp.json"),
    "replit": dict(pdir=".agents", pdoc="replit.md", pskills=True),
    "zencoder": dict(pdir=".zencoder", udir=".zencoder", prules=True, pskills=("ws", ".agents/skills"), legacy=[("skills", "project", ".zencoder/skills")]),
    "openclaw": dict(pdoc="AGENTS.md", pskills=("ws", "skills"), uskills=("home", ".openclaw/skills")),
    "hermes": dict(pdir=".agents", udir=".hermes", pskills=True, uskills=True),
    "trae-work": dict(pdir=".trae", udir=".trae-cn", prules=True, urules="user_rules", pskills=True, legacy=[("instructions", "project", "AGENTS.md"), ("instructions", "project", "CLAUDE.md"), ("instructions", "project", "CLAUDE.local.md")]),
    "jetbrains-ai": dict(pdir=".aiassistant", prules="rules", pskills=("ws", ".agents/skills")),
    "ona": dict(pdir=".ona", pdoc="AGENTS.md", pskills=True, legacy=[("skills", "project", ".agents/skills"), ("skills", "project", ".claude/skills")]),
    "codebuff": dict(pdir=".agents", pskills=True, pagents=True, pmcp="mcp.json"),
    "amazon-q": dict(pdir=".amazonq", prules=True, pmcp="mcp.json", legacy=[("mcp", "project", ".amazonq/default.json")]),
    "firebase-studio": dict(pdir=".idx", pdoc="AGENTS.md", pmcp="mcp.json"),
    "ibm-bob": dict(pdir=".bob", udir=".bob", pdoc="AGENTS.md", prules=True, pskills=True, uskills=True, umcp="settings/mcp.json"),
    "letta-code": dict(pdir=".agents", udir=".letta", pdoc="AGENTS.md", pskills=True, uskills=True),
}


def _resolve_env_override_path(var: str, *, require_dir: bool = True) -> Path:
    expanded = Path(os.environ[var]).expanduser()
    label = "product directory" if require_dir else "file path"
    if not expanded.is_absolute() or ".." in expanded.parts:
        raise SafetyRefusalError("invalid_product_root", f"{var} must be an absolute {label}")
    if require_dir:
        physical = expanded.resolve(strict=False)
        if physical == Path(physical.anchor) or (physical.exists() and not physical.is_dir()):
            raise SafetyRefusalError("invalid_product_root", f"{var} must be an absolute product directory")
    return expanded


def _trae_user_mcp_path(home: Path, app_name: str) -> Path:
    if sys.platform == "darwin":
        return home / "Library/Application Support" / app_name / "User/mcp.json"
    if os.name == "nt":
        return home / "AppData/Roaming" / app_name / "User/mcp.json"
    return home / ".config" / app_name / "User/mcp.json"


def _trae_excluded_user_paths(dot_dir: str) -> tuple[tuple[str, str], ...]:
    return (
        (f"{dot_dir}/trae-jwt-token", "excluded_auth_token"),
        (f"{dot_dir}/builtin_skills", "excluded_builtin_assets"),
        (f"{dot_dir}/builtin", "excluded_builtin_assets"),
        (f"{dot_dir}/hub_event_cache", "excluded_state_or_history_dir"),
        (f"{dot_dir}/permission", "excluded_state_or_history_dir"),
        (f"{dot_dir}/memory", "excluded_state_or_history_dir"),
    )


def _subpath(base: Path, spec: str | Path | tuple[str, str] | bool | None, default: str = "", *, ws: Path, home: Path) -> Path | None:
    if spec is False or spec is None:
        return None
    if spec is True:
        return base / default
    if isinstance(spec, tuple):
        return (ws if spec[0] == "ws" else home) / spec[1]
    return spec if isinstance(spec, Path) else (base / spec)


def _make_profile_paths(
    profile: str, ws: Path, home: Path, *,
    pdir: str | None = None, udir: str | Path | None = None,
    configured: Path | None = None, configured_udir: bool = False,
    pdoc: str | Path | None = None, udoc: str | Path | None = None,
    prules: Any = False, urules: Any = False, pskills: Any = False, uskills: Any = False,
    pcmds: Any = False, ucmds: Any = False, pagents: Any = False, uagents: Any = False,
    pworkflows: Any = False, uworkflows: Any = False, phooks: Any = False, uhooks: Any = False,
    pmcp: Any = None, umcp: Any = None, mcp_key: str = "mcpServers", mcp_style: str = "mcpServers",
    pmcp_key: str | None = None, pmcp_style: str | None = None,
    umcp_key: str | None = None, umcp_style: str | None = None,
    legacy: Iterable[tuple[str, str, str | Path]] = (),
    **extra: Any,
) -> ProfilePaths:
    pbase = (ws / pdir) if pdir else ws
    eff_udir = configured if (configured_udir and configured is not None) else udir
    ubase = (eff_udir if isinstance(eff_udir, Path) else (home / eff_udir)) if eff_udir else home
    sp = partial(_subpath, ws=ws, home=home)
    norm_legacy = [(cat, sc, lp if isinstance(lp, Path) else ((ws if sc == "project" else home) / lp)) for cat, sc, lp in legacy]
    return ProfilePaths(
        profile,
        proj_doc=sp(ws, pdoc), proj_rules=sp(pbase, prules, "rules"),
        user_doc=sp(ubase, udoc), user_rules=sp(ubase, urules, "rules"),
        proj_skills=sp(pbase, pskills, "skills"), user_skills=sp(ubase, uskills, "skills"),
        proj_cmds=sp(pbase, pcmds, "commands"), user_cmds=sp(ubase, ucmds, "commands"),
        proj_agents=sp(pbase, pagents, "agents"), user_agents=sp(ubase, uagents, "agents"),
        proj_workflows=sp(pbase, pworkflows, "workflows"), user_workflows=sp(ubase, uworkflows, "workflows"),
        proj_hooks=sp(pbase, phooks, "hooks"), user_hooks=sp(ubase, uhooks, "hooks"),
        proj_mcp=sp(pbase, pmcp), proj_mcp_key=pmcp_key or mcp_key, proj_mcp_style=pmcp_style or mcp_style,
        user_mcp=sp(ubase, umcp), user_mcp_key=umcp_key or mcp_key, user_mcp_style=umcp_style or mcp_style,
        legacy=norm_legacy, user_product_root=configured, **extra,
    )


def get_profile_paths(profile: str, ws: Path, home: Path) -> ProfilePaths:
    p = resolve_profile(profile)
    use_env = home == Path.home().resolve()
    var = _PRODUCT_ROOT_ENV_VARS.get(p)
    configured = _resolve_env_override_path(var, require_dir=True) if (use_env and var and os.environ.get(var)) else None
    mp = partial(_make_profile_paths, p, ws, home, configured=configured)

    if spec := _STATIC_PROFILE_SPECS.get(p):
        return mp(**spec)
    if p == "claude-code":
        cchome = configured or (home / ".claude")
        return mp(
            pdir=".claude", udir=cchome, pdoc="CLAUDE.md", prules=True, udoc="CLAUDE.md", urules=True,
            pskills=True, uskills=True, pcmds=True, ucmds=True, pagents=True, uagents=True,
            phooks="settings.json", uhooks="settings.json",
            pmcp=("ws", ".mcp.json"), umcp=(cchome / ".claude.json") if configured else (home / ".claude.json"),
            mcp_style="claude-code", user_memory=cchome / "memory",
            legacy=[("instructions", "project", ".claude/CLAUDE.md"), ("instructions", "project", "CLAUDE.local.md")],
            rule_glob_style="paths", rule_manual_style="manual_skill", hooks_in_settings=True,
        )
    if p == "codex":
        chome = configured or (home / ".codex")
        return mp(
            pdir=".codex", udir=chome, pdoc="AGENTS.md", udoc="AGENTS.md",
            pskills=("ws", ".agents/skills"), uskills=("home", ".agents/skills"), ucmds="prompts",
            pagents=True, uagents=True, phooks="hooks.json", uhooks="hooks.json",
            pmcp="config.toml", umcp="config.toml", mcp_key="mcp_servers", mcp_style="codex_toml",
            legacy=[("skills", "project", ".codex/skills"), ("skills", "user", chome / "skills")],
            skip_hidden_skills=True,
        )
    if p == "antigravity":
        return mp(
            pdir=".agents", udir=".gemini/config", pdoc="AGENTS.md", prules=True, udoc="AGENTS.md", urules=True,
            pskills=True, uskills=configured or (home / ".gemini/config/skills"),
            pagents=True, uagents=True, pworkflows=True, uworkflows=True, phooks="hooks.json", uhooks="hooks.json",
            pmcp="mcp_config.json", umcp="mcp_config.json", mcp_style="antigravity",
            legacy=[
                ("instructions", "project", "GEMINI.md"), ("instructions", "project", ".agents/AGENTS.md"),
                ("instructions", "project", ".agents/GEMINI.md"), ("instructions", "project", ".agent/rules"),
                ("instructions", "user", ".gemini/config/GEMINI.md"), ("instructions", "user", ".gemini/AGENTS.md"),
                ("instructions", "user", ".gemini/GEMINI.md"), ("skills", "project", ".agent/skills"),
                ("skills", "project", "_agents/skills"), ("skills", "project", "_agent/skills"),
                ("skills", "user", ".gemini/antigravity/skills"), ("skills", "user", ".gemini/antigravity-cli/skills"),
                ("skills", "user", ".gemini/skills"), ("workflows", "project", ".agent/workflows"),
                ("mcp", "user", ".gemini/antigravity/mcp_config.json"),
            ],
            rule_glob_style="trigger_glob", rule_model_style="trigger_model", rule_manual_style="trigger_manual",
        )
    if p == "cline":
        cline_umcp = (
            _resolve_env_override_path("CLINE_MCP_SETTINGS_PATH", require_dir=False)
            if (use_env and os.environ.get("CLINE_MCP_SETTINGS_PATH"))
            else (home / ".cline/data/settings/cline_mcp_settings.json")
        )
        has_legacy = (ws / ".clinerules").exists() or (ws / ".clinerules").is_symlink()
        pr, alt = ((ws / ".clinerules"), (ws / ".cline/rules")) if has_legacy else ((ws / ".cline/rules"), (ws / ".clinerules"))
        return mp(
            pdir=".cline", udir=".cline", prules=pr, urules=True, pskills=True, uskills=True,
            pworkflows=True, uworkflows=True, phooks=True, uhooks=True, umcp=cline_umcp, umcp_style="cline",
            legacy=[("instructions", "project", alt), ("workflows", "project", ".clinerules/workflows"), ("hooks", "project", ".clinerules/hooks"), ("skills", "project", ".agents/skills")],
        )
    if p in ("trae-cn", "trae"):
        user_dot = ".trae-cn" if p == "trae-cn" else ".trae"
        app_name = "Trae CN" if p == "trae-cn" else "Trae"
        extra_legacy = (
            [("instructions", "user", ".trae/user_rules.md"), ("instructions", "user", ".trae/user_rules"), ("hooks", "user", ".trae/hooks.json")]
            if p == "trae-cn" else [("instructions", "user", ".trae/user_rules")]
        )
        return mp(
            pdir=".trae", udir=user_dot, prules=True, udoc="user_rules.md", urules=True,
            pskills=True, uskills=True, pcmds=True, ucmds=True, pagents=True, uagents=True,
            phooks="hooks.json", uhooks="hooks.json", pmcp="mcp.json", umcp=_trae_user_mcp_path(home, app_name),
            legacy=[("skills", "project", ".agents/skills"), *extra_legacy],
            rule_glob_style="globs_md", rule_model_style="desc_md", excluded_user_paths=_trae_excluded_user_paths(user_dot),
        )
    raise KeyError(p)


def configured_product_roots(profiles: Iterable[str], ws: Path, home: Path) -> tuple[Path, ...]:
    return tuple(
        root for profile in dict.fromkeys(profiles)
        if (root := get_profile_paths(profile, ws, home).user_product_root) is not None
    )


@dataclass
class DiscoveredRule:
    slug: str
    scope: str
    kind: str
    body: str
    globs: list[str] = field(default_factory=list)
    description: str = ""
    source_path: Path = field(default_factory=Path)
    source_profile: str = ""
    directory_scoped: bool = False
    is_override: bool = False


def _strip_inline_code_spans(line: str) -> str:
    """Linear-time CommonMark inline backtick code-span stripper (handles multi-backtick spans)."""
    out: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        if line[i] != "`":
            out.append(line[i])
            i += 1
            continue
        j = i
        while j < n and line[j] == "`":
            j += 1
        tick_len = j - i
        # Search for matching exact-length closing backtick run
        k = j
        found = -1
        while k < n:
            if line[k] != "`":
                k += 1
                continue
            m = k
            while m < n and line[m] == "`":
                m += 1
            if m - k == tick_len:
                found = m
                break
            k = m
        if found != -1:
            out.append(" ")
            i = found
        else:
            out.append(line[i:j])
            i = j
    return "".join(out)


def _strip_markdown_code(text: str) -> str:
    """Linear-time CommonMark fenced code-block + inline code-span stripper (CRLF-safe)."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    out_lines: list[str] = []
    fence_char = ""
    fence_len = 0
    for line in normalized.split("\n"):
        # Count up to 3 leading spaces per CommonMark fence indentation rules
        idx = 0
        while idx < len(line) and idx < 3 and line[idx] == " ":
            idx += 1
        rest = line[idx:]
        if fence_char:
            if rest.startswith(fence_char):
                run = 0
                while run < len(rest) and rest[run] == fence_char:
                    run += 1
                if run >= fence_len and rest[run:].strip(" \t") == "":
                    fence_char = ""
                    fence_len = 0
            out_lines.append("")
            continue
        if rest and rest[0] in ("`", "~"):
            ch = rest[0]
            run = 0
            while run < len(rest) and rest[run] == ch:
                run += 1
            info = rest[run:]
            if run >= 3 and (ch == "~" or "`" not in info):
                fence_char = ch
                fence_len = run
                out_lines.append("")
                continue
        out_lines.append(_strip_inline_code_spans(line))
    return "\n".join(out_lines)


def rule_deferral(rule: DiscoveredRule) -> str | None:
    if rule.directory_scoped:
        return "directory_scope_requires_manual_mapping"
    if rule.source_profile == "claude-code" and re.search(r"(?<![\w\\])@\S", _strip_markdown_code(rule.body)):
        return "claude_import_dependencies_require_manual_mapping"
    return None


@dataclass
class DiscoveredSkill:
    name: str
    scope: str
    directory: Path
    meta: dict[str, Any]
    body: str
    digest: str
    source_profile: str
    auth_root: Path | None = None
    verified_files: dict[Path, tuple[bytes, bool]] | None = None


@dataclass
class DiscoveredDocItem:
    category: str
    name: str
    scope: str
    path: Path
    content: bytes
    source_profile: str
    executable: bool = False
    subkind: str = ""
    secrets: list[dict[str, str]] = field(default_factory=list)


@dataclass
class DiscoveredEnvFile:
    name: str
    scope: str
    path: Path
    raw_text: str
    secrets: list[dict[str, str]]


@dataclass
class ProfileInventory:
    profile: str
    rules: list[DiscoveredRule] = field(default_factory=list)
    skills: list[DiscoveredSkill] = field(default_factory=list)
    mcp_servers: dict[str, list[NormalizedMcp]] = field(default_factory=lambda: {"project": [], "user": []})
    doc_items: list[DiscoveredDocItem] = field(default_factory=list)
    env_files: list[DiscoveredEnvFile] = field(default_factory=list)
    excluded: list[dict[str, str]] = field(default_factory=list)

    def has_any(self) -> bool:
        return bool(self.rules or self.skills or self.mcp_servers["project"] or self.mcp_servers["user"] or self.doc_items or self.env_files)


def logical_path_str(path: Path, workspace: Path, home: Path) -> str:
    r, w, h = path.resolve(strict=False), workspace.resolve(strict=False), home.resolve(strict=False)
    for root, label in ((w, "$WORKSPACE"), (h, "$HOME")):
        if r.is_relative_to(root):
            rel = r.relative_to(root).as_posix()
            return f"{label}/{rel}" if rel != "." else label
    return path.name


def _append_excluded(out: list[dict[str, str]], path: Path, workspace: Path, home: Path, reason: str) -> None:
    lp = logical_path_str(path, workspace, home)
    if not any(x.get("path") == lp and x.get("reason") == reason for x in out):
        out.append({"path": lp, "reason": reason})


def _record_existing_exclusions(pairs: Iterable[tuple[Path, str]], workspace: Path, home: Path, out: list[dict[str, str]]) -> None:
    for ex_p, ex_r in pairs:
        if ex_p.exists():
            _append_excluded(out, ex_p, workspace, home, ex_r)


def scan_excluded_nearby(base: Path, workspace: Path, home: Path, out: list[dict[str, str]]) -> None:
    if not base.exists() or base.is_symlink() or not base.is_dir():
        return
    seen = {x["path"] for x in out}
    for entry in sorted(base.iterdir()):
        lp = logical_path_str(entry, workspace, home)
        if lp in seen:
            continue
        if entry.is_dir() and entry.name in EXCLUDED_DIR_NAMES:
            out.append({"path": lp, "reason": "excluded_state_or_history_dir"})
            seen.add(lp)
        elif entry.is_file() and (entry.name in EXCLUDED_FILE_NAMES or entry.name.endswith(EXCLUDED_SUFFIXES)):
            out.append({"path": lp, "reason": "excluded_history_or_db_file"})
            seen.add(lp)


_ROOT_INSTRUCTION_NAMES = frozenset({
    "AGENTS.md", "AGENTS.override.md", "CLAUDE.md", "CLAUDE.local.md", "GEMINI.md",
    "QWEN.md", "CODEBUDDY.md", "guidelines.md", "copilot-instructions.md",
    ".cursorrules", ".windsurfrules", ".augment-guidelines", "global_rules.md",
    "user_rules.md", "user_rules", ".goosehints", "WARP.md", "CONVENTIONS.md",
    "CRUSH.md", "CODELY.md",
})


def parse_rule_files(path: Path, scope: str, profile: str, *, native_rule: bool = False) -> list[DiscoveredRule]:
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return []
    bname = next((path.name[:-len(s)] for s in (".instructions.md", ".mdc", ".md") if path.name.endswith(s) and len(path.name) > len(s)), path.name)
    slug = slugify(bname)
    is_override = path.name == "AGENTS.override.md"
    claude_rule = profile == "claude-code" and native_rule
    if not claude_rule and (
        path.name in _ROOT_INSTRUCTION_NAMES
        or (profile == "zed" and path.name in {".rules", "AGENT.md"})
        or (path.name == ".clinerules" and path.is_file())
    ):
        base_id = slugify(f"{scope}-{path.name}")
        sections, outside_parts, end = [], [], 0
        for match in SECTION_RE.finditer(text):
            outside_parts.append(text[end:match.start()])
            sections.append(DiscoveredRule(match.group(1), scope, "always_on", match.group(3).strip() + "\n", source_path=path, source_profile=profile, is_override=is_override))
            end = match.end()
        if not sections:
            return [DiscoveredRule(base_id, scope, "always_on", text, source_path=path, source_profile=profile, is_override=is_override)]
        outside_parts.append(text[end:])
        if outside := "".join(outside_parts).strip():
            sections.insert(0, DiscoveredRule(base_id, scope, "always_on", outside + "\n", source_path=path, source_profile=profile, is_override=is_override))
        return sections

    meta, body = parse_frontmatter(text)
    if not meta and not text.removeprefix("\ufeff").startswith("---"):
        return [DiscoveredRule(slug, scope, "always_on", text, source_path=path, source_profile=profile)]
    eff_body = body if body.strip() else text
    mk = lambda kind, globs=None, desc="": [DiscoveredRule(slug, scope, kind, eff_body, globs=globs or [], description=desc, source_path=path, source_profile=profile)]

    if claude_rule:
        globs = split_globs(meta.get("paths"))
        return mk("glob_scoped" if globs else "always_on", globs)
    if profile == "kiro" and native_rule:
        inc = str(meta.get("inclusion") or "").strip().lower()
        fpat = split_globs(meta.get("fileMatchPattern"))
        kdesc = str(meta.get("description") or "").strip()
        if inc == "filematch" and fpat:
            return mk("glob_scoped", fpat, kdesc)
        if inc in ("auto", "manual", "always"):
            return mk({"auto": "model_selected", "manual": "manual", "always": "always_on"}[inc], desc=kdesc)
    trigger = str(meta.get("trigger", "")).lower()
    always = meta.get("alwaysApply") is True or trigger == "always_on"
    globs = split_globs(meta.get("globs") or meta.get("glob") or meta.get("paths") or meta.get("applyTo"))
    desc = str(meta.get("description") or "").strip()
    if profile == "antigravity" and native_rule and trigger in ("always_on", "glob", "model_decision", "manual"):
        kind = "always_on" if trigger == "always_on" else (("glob_scoped" if globs else "manual") if trigger == "glob" else ("model_selected" if trigger == "model_decision" else "manual"))
        return mk(kind, globs, desc)
    kind = (
        "always_on" if always else
        "glob_scoped" if globs else
        "manual" if trigger == "manual" else
        "model_selected" if (desc or trigger == "model_decision") else
        "manual" if path.suffix == ".mdc" else "always_on"
    )
    return mk(kind, globs, desc)


def _record_broken_symlink(p: Path, workspace: Path, home: Path, excluded: list[dict[str, str]]) -> bool:
    if p.is_symlink() and not p.exists():
        lp = logical_path_str(p, workspace, home)
        if not any(x.get("path") == lp for x in excluded):
            excluded.append({"path": lp, "reason": "broken_symlink"})
        return True
    return False


def _probe_contained_path(
    path: Path | None, auth_root: Path, label: str, *, workspace: Path, home: Path, excluded: list[dict[str, str]],
) -> Path | None:
    if path is None or not (path.exists() or path.is_symlink()) or _record_broken_symlink(path, workspace, home, excluded):
        return None
    validate_contained(path, auth_root, label)
    return path


def _iter_contained_files(
    base_dir: Path, auth_root: Path, label_prefix: str, *, workspace: Path, home: Path,
    excluded: list[dict[str, str]], record_excluded_assets: bool = False,
) -> Iterable[Path]:
    for f in sorted(base_dir.rglob("*")):
        if _record_broken_symlink(f, workspace, home, excluded):
            continue
        validate_contained(f, auth_root, f"{label_prefix}:{f.name}")
        if not f.is_file():
            continue
        if is_excluded_asset(f, base_dir):
            if record_excluded_assets:
                _append_excluded(excluded, f, workspace, home, "excluded_history_or_db_file")
            continue
        yield f


def _iter_skill_files(skill_dir: Path, auth_root: Path, skill_name: str | None = None) -> Iterable[tuple[Path, Path, bool]]:
    label = f"skill:{skill_name or skill_dir.name}"
    for p in sorted(skill_dir.rglob("*")):
        if p.is_symlink() and not p.exists():
            continue
        validate_contained(p, auth_root, label)
        if p.is_file() and not is_excluded_asset(p, skill_dir):
            rel = p.relative_to(skill_dir)
            is_exec = bool(p.stat().st_mode & stat.S_IXUSR) or ("scripts" in rel.parts and p.suffix in (".py", ".sh"))
            yield p, rel, is_exec


def compute_skill_digest(skill_dir: Path, auth_root: Path) -> str:
    h = hashlib.sha256()
    for p, rel, _ in _iter_skill_files(skill_dir, auth_root):
        h.update(rel.as_posix().encode("utf-8") + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def _discover_skills_in_dir(
    sroot: Path, auth_root: Path, *, scope: str, profile: str, skip_hidden: bool,
    workspace: Path, home: Path, excluded: list[dict[str, str]],
    seen: set[tuple[str, str]] | None = None, dir_label: str = "skills_dir",
) -> list[DiscoveredSkill]:
    probed = _probe_contained_path(sroot, auth_root, dir_label, workspace=workspace, home=home, excluded=excluded)
    if probed is None or not probed.is_dir():
        return []
    found: list[DiscoveredSkill] = []
    for entry in sorted(probed.iterdir()):
        if _probe_contained_path(entry, auth_root, f"skill:{entry.name}", workspace=workspace, home=home, excluded=excluded) is None:
            continue
        if (skip_hidden and entry.name.startswith(".")) or entry.name == "agent-skills-setup":
            continue
        smd = entry / "SKILL.md"
        if _record_broken_symlink(smd, workspace, home, excluded) or not entry.is_dir() or not (smd.exists() or smd.is_symlink()):
            continue
        validate_contained(smd, auth_root, f"skill_md:{entry.name}")
        if seen is not None:
            if (scope, entry.name) in seen:
                continue
            seen.add((scope, entry.name))
        meta, body = parse_frontmatter(smd.read_text(encoding="utf-8"))
        found.append(DiscoveredSkill(entry.name, scope, entry, meta, body, compute_skill_digest(entry, auth_root), profile, auth_root=auth_root))
    return found


def _vibe_raw_entry_to_norm_dict(item: dict[str, Any]) -> dict[str, Any]:
    out = dict(item)
    auth = item.get("auth")
    if isinstance(auth, dict) and auth.get("type") == "static" and isinstance(auth.get("api_key_env"), str):
        hdrs = dict(out.get("headers") or {}) if isinstance(out.get("headers"), dict) else {}
        hdr_name = str(auth.get("api_key_header") or "Authorization")
        hdr_fmt = str(auth.get("api_key_format") or "Bearer {token}")
        hdrs.setdefault(hdr_name, hdr_fmt.replace("{token}", f"${{{auth['api_key_env']}}}"))
        out["headers"] = hdrs
    if isinstance(item.get("command"), list) and item["command"]:
        out["command"] = str(item["command"][0])
        tail = [str(x) for x in item["command"][1:]]
        existing_args = [str(x) for x in (item.get("args") or [])]
        out["args"] = tail + existing_args
    return out


def _extract_toml_mcp_entries(doc: dict[str, Any], key_path: str) -> dict[str, NormalizedMcp]:
    cur: Any = doc
    for part in split_key_path(key_path or "mcp_servers"):
        if not isinstance(cur, dict) or part not in cur:
            return {}
        cur = cur[part]
    if isinstance(cur, list):
        out: dict[str, NormalizedMcp] = {}
        for item in cur:
            if isinstance(item, dict) and isinstance(item.get("name"), str) and item["name"].strip():
                sname = item["name"].strip()
                out[sname] = normalize_mcp_entry(sname, _vibe_raw_entry_to_norm_dict(item), "vibe_toml")
        return out
    if isinstance(cur, dict):
        return {str(k): normalize_mcp_entry(str(k), v, "codex_toml") for k, v in cur.items() if isinstance(v, dict)}
    return {}


def read_mcp_file(path: Path, key_path: str, style: str, fmt: str = "auto") -> dict[str, NormalizedMcp]:
    if not path.exists() or not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return {}
    afmt = ("toml" if path.suffix.lower() == ".toml" else "jsonc") if fmt == "auto" else fmt
    if afmt == "toml":
        return _extract_toml_mcp_entries(tomllib.loads(text), key_path or "mcp_servers")
    doc = load_jsonc(text)
    if not isinstance(doc, dict):
        return {}
    if style == "opencode" and key_path == "mcp":
        mv = doc.get("mcp")
        raw_s = mv["servers"] if (isinstance(mv, dict) and isinstance(mv.get("servers"), dict)) else (mv if isinstance(mv, dict) else {})
    else:
        raw_s = get_nested_dict(doc, split_key_path(key_path))
        if not raw_s and key_path == "/amp.mcpServers":
            raw_s = get_nested_dict(doc, ["amp", "mcpServers"])
    return {str(k): normalize_mcp_entry(str(k), v, style) for k, v in raw_s.items() if isinstance(v, dict)}


CLAUDE_STRIP_SETTINGS_KEYS = frozenset({
    "permissions", "skipDangerousModePermissionPrompt", "bypassPermissions",
    "hooks", "apiKeyHelper", "awsAuthRefresh", "awsCredentialExport", "otelHeadersHelper",
})
ANTIGRAVITY_STRIP_USER_SETTINGS = frozenset({
    "permissionPreset", "autoExecutionPolicy", "browserJsExecutionPolicy",
    "nonWorkspaceFileAccessPolicy", "enableTerminalSandbox",
    "permissionGrantsV2Migrated", "sandboxEnabledAtV2Migration",
    "remoteControlEnabled", "remoteControlHostname", "resolvedPermissions",
})
ANTIGRAVITY_STRIP_CLI_SETTINGS = frozenset({"toolPermission", "agentMode", "enableTerminalSandbox", "allowNonWorkspaceAccess"})
CODEX_STRIP_SETTINGS_KEYS = frozenset({"approval_policy", "approvals_reviewer", "sandbox_mode", "projects", "notify", "mcp_servers"})
IMPORT_NON_PORTABLE_SETTINGS_KEYS = frozenset(
    set(CLAUDE_STRIP_SETTINGS_KEYS)
    | set(ANTIGRAVITY_STRIP_USER_SETTINGS)
    | set(ANTIGRAVITY_STRIP_CLI_SETTINGS)
    | set(CODEX_STRIP_SETTINGS_KEYS)
    | {"mcpServers"}
)


def claude_project_slug(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", str(path.resolve()))


def _strip_settings_keys(
    mapping: dict[str, Any], strip_keys: frozenset[str], *, src_path: Path,
    workspace: Path, home: Path, excluded: list[dict[str, str]], record_stripped: bool = True,
) -> dict[str, Any]:
    if record_stripped and (stripped := [k for k in mapping if k in strip_keys]):
        _append_excluded(excluded, src_path, workspace, home, f"stripped_non_portable_settings:{','.join(sorted(stripped))}")
    return {k: v for k, v in mapping.items() if k not in strip_keys}


def _strip_secret_keys_from_dict(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _strip_secret_keys_from_dict(v) for k, v in obj.items() if not SENSITIVE_KEY_RE.search(str(k))}
    return [_strip_secret_keys_from_dict(v) for v in obj] if isinstance(obj, list) else obj


def _toml_inline_value(val: Any) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, int):
        return str(val)
    if isinstance(val, float):
        return repr(val)
    if isinstance(val, (date, time)):
        # tomllib returns datetime (a date subclass), date, or time for native
        # temporal literals. Quoting them would silently change their TOML type.
        return val.isoformat()
    if isinstance(val, str):
        return toml_str(val)
    if isinstance(val, list):
        return "[" + ", ".join(_toml_inline_value(x) for x in val if x is not None) + "]"
    if isinstance(val, dict):
        return "{ " + ", ".join(f"{toml_key(str(k))} = {_toml_inline_value(v)}" for k, v in val.items() if v is not None) + " }"
    return toml_str(str(val))


def render_toml_document(doc: dict[str, Any]) -> str:
    lines: list[str] = []

    def _emit_table(tbl: dict[str, Any], prefix: list[str]) -> None:
        scalars, subtables, arrays_of_tables = [], [], []
        for k, v in tbl.items():
            if v is None:
                continue
            if isinstance(v, dict):
                subtables.append((str(k), v))
            elif isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
                arrays_of_tables.append((str(k), v))
            else:
                scalars.append((str(k), v))
        if prefix and (scalars or not subtables and not arrays_of_tables):
            lines.append("[" + ".".join(toml_key(p) for p in prefix) + "]")
        lines.extend(f"{toml_key(k)} = {_toml_inline_value(v)}" for k, v in scalars)
        if (prefix and scalars) or (not prefix and scalars and (subtables or arrays_of_tables)):
            lines.append("")
        for k, aot in arrays_of_tables:
            for item in aot:
                lines.append("[[" + ".".join(toml_key(p) for p in [*prefix, k]) + "]]")
                lines.extend(f"{toml_key(str(ik))} = {_toml_inline_value(iv)}" for ik, iv in item.items() if iv is not None and not isinstance(iv, dict))
                lines.append("")
                for ik, iv in item.items():
                    if isinstance(iv, dict):
                        _emit_table(iv, [*prefix, k, str(ik)])
        for k, sub in subtables:
            _emit_table(sub, [*prefix, k])

    _emit_table(doc, [])
    text = "\n".join(lines).rstrip()
    return (text + "\n") if text else ""


def _scan_and_redact_dict_secrets(obj: Any, *, prefix: str = "", redact: bool = False) -> tuple[Any, list[dict[str, str]]]:
    secrets: list[dict[str, str]] = []
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            sk = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, str) and is_secret_kv(str(k), v) and (SENSITIVE_KEY_RE.search(str(k)) or SECRET_VALUE_RE.search(v)):
                secrets.append({"name": sk, "sha256_prefix": secret_fingerprint(v)})
                out[k] = f"${{{_env_var_token(str(k))}}}" if redact else v
            elif isinstance(v, str) and (u_res := inspect_url_secrets(v))[1]:
                r_url, u_sec = u_res
                secrets.extend({"name": f"{sk}:{u['name']}", "sha256_prefix": u["sha256_prefix"]} for u in u_sec)
                out[k] = r_url if redact else v
            elif isinstance(v, (dict, list)):
                out[k], ns = _scan_and_redact_dict_secrets(v, prefix=sk, redact=redact)
                secrets.extend(ns)
            else:
                out[k] = v
        return out, secrets
    if isinstance(obj, list):
        out_l: list[Any] = []
        for idx, item in enumerate(obj):
            if isinstance(item, str) and (u_res := inspect_url_secrets(item))[1]:
                r_url, u_sec = u_res
                secrets.extend({"name": f"{prefix}[{idx}]:{u['name']}", "sha256_prefix": u["sha256_prefix"]} for u in u_sec)
                out_l.append(r_url if redact else item)
            else:
                ni, ns = _scan_and_redact_dict_secrets(item, prefix=f"{prefix}[{idx}]", redact=redact)
                secrets.extend(ns)
                out_l.append(ni)
        return out_l, secrets
    return obj, secrets


def _json_utf8_bytes(obj: Any) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _collect_dir_doc_items(
    base_dir: Path, *, category: str, scope: str, profile: str, auth_root: Path,
    workspace: Path, home: Path, inv: ProfileInventory, prefix: str = "", subkind: str = "",
) -> None:
    probed = _probe_contained_path(base_dir, auth_root, f"{category}_dir", workspace=workspace, home=home, excluded=inv.excluded)
    if probed is None or not probed.is_dir():
        return
    for root, dirs, files in os.walk(probed, followlinks=False):
        rpath = Path(root)
        kept_dirs: list[str] = []
        for d in sorted(dirs):
            dp = rpath / d
            if d in EXCLUDED_DIR_NAMES:
                _append_excluded(inv.excluded, dp, workspace, home, "excluded_state_or_history_dir")
            elif _probe_contained_path(dp, auth_root, f"{category}:{d}", workspace=workspace, home=home, excluded=inv.excluded) is not None:
                kept_dirs.append(d)
        dirs[:] = kept_dirs
        for fname in sorted(files):
            fp = _probe_contained_path(rpath / fname, auth_root, f"{category}:{fname}", workspace=workspace, home=home, excluded=inv.excluded)
            if fp is None:
                continue
            if is_excluded_asset(fp, probed):
                _append_excluded(inv.excluded, fp, workspace, home, "excluded_history_or_db_file")
                continue
            rel = fp.relative_to(probed).as_posix()
            is_exec = os.name != "nt" and bool(fp.stat().st_mode & stat.S_IXUSR)
            inv.doc_items.append(DiscoveredDocItem(category, f"{prefix}/{rel}" if prefix else rel, scope, fp, fp.read_bytes(), profile, executable=is_exec, subkind=subkind))


def _discover_antigravity_extras(workspace: Path, home: Path, wp: bool, wu: bool, categories: set[str], inv: ProfileInventory) -> None:
    probe = partial(_probe_contained_path, workspace=workspace, home=home, excluded=inv.excluded)
    if wu:
        _record_existing_exclusions((
            (home / ".gemini/antigravity/conversations", "excluded_state_or_history_dir"),
            (home / ".gemini/antigravity/brain", "excluded_state_or_history_dir"),
            (home / ".gemini/config/.subagent_sessions", "excluded_state_or_history_dir"),
            (home / ".gemini/config/projects", "excluded_state_or_history_dir"),
            (home / ".gemini/jetski-standalone-oauth-token", "excluded_oauth_or_session_state"),
        ), workspace, home, inv.excluded)
        scan_excluded_nearby(home / ".gemini/antigravity", workspace, home, inv.excluded)

    cfg = probe(home / ".gemini/config/config.json", home, "antigravity_config_json") if wu else None
    cfg_doc = load_jsonc(cfg.read_text(encoding="utf-8")) if (cfg is not None and cfg.is_file()) else None

    if "plugins" in categories:
        for psc, pdir, proot in (("project", workspace / ".agents/plugins" if wp else None, workspace), ("user", home / ".gemini/config/plugins" if wu else None, home)):
            if (checked_dir := probe(pdir, proot, "plugins_dir")) is not None and checked_dir.is_dir():
                for entry in sorted(checked_dir.iterdir()):
                    if (checked_entry := probe(entry, proot, f"plugin:{entry.name}")) is not None and checked_entry.is_dir():
                        _collect_dir_doc_items(checked_entry, category="plugins", scope=psc, profile="antigravity", auth_root=proot, workspace=workspace, home=home, inv=inv, prefix=checked_entry.name, subkind="plugin_file")
        if cfg is not None and isinstance(cfg_doc, dict) and isinstance(cfg_doc.get("plugins"), dict) and cfg_doc["plugins"]:
            inv.doc_items.append(DiscoveredDocItem("plugins", "antigravity-plugins-registry.json", "user", cfg, _json_utf8_bytes({"plugins": _strip_secret_keys_from_dict(cfg_doc["plugins"])}), "antigravity", subkind="antigravity_plugins_registry"))

    if "manifests" in categories:
        for msc, mdir, mroot in (("project", workspace / ".agents" if wp else None, workspace), ("user", home / ".gemini/config" if wu else None, home)):
            if mdir is not None and mdir.is_dir():
                for mname in ("skills.json", "rules.json", "agents.json", "plugins.json"):
                    if (mp := probe(mdir / mname, mroot, f"manifest:{mname}")) is not None and mp.is_file():
                        inv.doc_items.append(DiscoveredDocItem("manifests", mname, msc, mp, mp.read_bytes(), "antigravity"))

    for extra_cat in ("scripts", "sidecars"):
        if extra_cat in categories and wu:
            _collect_dir_doc_items(home / ".gemini/config" / extra_cat, category=extra_cat, scope="user", profile="antigravity", auth_root=home, workspace=workspace, home=home, inv=inv)

    if "settings" in categories and wu:
        if cfg is not None and isinstance(cfg_doc, dict) and isinstance(us := cfg_doc.get("userSettings"), dict) and us:
            if kept := _strip_settings_keys(us, ANTIGRAVITY_STRIP_USER_SETTINGS, src_path=cfg, workspace=workspace, home=home, excluded=inv.excluded):
                _, sec_list = _scan_and_redact_dict_secrets(kept, prefix="userSettings", redact=False)
                inv.doc_items.append(DiscoveredDocItem("settings", "config-user-settings.json", "user", cfg, _json_utf8_bytes({"userSettings": kept}), "antigravity", subkind="antigravity_config_settings", secrets=sec_list))
        if (cli_st := probe(home / ".gemini/antigravity-cli/settings.json", home, "antigravity_cli_settings")) is not None and cli_st.is_file():
            if isinstance(sdoc := load_jsonc(cli_st.read_text(encoding="utf-8")), dict) and sdoc:
                if kept := _strip_settings_keys(sdoc, ANTIGRAVITY_STRIP_CLI_SETTINGS, src_path=cli_st, workspace=workspace, home=home, excluded=inv.excluded, record_stripped=False):
                    _, sec_list = _scan_and_redact_dict_secrets(kept, redact=False)
                    inv.doc_items.append(DiscoveredDocItem("settings", "cli-settings.json", "user", cli_st, _json_utf8_bytes(kept), "antigravity", subkind="antigravity_cli_settings", secrets=sec_list))
        if (cli_kb := probe(home / ".gemini/antigravity-cli/keybindings.json", home, "antigravity_cli_keybindings")) is not None and cli_kb.is_file() and cli_kb.read_text(encoding="utf-8").strip():
            inv.doc_items.append(DiscoveredDocItem("settings", "cli-keybindings.json", "user", cli_kb, cli_kb.read_bytes(), "antigravity", subkind="antigravity_cli_keybindings"))


def _discover_claude_extras(pp: ProfilePaths, workspace: Path, home: Path, wp: bool, wu: bool, categories: set[str], inv: ProfileInventory) -> None:
    probe = partial(_probe_contained_path, workspace=workspace, home=home, excluded=inv.excluded)
    cchome = pp.user_product_root or (home / ".claude")
    croot = pp.contained_root(cchome, "user", workspace, home)
    if wu:
        _record_existing_exclusions((
            (cchome / "plugins/cache", "excluded_state_or_history_dir"),
            (cchome / "plugins/store", "excluded_state_or_history_dir"),
            (cchome / "plugins/plugin-directory-cache-v2.json", "excluded_cache_file"),
        ), workspace, home, inv.excluded)

    if "hooks" in categories and wp and (local_st := probe(workspace / ".claude/settings.local.json", workspace, "claude_local_hooks")) is not None and local_st.is_file():
        if isinstance(doc := load_jsonc(local_st.read_text(encoding="utf-8")), dict) and doc.get("hooks"):
            inv.doc_items.append(DiscoveredDocItem("hooks", "claude-hooks.local.json", "project", local_st, _json_utf8_bytes({"hooks": doc["hooks"]}), "claude-code", subkind="claude_local_hooks_json"))

    if "settings" in categories:
        for ssc, spth, sroot in (("project", workspace / ".claude/settings.json" if wp else None, workspace), ("project", workspace / ".claude/settings.local.json" if wp else None, workspace), ("user", cchome / "settings.json" if wu else None, croot)):
            if (checked_st := probe(spth, sroot, f"claude_settings:{spth.name}" if spth else "claude_settings")) is not None and checked_st.is_file():
                if isinstance(sdoc := load_jsonc(checked_st.read_text(encoding="utf-8")), dict) and (kept := _strip_settings_keys(sdoc, CLAUDE_STRIP_SETTINGS_KEYS, src_path=checked_st, workspace=workspace, home=home, excluded=inv.excluded)):
                    _, sec_list = _scan_and_redact_dict_secrets(kept.get("env", {}), prefix="env", redact=False)
                    inv.doc_items.append(DiscoveredDocItem("settings", checked_st.name, ssc, checked_st, _json_utf8_bytes(kept), "claude-code", subkind="claude_settings", secrets=sec_list))

    if "plugins" in categories and wu:
        for fname in ("installed_plugins.json", "known_marketplaces.json"):
            if (plug_p := probe(cchome / "plugins" / fname, croot, f"claude_plugin:{fname}")) is not None and plug_p.is_file():
                inv.doc_items.append(DiscoveredDocItem("plugins", fname, "user", plug_p, plug_p.read_bytes(), "claude-code", subkind="claude_plugin_registry"))

    if "memory" in categories and wp and (mem_dir := probe(cchome / "projects" / claude_project_slug(workspace) / "memory", croot, "claude_project_memory")) is not None and mem_dir.is_dir():
        for f in _iter_contained_files(mem_dir, croot, "claude_memory", workspace=workspace, home=home, excluded=inv.excluded):
            if f.suffix == ".md":
                inv.doc_items.append(DiscoveredDocItem("memory", f.relative_to(mem_dir).as_posix(), "project", f, f.read_bytes(), "claude-code", subkind="claude_project_memory"))


def _discover_codex_extras(pp: ProfilePaths, workspace: Path, home: Path, wp: bool, wu: bool, categories: set[str], inv: ProfileInventory) -> None:
    probe = partial(_probe_contained_path, workspace=workspace, home=home, excluded=inv.excluded)
    chome = pp.user_mcp.parent if pp.user_mcp else (home / ".codex")
    croot = pp.contained_root(chome, "user", workspace, home)
    if wu:
        _record_existing_exclusions((
            (chome / "memories", "excluded_generated_memory"),
            (chome / "memories_v2", "excluded_generated_memory"),
            (chome / "auth.json", "excluded_oauth_or_session_state"),
            (chome / "archived_sessions", "excluded_state_or_history_dir"),
        ), workspace, home, inv.excluded)

    if "scripts" in categories and wu:
        _collect_dir_doc_items(chome / "scripts", category="scripts", scope="user", profile="codex", auth_root=croot, workspace=workspace, home=home, inv=inv)

    if "hooks" in categories:
        for rsc, rdir, rroot in (("project", workspace / ".codex/rules" if wp else None, workspace), ("user", chome / "rules" if wu else None, croot)):
            if (checked_rdir := probe(rdir, rroot, "codex_rules_dir")) is not None and checked_rdir.is_dir():
                for f in _iter_contained_files(checked_rdir, rroot, "codex_rule", workspace=workspace, home=home, excluded=inv.excluded):
                    if f.suffix == ".rules":
                        inv.doc_items.append(DiscoveredDocItem("hooks", f.relative_to(checked_rdir).as_posix(), rsc, f, f.read_bytes(), "codex", subkind="codex_policy_rule"))

    if "settings" in categories:
        for ssc, cpth, sroot in (("project", pp.proj_mcp if wp else None, workspace), ("user", pp.user_mcp if wu else None, croot)):
            if (checked_cfg := probe(cpth, sroot, f"codex_settings:{cpth.name}" if cpth else "codex_settings")) is not None and checked_cfg.is_file() and (text := checked_cfg.read_text(encoding="utf-8")).strip():
                if kept := _strip_settings_keys(tomllib.loads(text), CODEX_STRIP_SETTINGS_KEYS, src_path=checked_cfg, workspace=workspace, home=home, excluded=inv.excluded):
                    _, sec_list = _scan_and_redact_dict_secrets(kept, redact=False)
                    if rendered := render_toml_document(kept):
                        inv.doc_items.append(DiscoveredDocItem("settings", "config.toml", ssc, checked_cfg, rendered.encode("utf-8"), "codex", subkind="codex_toml_settings", secrets=sec_list))


def _scan_declared_exclusions(pp: ProfilePaths, workspace: Path, home: Path, wp: bool, wu: bool, inv: ProfileInventory) -> None:
    seen = {x["path"] for x in inv.excluded}
    scan_dirs = [workspace / f".{pp.profile.split('-')[0]}", home / f".{pp.profile.split('-')[0]}"]
    for cand_path in (
        pp.proj_doc, pp.proj_rules, pp.proj_skills, pp.proj_cmds, pp.proj_agents, pp.proj_workflows, pp.proj_hooks, pp.proj_mcp,
        pp.user_doc, pp.user_rules, pp.user_skills, pp.user_cmds, pp.user_agents, pp.user_workflows, pp.user_hooks, pp.user_mcp, pp.user_memory,
    ):
        if cand_path is not None:
            pdir = cand_path.parent if cand_path.suffix else cand_path
            if pdir not in scan_dirs and pdir not in (workspace, home):
                scan_dirs.append(pdir)
    if pp.user_product_root is not None and pp.user_product_root not in scan_dirs:
        scan_dirs.append(pp.user_product_root)
    if pp.profile == "antigravity":
        scan_dirs.extend(d for d in (home / ".gemini/antigravity", home / ".gemini/config") if d not in scan_dirs)
    for sdir in scan_dirs:
        is_w = sdir.is_relative_to(workspace)
        if (wp and is_w) or (wu and not is_w):
            scan_excluded_nearby(sdir, workspace, home, inv.excluded)
    if wp:
        scan_excluded_nearby(workspace, workspace, home, inv.excluded)
    if wu:
        for rel_p, reason in pp.excluded_user_paths:
            cand = home / rel_p
            if cand.exists() or cand.is_symlink():
                lp = logical_path_str(cand, workspace, home)
                if lp not in seen:
                    _append_excluded(inv.excluded, cand, workspace, home, reason)
                    seen.add(lp)


# Leave room under the 255-byte component limit for atomic_write_bytes' temporary suffix.
_RULE_LEAF_BYTES = 224
_GENERATED_RULE_ID_BYTES = _RULE_LEAF_BYTES - len(".instructions.md")


def _discover_profile_instructions(pp: ProfilePaths, workspace: Path, home: Path, wp: bool, wu: bool, inv: ProfileInventory) -> None:
    seen_rp: set[Path] = set()
    cands: list[tuple[str, Path, Path]] = []

    def _collect_rule_path(sc: str, pth: Path | None, root: Path) -> None:
        probed = _probe_contained_path(pth, root, f"rule:{pth.name}" if pth else "rule", workspace=workspace, home=home, excluded=inv.excluded)
        if probed is None:
            return
        if probed.is_file():
            cands.append((sc, probed, root))
        elif probed.is_dir():
            for f in _iter_contained_files(probed, root, "rule", workspace=workspace, home=home, excluded=inv.excluded, record_excluded_assets=True):
                if f.suffix in (".mdc", ".md"):
                    cands.append((sc, f, root))

    if wp:
        project_doc = next((workspace / n for n in _ZED_PROJECT_INSTRUCTIONS if (workspace / n).is_file()), None) if pp.profile == "zed" else pp.proj_doc
        _collect_rule_path("project", project_doc, workspace)
        _collect_rule_path("project", pp.proj_rules, workspace)
        if pp.profile == "codex":
            _collect_rule_path("project", workspace / "AGENTS.override.md", workspace)
            for root, dirs, files in os.walk(workspace):
                dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in EXCLUDED_DIR_NAMES)
                if (folder := Path(root)) != workspace:
                    for name in ("AGENTS.override.md", "AGENTS.md"):
                        if name in files:
                            _collect_rule_path("project", folder / name, workspace)
    if wu:
        user_doc_root = pp.contained_root(pp.user_doc, "user", workspace, home)
        _collect_rule_path("user", pp.user_doc, user_doc_root)
        if pp.profile == "codex" and pp.user_doc is not None:
            _collect_rule_path("user", pp.user_doc.parent / "AGENTS.override.md", user_doc_root)
        _collect_rule_path("user", pp.user_rules, home)
    for lc, ls, lp in pp.legacy:
        if lc == "instructions" and ((ls == "project" and wp) or (ls == "user" and wu)):
            _collect_rule_path(ls, lp, workspace if ls == "project" else home)

    ex_slugs = {(x.scope, x.kind, x.slug) for x in inv.rules}
    siblings: dict[tuple[str, str, str], set[tuple[str, tuple[str, ...], str]]] = {}
    collisions: list[tuple[DiscoveredRule, Path]] = []
    for rsc, rpath, aroot in cands:
        validate_contained(rpath, aroot, f"rule:{rpath.name}")
        if (rp := rpath.resolve()) in seen_rp:
            continue
        seen_rp.add(rp)
        rel = rpath.relative_to(aroot)
        rules_root = pp.proj_rules if rsc == "project" else pp.user_rules
        scoped = pp.profile == "codex" and rsc == "project" and len(rel.parts) > 1
        native_rule = rules_root is not None and rpath.is_relative_to(rules_root)
        nested = native_rule and rules_root is not None and rpath.parent != rules_root
        for pr in parse_rule_files(rpath, rsc, pp.profile, native_rule=native_rule):
            pr.directory_scoped = scoped
            if scoped or nested:
                pr.slug = f"{pr.slug}-{sha256_bytes(rel.as_posix().encode())[:12]}"
            key = (pr.scope, pr.kind, pr.slug)
            # Explicit section IDs and directory-qualified rules keep their existing precedence.
            sibling = native_rule and not (scoped or nested) and (
                pp.profile == "claude-code" or rpath.name not in _ROOT_INSTRUCTION_NAMES
            )
            if sibling:
                signature = (pr.body.strip(), tuple(pr.globs), pr.description)
                if key in ex_slugs:
                    if key not in siblings or signature in siblings[key]:
                        continue
                    collisions.append((pr, rel))
                siblings.setdefault(key, set()).add(signature)
            elif key in ex_slugs:
                continue
            inv.rules.append(pr)
            ex_slugs.add(key)

    # Reserve all original names first, even those sorted after a colliding pair.
    if collisions:
        occupied = {(r.scope, r.slug) for r in inv.rules}
        for rule, rel in collisions:
            digest = sha256_bytes(rel.as_posix().encode())[:12]
            number = 1
            while True:
                suffix = f"-{digest}" + (f"-{number}" if number > 1 else "")
                # slugify emits ASCII. Shorten only a generated ID, never an explicit ID.
                candidate = rule.slug[:_GENERATED_RULE_ID_BYTES - len(suffix)] + suffix
                if (rule.scope, candidate) not in occupied:
                    rule.slug = candidate
                    occupied.add((rule.scope, candidate))
                    break
                number += 1


def _discover_profile_skills(pp: ProfilePaths, workspace: Path, home: Path, wp: bool, wu: bool, inv: ProfileInventory) -> None:
    sroots: list[tuple[str, Path, Path]] = []
    if wp and pp.proj_skills:
        sroots.append(("project", pp.proj_skills, workspace))
    if wu and pp.user_skills:
        sroots.append(("user", pp.user_skills, pp.contained_root(pp.user_skills, "user", workspace, home)))
    for lc, ls, lp in pp.legacy:
        if lc == "skills" and ((ls == "project" and wp) or (ls == "user" and wu)):
            sroots.append((ls, lp, pp.contained_root(lp, ls, workspace, home)))
    seen_sk: set[tuple[str, str]] = set()
    for ssc, sroot, aroot in sroots:
        inv.skills.extend(_discover_skills_in_dir(sroot, aroot, scope=ssc, profile=pp.profile, skip_hidden=pp.skip_hidden_skills, workspace=workspace, home=home, excluded=inv.excluded, seen=seen_sk))


def _discover_profile_mcp(pp: ProfilePaths, workspace: Path, home: Path, wp: bool, wu: bool, inv: ProfileInventory) -> None:
    probe = partial(_probe_contained_path, workspace=workspace, home=home, excluded=inv.excluded)

    def _collect_mcp(scope_name: str, servers: Iterable[NormalizedMcp], *, dedupe: bool = False) -> None:
        existing_names = {s.name for s in inv.mcp_servers[scope_name]} if dedupe else set()
        for srv in servers:
            if not (dedupe and srv.name in existing_names):
                srv.source_profile = pp.profile
                inv.mcp_servers[scope_name].append(srv)
                existing_names.add(srv.name)

    if wp and (pmcp := probe(pp.proj_mcp, workspace, "project_mcp")) is not None:
        _collect_mcp("project", read_mcp_file(pmcp, pp.proj_mcp_key, pp.proj_mcp_style).values())
    if wp and pp.profile == "claude-code" and pp.user_mcp and pp.user_mcp.is_file():
        validate_contained(pp.user_mcp, pp.contained_root(pp.user_mcp, "user", workspace, home), "claude_local_mcp")
        for ws_cand in dict.fromkeys((str(workspace.resolve()), str(workspace))):
            ptr = f"/projects/{ws_cand.replace('~', '~0').replace('/', '~1')}/mcpServers"
            _collect_mcp("project", read_mcp_file(pp.user_mcp, ptr, "claude-code").values(), dedupe=True)
    if wu and pp.user_mcp and (umcp := probe(pp.user_mcp, pp.contained_root(pp.user_mcp, "user", workspace, home), "user_mcp")) is not None:
        _collect_mcp("user", read_mcp_file(umcp, pp.user_mcp_key, pp.user_mcp_style).values())
    for lc, ls, lp in pp.legacy:
        if lc == "mcp" and ((ls == "project" and wp) or (ls == "user" and wu)):
            if (lmcp := probe(lp, workspace if ls == "project" else home, "legacy_mcp")) is not None:
                _collect_mcp(ls, read_mcp_file(lmcp, "mcpServers", pp.profile).values(), dedupe=True)


def _discover_profile_documents(pp: ProfilePaths, workspace: Path, home: Path, wp: bool, wu: bool, categories: set[str], inv: ProfileInventory) -> None:
    document_roots: list[tuple[str, str, Path | None]] = [
        ("commands", "project", pp.proj_cmds if wp else None), ("commands", "user", pp.user_cmds if wu else None),
        ("agents", "project", pp.proj_agents if wp else None), ("agents", "user", pp.user_agents if wu else None),
        ("workflows", "project", pp.proj_workflows if wp else None), ("workflows", "user", pp.user_workflows if wu else None),
        ("memory", "user", pp.user_memory if wu else None),
        *((lc, ls, lroot) for lc, ls, lroot in pp.legacy if lc == "workflows" and ((ls == "project" and wp) or (ls == "user" and wu))),
    ]
    for cat, dsc, dpth in document_roots:
        if cat not in categories or dpth is None:
            continue
        aroot = pp.contained_root(dpth, dsc, workspace, home)
        if (probed := _probe_contained_path(dpth, aroot, f"{cat}_dir", workspace=workspace, home=home, excluded=inv.excluded)) is None or not probed.is_dir():
            continue
        for f in _iter_contained_files(probed, aroot, cat, workspace=workspace, home=home, excluded=inv.excluded, record_excluded_assets=True):
            rel_name = f.relative_to(probed).as_posix()
            sk_tag = "agent_nested" if (pp.profile == "antigravity" and cat == "agents" and f.name == "agent.md" and "/" in rel_name) else ""
            inv.doc_items.append(DiscoveredDocItem(cat, rel_name, dsc, f, f.read_bytes(), pp.profile, subkind=sk_tag))


def _discover_profile_hooks(pp: ProfilePaths, workspace: Path, home: Path, wp: bool, wu: bool, inv: ProfileInventory) -> None:
    hook_sources: list[tuple[str, Path | None, Path]] = [
        ("project", pp.proj_hooks if wp else None, workspace),
        ("user", pp.user_hooks if wu else None, pp.contained_root(pp.user_hooks, "user", workspace, home)),
        *((ls, lp, pp.contained_root(lp, ls, workspace, home)) for lc, ls, lp in pp.legacy if lc == "hooks" and ((ls == "project" and wp) or (ls == "user" and wu))),
    ]
    found_hook_scopes: set[str] = set()
    for idx, (hsc, hpth, aroot) in enumerate(hook_sources):
        if (idx >= 2 and hsc in found_hook_scopes) or (probed := _probe_contained_path(hpth, aroot, "hooks", workspace=workspace, home=home, excluded=inv.excluded)) is None:
            continue
        if probed.is_file():
            found_hook_scopes.add(hsc)
            if pp.hooks_in_settings and probed.name.startswith("settings"):
                if isinstance(doc := load_jsonc(probed.read_text(encoding="utf-8")), dict) and doc.get("hooks"):
                    prefix = pp.profile.split("-")[0]
                    inv.doc_items.append(DiscoveredDocItem("hooks", f"{prefix}-hooks.json", hsc, probed, _json_utf8_bytes({"hooks": doc["hooks"]}), pp.profile, subkind=f"{prefix}_hooks_json"))
            else:
                inv.doc_items.append(DiscoveredDocItem("hooks", probed.name, hsc, probed, probed.read_bytes(), pp.profile))
        elif probed.is_dir():
            found_hook_scopes.add(hsc)
            for f in _iter_contained_files(probed, aroot, "hook", workspace=workspace, home=home, excluded=inv.excluded):
                inv.doc_items.append(DiscoveredDocItem("hooks", f.relative_to(probed).as_posix(), hsc, f, f.read_bytes(), pp.profile, executable=(os.name != "nt" and bool(f.stat().st_mode & stat.S_IXUSR))))


def discover_profile(profile: str, workspace: Path, home: Path, scope: str, categories: set[str]) -> ProfileInventory:
    pp = get_profile_paths(profile, workspace, home)
    inv = ProfileInventory(profile=pp.profile)
    wp, wu = scope in ("project", "all"), scope in ("user", "all")

    _scan_declared_exclusions(pp, workspace, home, wp, wu, inv)
    if "instructions" in categories:
        _discover_profile_instructions(pp, workspace, home, wp, wu, inv)
    if "skills" in categories:
        _discover_profile_skills(pp, workspace, home, wp, wu, inv)
    if "mcp" in categories:
        _discover_profile_mcp(pp, workspace, home, wp, wu, inv)
    _discover_profile_documents(pp, workspace, home, wp, wu, categories, inv)
    if "hooks" in categories:
        _discover_profile_hooks(pp, workspace, home, wp, wu, inv)

    if pp.profile == "antigravity":
        _discover_antigravity_extras(workspace, home, wp, wu, categories, inv)
    elif pp.profile == "claude-code":
        _discover_claude_extras(pp, workspace, home, wp, wu, categories, inv)
    elif pp.profile == "codex":
        _discover_codex_extras(pp, workspace, home, wp, wu, categories, inv)

    if "env_secrets" in categories and wp and workspace.is_dir():
        for entry in sorted(workspace.iterdir()):
            if (entry.is_file() or entry.is_symlink()) and is_project_dotenv(entry.name):
                if (checked_env := _probe_contained_path(entry, workspace, f"dotenv:{entry.name}", workspace=workspace, home=home, excluded=inv.excluded)) is not None:
                    raw_env = checked_env.read_text(encoding="utf-8")
                    inv.env_files.append(DiscoveredEnvFile(checked_env.name, "project", checked_env, raw_env, parse_dotenv_secrets(raw_env)[1]))
    return inv


# --- Migration Writers & Converters ---


@dataclass
class _WriteCtx:
    backups: BackupManager
    warnings: list[dict[str, Any]]
    dry_run: bool
    allow_git_tracked_secrets: bool = False


def write_managed_file(
    dst: Path, data: bytes, *, has_secrets: bool, executable: bool = False, private_parent: bool = False,
    private_mode: bool | None = None, allow_git_tracked_secrets: bool = False, auth_root: Path | None = None,
    backups: BackupManager, warnings: list[dict[str, Any]], dry_run: bool,
) -> str | None:
    if auth_root is not None:
        validate_contained(dst, auth_root, f"write:{dst.name}")
    if has_secrets:
        gs = git_path_status(dst)
        if gs == "tracked" and not allow_git_tracked_secrets:
            raise SafetyRefusalError(
                "git_tracked_secret_refusal",
                f"Refusing to write literal secrets into Git-tracked file '{dst.name}'. "
                "Use --redact-secrets, --scope user, git rm --cached + .gitignore, or --allow-git-tracked-secrets.",
                {"path": str(dst)},
            )
        if gs == "untracked-unignored":
            msg = f"Wrote 0600 secret-bearing file '{dst.name}' inside a Git worktree; add it to .gitignore before committing."
            warnings.append({"code": "git_unignored_secret_file", "path": str(dst), "message": msg})
            warn_err(msg)
    eff_private = has_secrets if private_mode is None else bool(private_mode or has_secrets)
    if dst.exists() and dst.is_file() and dst.read_bytes() == data:
        _ensure_private_if_needed(dst, has_secrets=eff_private, executable=executable, dry_run=dry_run)
        return None
    bpath = backups.backup_if_exists(dst)
    mode = (0o700 if executable else 0o600) if eff_private else (0o755 if executable else 0o644)
    atomic_write_bytes(dst, data, mode=mode, private_parent=(private_parent or eff_private), dry_run=dry_run)
    return bpath


def _write_or_compare_text_rule(
    rule_slug: str, dst: Path, rendered: str, *, auth_root: Path,
    backups: BackupManager, warnings: list[dict[str, Any]], dry_run: bool,
    allow_git_tracked_secrets: bool = False, note: str | None = None,
) -> dict[str, Any]:
    data = rendered.encode("utf-8")
    has_sec = _payload_has_secrets(data)
    if dst.exists():
        if not dst.is_file():
            return act("instructions", rule_slug, "conflict", dst, reason="destination_is_directory")
        if dst.read_text(encoding="utf-8").strip() == rendered.strip():
            _ensure_private_if_needed(dst, has_secrets=has_sec, dry_run=dry_run)
            return act("instructions", rule_slug, "noop", dst)
        return act("instructions", rule_slug, "conflict", dst)
    write_managed_file(
        dst, data, has_secrets=has_sec, allow_git_tracked_secrets=allow_git_tracked_secrets,
        auth_root=auth_root, backups=backups, warnings=warnings, dry_run=dry_run,
    )
    return act("instructions", rule_slug, "migrated", dst, note=note)


def _merge_section_into_target_doc(
    cat: str, item_id: str, dst: Path, section_id: str, section_body: str, *, auth_root: Path,
    backups: BackupManager, warnings: list[dict[str, Any]], dry_run: bool,
    allow_git_tracked_secrets: bool = False, conflict_reason: str | None = None, note: str | None = None,
) -> dict[str, Any]:
    if dst.exists() and not dst.is_file():
        return act(cat, item_id, "conflict", dst, reason="destination_is_directory")
    existing = dst.read_text(encoding="utf-8") if dst.exists() else ""
    merged, status = merge_markdown_section(existing, section_id, section_body)
    if status == "conflict":
        return act(cat, item_id, "conflict", dst, reason=conflict_reason)
    data = merged.encode("utf-8")
    has_sec = _payload_has_secrets(data)
    if status == "added":
        write_managed_file(
            dst, data, has_secrets=has_sec, allow_git_tracked_secrets=allow_git_tracked_secrets,
            auth_root=auth_root, backups=backups, warnings=warnings, dry_run=dry_run,
        )
    elif status == "noop":
        _ensure_private_if_needed(dst, has_secrets=has_sec, dry_run=dry_run)
    return act(cat, item_id, "noop" if status == "noop" else "migrated", dst, note=note)


def _write_or_compare_target_bytes(
    cat: str, item_id: str, dst: Path, data: bytes, *, auth_root: Path, ctx: _WriteCtx,
    src_path: Path | None = None, has_secrets: bool = False, private_mode: bool | None = None,
    report_has_secrets: bool = False, executable: bool = False, check_exec_mode: bool = False,
    conflict_reason: str | None = None, note: str | None = None,
) -> dict[str, Any]:
    sec_kw = {"has_secrets": has_secrets} if report_has_secrets else {}
    eff_private = has_secrets if private_mode is None else bool(private_mode or has_secrets)
    if src_path is not None and dst.resolve(strict=False) == src_path.resolve(strict=False):
        _ensure_private_if_needed(dst, has_secrets=eff_private, executable=executable, dry_run=ctx.dry_run)
        return act(cat, item_id, "noop", dst, **sec_kw)
    if dst.exists():
        same = dst.is_file() and dst.read_bytes() == data
        mode_ok = (not check_exec_mode) or os.name == "nt" or (bool(dst.stat().st_mode & stat.S_IXUSR) == executable)
        if same and mode_ok:
            _ensure_private_if_needed(dst, has_secrets=eff_private, executable=executable, dry_run=ctx.dry_run)
            return act(cat, item_id, "noop", dst, **sec_kw)
        return act(cat, item_id, "conflict", dst, reason="destination_is_directory" if dst.is_dir() else conflict_reason)
    write_managed_file(
        dst, data, has_secrets=has_secrets, executable=executable, private_mode=eff_private,
        allow_git_tracked_secrets=ctx.allow_git_tracked_secrets, auth_root=auth_root,
        backups=ctx.backups, warnings=ctx.warnings, dry_run=ctx.dry_run,
    )
    return act(cat, item_id, "migrated", dst, note=note, **sec_kw)


def _build_glob_rule_meta(style: str, rule: DiscoveredRule) -> tuple[str, dict[str, Any]]:
    gval: Any = rule.globs[0] if len(rule.globs) == 1 else ", ".join(rule.globs)
    joined = ", ".join(rule.globs)
    table: dict[str, tuple[str, dict[str, Any]]] = {
        "paths": (".md", {"paths": rule.globs}),
        "apply_to": (".instructions.md", {"applyTo": joined}),
        "globs_mdc": (".mdc", {"globs": gval, "alwaysApply": False}),
        "globs_md": (".md", {"globs": gval, "alwaysApply": False}),
        "kiro_filematch": (".md", {"inclusion": "fileMatch", "fileMatchPattern": gval}),
        "trigger_glob": (".md", {"trigger": "glob", "globs": joined, **({"description": rule.description} if rule.description else {})}),
    }
    return table[style]


def _build_model_rule_meta(style: str, rule: DiscoveredRule, tp: str) -> tuple[str, dict[str, Any]]:
    desc = rule.description or f"Rule {rule.slug}"
    table: dict[str, tuple[str, dict[str, Any]]] = {
        "desc_mdc": (".mdc", {"description": rule.description, "alwaysApply": False}),
        "desc_md": (".md", {"description": desc, "alwaysApply": False}),
        "trigger_model": (".md", {"trigger": "model_decision", "description": desc if tp == "antigravity" else rule.description}),
        "kiro_auto": (".md", {"inclusion": "auto", "description": desc}),
    }
    return table[style]


def apply_rule_to_target(
    rule: DiscoveredRule, tpp: ProfilePaths, *, workspace: Path, home: Path | None = None,
    allow_broaden_scope: bool, redact_secrets: bool = False, allow_git_tracked_secrets: bool = False,
    backups: BackupManager, warnings: list[dict[str, Any]], dry_run: bool,
) -> dict[str, Any]:
    tp, is_p = tpp.profile, rule.scope == "project"
    if reason := rule_deferral(rule):
        return act("instructions", rule.slug, "deferred", reason=reason)

    target_root = partial(tpp.validated_target_root, scope=rule.scope, workspace=workspace, home=home or workspace, kind="rule")
    write_rule = partial(_write_or_compare_text_rule, rule.slug, backups=backups, warnings=warnings, dry_run=dry_run, allow_git_tracked_secrets=allow_git_tracked_secrets)
    merge_doc = partial(_merge_section_into_target_doc, "instructions", rule.slug, backups=backups, warnings=warnings, dry_run=dry_run, allow_git_tracked_secrets=allow_git_tracked_secrets)
    rdir = tpp.proj_rules if is_p else tpp.user_rules
    ddoc = tpp.proj_doc if is_p else tpp.user_doc
    sdir = tpp.proj_skills if is_p else tpp.user_skills

    rule_body = _redact_document_text(rule.body) if redact_secrets else rule.body
    if tp == "zed" and is_p and (rule.kind == "always_on" or (rule.kind == "glob_scoped" and allow_broaden_scope)):
        first = _ZED_PROJECT_INSTRUCTIONS.index("AGENTS.md")
        if sh := [n for n in _ZED_PROJECT_INSTRUCTIONS[:first] if (workspace / n).is_file()]:
            warnings.append({"code": "zed_first_match_shadow_check", "profile": "zed", "present_files": sh, "message": f"Native Zed selects {sh[0]} before AGENTS.md; shadowing files are unchanged."})

    if rule.kind == "always_on":
        dst = (ddoc.parent / "AGENTS.override.md") if (tp == "codex" and rule.is_override and ddoc is not None) else ddoc
        if dst is None:
            if rdir is None:
                return act("instructions", rule.slug, "deferred", reason="no_target_rule_surface")
            root = target_root(rdir)
            if is_p and tp == "cline" and rdir.is_file():
                return merge_doc(rdir, rule.slug, rule_body, auth_root=root)
            dst = rdir / f"{rule.slug}.md"
            return write_rule(dst, rule_body.strip() + "\n", auth_root=target_root(dst))
        root = target_root(dst)
        if dst.resolve(strict=False) == rule.source_path.resolve(strict=False):
            _ensure_private_if_needed(dst, has_secrets=_payload_has_secrets(rule_body.encode("utf-8")), dry_run=dry_run)
            return act("instructions", rule.slug, "noop", dst)
        return merge_doc(dst, rule.slug, rule_body, auth_root=root, conflict_reason="divergent_section_with_same_id")

    if rule.kind == "glob_scoped":
        glob_blocked_user = not is_p and tpp.user_rules_always_apply
        if tpp.rule_glob_style and rdir and not glob_blocked_user:
            ext, meta = _build_glob_rule_meta(tpp.rule_glob_style, rule)
            dst = rdir / f"{rule.slug}{ext}"
            return write_rule(dst, render_frontmatter(meta, rule_body), auth_root=target_root(dst), note="Converted glob-scoped rule; activation timing is host-specific")
        if allow_broaden_scope and ddoc is not None:
            return merge_doc(ddoc, rule.slug, f"> Scoped guideline (`{', '.join(rule.globs)}`)\n\n{rule_body.strip()}\n", auth_root=target_root(ddoc), note="Broadened glob rule (--allow-broaden-scope)")
        reason = f"{tp.split('-')[0]}_user_rules_always_apply_cannot_scope_globs" if glob_blocked_user else f"{tp} lacks verified file-glob rule frontmatter; handed off instead of widening scope"
        return _handoff(
            "instructions", rule.slug, src_profile=rule.source_profile, dst_profile=tp,
            src_path=rule.source_path, intended_target=(rdir / f"{rule.slug}.md") if rdir else ddoc, reason=reason,
            guidance=f"Read references/products/{tp}.md and references/instructions.md; adapt glob pattern {rule.globs} manually (or convert into an on-demand Skill) without widening into unconditional rules unless intended.",
            has_secrets=_payload_has_secrets(rule_body.encode("utf-8")),
        )

    if rule.kind == "model_selected":
        desc = rule.description or f"Rule {rule.slug}"
        if tpp.rule_model_style and rdir:
            ext, meta = _build_model_rule_meta(tpp.rule_model_style, rule, tp)
            dst, rendered = rdir / f"{rule.slug}{ext}", render_frontmatter(meta, rule_body)
        elif sdir is not None:
            dst, rendered = sdir / rule.slug / "SKILL.md", render_frontmatter({"name": rule.slug, "description": desc}, rule_body)
        else:
            return act("instructions", rule.slug, "deferred", reason="no_on_demand_surface")
        return write_rule(dst, rendered, auth_root=target_root(dst), note="Converted model-selected rule to on-demand surface")

    manual_style = tpp.rule_manual_style
    if manual_style in ("kiro_manual", "trigger_manual") and rdir:
        meta = {"inclusion": "manual"} if manual_style == "kiro_manual" else {"trigger": "manual", **({"description": rule.description} if rule.description else {})}
        dst = rdir / f"{rule.slug}.md"
        return write_rule(dst, render_frontmatter(meta, rule_body), auth_root=target_root(dst), note=f"Mapped manual rule via {manual_style}")
    if manual_style == "manual_skill" and sdir is not None:
        dst = sdir / rule.slug / "SKILL.md"
        rendered = render_frontmatter({"name": rule.slug, "description": f"Manual workflow /{rule.slug} (explicit invocation only).", "disable-model-invocation": True}, rule_body)
        return write_rule(dst, rendered, auth_root=target_root(dst), note="Converted manual rule to manual-only Skill (disable-model-invocation: true)")
    if (cdir := (tpp.proj_cmds if is_p else tpp.user_cmds)) is not None and tp != "gemini-cli":
        dst = cdir / f"{rule.slug}{_VSCODE_DOC_SUFFIXES['commands'] if tp == 'vscode' else '.md'}"
        return write_rule(dst, rule_body.strip() + "\n", auth_root=target_root(dst), note="Converted manual rule to explicit command/prompt")
    return _handoff(
        "instructions", rule.slug, src_profile=rule.source_profile, dst_profile=tp,
        src_path=rule.source_path, intended_target=rdir,
        reason=f"{tp} lacks verified manual-only rule flag; handed off instead of making always-on",
        guidance=f"Read references/products/{tp}.md and references/instructions.md; rewrite as an explicit slash command or manual-only Skill rather than placing in {tp} always-on rules.",
        has_secrets=_payload_has_secrets(rule_body.encode("utf-8")),
    )


def _payload_has_secrets(data: bytes) -> bool:
    return _document_text_has_secrets(data.decode("utf-8", errors="replace"))


def _resource_contains_secrets(content: bytes) -> bool:
    text = content.decode("utf-8", errors="replace")
    return bool(parse_dotenv_secrets(text)[1]) or _document_text_has_secrets(text)


def _redact_resource(content: bytes) -> bytes:
    text = content.decode("utf-8", errors="surrogateescape")
    redacted, _ = parse_dotenv_secrets(text, redact=True)
    return _redact_document_text(redacted).encode("utf-8", errors="surrogateescape")


def _prepare_resource_bytes(content: bytes, redact_secrets: bool) -> tuple[bytes, bool, bool]:
    raw_sec = _resource_contains_secrets(content)
    out = _redact_resource(content) if (redact_secrets and raw_sec) else content
    return out, raw_sec, (_resource_contains_secrets(out) if (redact_secrets and raw_sec) else raw_sec)


def _prepare_json_or_resource_bytes(content: bytes, redact_secrets: bool) -> tuple[bytes, bool]:
    """Scan and optionally redact JSON/JSONC dicts or generic text/binary resources."""
    try:
        parsed = load_jsonc(content.decode("utf-8"))
    except Exception:
        parsed = None
    if isinstance(parsed, dict):
        work_doc: Any = parsed
        if redact_secrets:
            work_doc, _ = _scan_and_redact_dict_secrets(work_doc, redact=True)
            out_bytes = _json_utf8_bytes(work_doc)
            out_bytes, _, text_sec = _prepare_resource_bytes(out_bytes, True)
            _, sec_after = _scan_and_redact_dict_secrets(work_doc, redact=False)
            return out_bytes, bool(sec_after) or _document_has_secrets(work_doc) or text_sec
        _, sec_found = _scan_and_redact_dict_secrets(work_doc, redact=False)
        return content, bool(sec_found) or _document_has_secrets(work_doc) or _resource_contains_secrets(content)
    out_bytes, _, has_sec = _prepare_resource_bytes(content, redact_secrets)
    return out_bytes, has_sec


def _synthesize_skill_frontmatter(skill: DiscoveredSkill) -> tuple[bytes | None, list[str]]:
    if skill.meta.get("name") == skill.name and str(skill.meta.get("description") or "").strip():
        return None, []
    nm = {**skill.meta, "name": skill.name}
    if not str(nm.get("description") or "").strip():
        nm["description"] = _first_summary_line(skill.body, f"Skill {skill.name}")
    return render_frontmatter(nm, skill.body).encode("utf-8"), ["Synthesized SKILL.md frontmatter (name/description)"]


def _write_skill_to_directory(
    skill: DiscoveredSkill, dst_dir: Path, sroot: Path, *, alt_md: bytes | None, notes: list[str], auth_src: Path,
    allow_git_tracked_secrets: bool, backups: BackupManager, warnings: list[dict[str, Any]], dry_run: bool, redact_secrets: bool,
) -> dict[str, Any]:
    raw_files = dict(skill.verified_files) if skill.verified_files is not None else {rel: (p.read_bytes(), ex) for p, rel, ex in _iter_skill_files(skill.directory, auth_src, skill.name)}
    if alt_md is not None:
        sk_md = Path("SKILL.md")
        raw_files[sk_md] = (alt_md, raw_files.get(sk_md, (b"", False))[1])

    src_map: dict[Path, tuple[bytes, bool, bool]] = {}
    for rel, (content, executable) in raw_files.items():
        out_bytes, raw_sec, has_sec = _prepare_resource_bytes(content, redact_secrets)
        src_map[rel] = (out_bytes, executable, raw_sec or has_sec)

    if dst_dir.exists():
        if not dst_dir.is_dir():
            return act("skills", skill.name, "conflict", dst_dir, reason="destination_is_not_directory")
        dst_map: dict[Path, bytes] = {}
        for p in sorted(dst_dir.rglob("*")):
            validate_contained(p, sroot, "target_skill_resource")
            if p.is_file():
                dst_map[p.relative_to(dst_dir)] = p.read_bytes()
        if {k: v[0] for k, v in src_map.items()} == dst_map:
            for rel, (_, is_ex, priv) in src_map.items():
                _ensure_private_if_needed(dst_dir / rel, has_secrets=priv, executable=is_ex, dry_run=dry_run)
            return act("skills", skill.name, "noop", dst_dir)
        return act("skills", skill.name, "conflict", dst_dir, reason="existing_skill_has_different_content")

    for rel, (data, is_ex, priv) in src_map.items():
        write_managed_file(
            dst_dir / rel, data, has_secrets=priv, executable=is_ex,
            allow_git_tracked_secrets=allow_git_tracked_secrets, auth_root=sroot,
            backups=backups, warnings=warnings, dry_run=dry_run,
        )
    return act("skills", skill.name, "migrated", dst_dir, note="; ".join(notes) if notes else None)


def apply_skill_to_target(
    skill: DiscoveredSkill, tpp: ProfilePaths, *, workspace: Path, home: Path,
    allow_git_tracked_secrets: bool, backups: BackupManager, warnings: list[dict[str, Any]], dry_run: bool,
    redact_secrets: bool = False,
) -> dict[str, Any]:
    sdir = tpp.proj_skills if skill.scope == "project" else tpp.user_skills
    if sdir is None:
        return act("skills", skill.name, "deferred", reason="no_target_skills_dir")
    dst_dir = sdir / skill.name
    sroot = tpp.contained_root(sdir, skill.scope, workspace, home)
    validate_contained(dst_dir, sroot, "target_skill")
    auth_src = skill.auth_root or (workspace if skill.scope == "project" else home)
    if dst_dir.resolve(strict=False) == skill.directory.resolve(strict=False):
        return act("skills", skill.name, "noop", dst_dir)

    notes: list[str] = []
    alt_md: bytes | None = None
    if tpp.profile == "qwen-code" and "allowed-tools" in skill.meta and "allowedTools" not in skill.meta:
        nm = dict(skill.meta)
        tr = nm.pop("allowed-tools")
        nm["allowedTools"] = tr if isinstance(tr, list) else str(tr).split()
        alt_md = render_frontmatter(nm, skill.body).encode("utf-8")
        notes.append("Translated allowed-tools -> Qwen allowedTools; verify tool names")
    elif skill.source_profile == "qwen-code" and tpp.profile != "qwen-code" and "allowedTools" in skill.meta:
        return act("skills", skill.name, "deferred", dst_dir, reason="qwen_tool_restrictions_not_verified")
    elif tpp.profile == "antigravity":
        alt_md, notes = _synthesize_skill_frontmatter(skill)

    return _write_skill_to_directory(
        skill, dst_dir, sroot, alt_md=alt_md, notes=notes, auth_src=auth_src,
        allow_git_tracked_secrets=allow_git_tracked_secrets, backups=backups,
        warnings=warnings, dry_run=dry_run, redact_secrets=redact_secrets,
    )


_ENV_VAR_NAME_FIELDS = frozenset({"api_key_env", "bearer_token_env_var", "env_vars", "env_http_headers"})
_ENV_VAR_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _is_env_var_name_ref(key: str, val: Any) -> bool:
    kl = key.lower()
    if kl == "api_key_format":
        return isinstance(val, str) and "{token}" in val and not SECRET_VALUE_RE.search(val)
    if kl == "api_key_header":
        return isinstance(val, str) and bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", val))
    if kl not in _ENV_VAR_NAME_FIELDS:
        return False
    if isinstance(val, str):
        return bool(_ENV_VAR_IDENT_RE.fullmatch(val))
    if isinstance(val, list):
        return all(isinstance(x, str) and bool(_ENV_VAR_IDENT_RE.fullmatch(x)) for x in val)
    if isinstance(val, dict):
        return all(isinstance(x, str) and bool(_ENV_VAR_IDENT_RE.fullmatch(x)) for x in val.values())
    return False


def _document_has_secrets(doc: Any) -> bool:
    if isinstance(doc, dict):
        for k, v in doc.items():
            ks = str(k)
            if _is_env_var_name_ref(ks, v):
                continue
            if isinstance(v, (dict, list)):
                if _document_has_secrets(v):
                    return True
            else:
                if (SENSITIVE_KEY_RE.search(ks) and not _looks_like_placeholder(v)) or _document_has_secrets(v):
                    return True
        return False
    if isinstance(doc, list):
        return any(_document_has_secrets(v) for v in doc)
    return bool(
        isinstance(doc, str)
        and doc.strip()
        and ((SECRET_VALUE_RE.search(doc) and not _looks_like_placeholder(doc)) or bool(inspect_url_secrets(doc)[1]))
    )


SCRIPT_SECRET_ASSIGN_RE = re.compile(
    r"(?im)^([ \t]*(?:export[ \t]+)?([A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*[\"\x27]?)([^\"\x27\s#;]+)"
)
ANTIGRAVITY_MANIFEST_NAMES = frozenset({"skills.json", "rules.json", "agents.json", "plugins.json"})
CLAUDE_PLUGIN_REGISTRY_NAMES = frozenset({"installed_plugins.json", "known_marketplaces.json"})
CLAUDE_SETTINGS_NAMES = frozenset({"settings.json", "settings.local.json"})
USER_ONLY_DOC_SUBKINDS = frozenset({
    "antigravity_plugins_registry",
    "antigravity_config_settings",
    "antigravity_cli_settings",
    "antigravity_cli_keybindings",
    "claude_plugin_registry",
})
USER_ONLY_DOC_CATEGORIES = frozenset({"scripts", "sidecars"})
SUBKIND_OWNER_PROFILE: dict[str, str] = {
    "plugin_file": "antigravity",
    "antigravity_plugins_registry": "antigravity",
    "antigravity_config_settings": "antigravity",
    "antigravity_cli_settings": "antigravity",
    "antigravity_cli_keybindings": "antigravity",
    "claude_plugin_registry": "claude-code",
    "claude_settings": "claude-code",
    "claude_local_hooks_json": "claude-code",
    "claude_project_memory": "claude-code",
    "codex_toml_settings": "codex",
    "codex_policy_rule": "codex",
}


def _document_text_has_secrets(text: str) -> bool:
    if INLINE_SECRET_RE.search(text) or BEARER_LITERAL_RE.search(text):
        return True
    for line in text.splitlines():
        if (m := HEADER_LITERAL_RE.match(line)) is not None and m.group(1).lower() in HEADER_SECRET_KEYS and not _looks_like_placeholder(m.group(2)):
            return True
        if (sm := SCRIPT_SECRET_ASSIGN_RE.match(line)) is not None:
            key, val = sm.group(2), sm.group(3)
            rest = line[sm.end(1):].rstrip()
            if SENSITIVE_KEY_RE.search(key) and not _looks_like_placeholder(val) and not PY_ENV_LOOKUP_RE.fullmatch(rest):
                return True
    return False


def _redact_document_text(text: str) -> str:
    out = BEARER_LITERAL_RE.sub("Bearer " + D + "{REDACTED_SECRET}", INLINE_SECRET_RE.sub(D + "{REDACTED_SECRET}", text))

    def _header(m: re.Match[str]) -> str:
        start = m.end(1)
        end = m.string.find("\n", start)
        rest = m.string[start:(None if end < 0 else end)].rstrip()
        unq_rest = rest[1:-1] if len(rest) >= 2 and rest[0] == rest[-1] and rest[0] in ('"', "'") else rest
        if _looks_like_placeholder(unq_rest) or PY_ENV_LOOKUP_RE.fullmatch(rest):
            return m.group(0)
        return m.group(1) + D + "{REDACTED_SECRET}"

    out = re.sub(
        r"(?im)^([ \t]*[\"\x27]?(?:authorization|proxy-authorization|x-api-key|api[-_]?key|"
        r"access[-_]?token|auth[-_]?token|token|secret|password|credential|cookie)"
        r"[\"\x27]?[ \t]*[:=][ \t]*[\"\x27]?)([^\"\x27\s,;]+)",
        _header, out,
    )

    def _script_assign(m: re.Match[str]) -> str:
        key, val = m.group(2), m.group(3)
        start = m.end(1)
        end = m.string.find("\n", start)
        rest = m.string[start:(None if end < 0 else end)].rstrip()
        if not SENSITIVE_KEY_RE.search(key) or _looks_like_placeholder(val) or PY_ENV_LOOKUP_RE.fullmatch(rest):
            return m.group(0)
        return m.group(1) + D + "{REDACTED_SECRET}"

    return SCRIPT_SECRET_ASSIGN_RE.sub(_script_assign, out)


def _strip_import_settings_keys(
    mapping: dict[str, Any],
    strip_keys: frozenset[str],
    *,
    item_name: str,
    warnings: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[str]]:
    stripped = sorted(k for k in mapping if k in strip_keys)
    cleaned = {k: v for k, v in mapping.items() if k not in strip_keys}
    if stripped:
        warnings.append({
            "code": "stripped_non_portable_settings_on_import",
            "item": item_name,
            "keys": stripped,
        })
    return cleaned, stripped


def _load_claude_settings_payload(
    raw_bytes: bytes,
    *,
    redact_secrets: bool,
    item_name: str = "settings.json",
    warnings: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any] | None, bool, bool]:
    parsed = load_jsonc(raw_bytes.decode("utf-8"))
    if not isinstance(parsed, dict):
        return None, False, False
    warn_list = warnings if warnings is not None else []
    cleaned, stripped = _strip_import_settings_keys(
        parsed,
        CLAUDE_STRIP_SETTINGS_KEYS | IMPORT_NON_PORTABLE_SETTINGS_KEYS,
        item_name=item_name,
        warnings=warn_list,
    )
    if not cleaned:
        return None, False, bool(stripped)
    if redact_secrets and isinstance(cleaned.get("env"), dict):
        cleaned = {**cleaned, "env": _scan_and_redact_dict_secrets(cleaned["env"], prefix="env", redact=True)[0]}
    _, sec_found = _scan_and_redact_dict_secrets(cleaned.get("env", {}), prefix="env", redact=False)
    return cleaned, bool(sec_found) or _document_has_secrets(cleaned), bool(stripped)


def _load_codex_settings_payload(
    raw_bytes: bytes,
    *,
    redact_secrets: bool,
    item_name: str = "config.toml",
    warnings: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], bool, bool]:
    parsed = tomllib.loads(raw_bytes.decode("utf-8"))
    warn_list = warnings if warnings is not None else []
    cleaned, stripped = _strip_import_settings_keys(
        parsed,
        CODEX_STRIP_SETTINGS_KEYS | IMPORT_NON_PORTABLE_SETTINGS_KEYS,
        item_name=item_name,
        warnings=warn_list,
    )
    if redact_secrets:
        cleaned, _ = _scan_and_redact_dict_secrets(cleaned, redact=True)
    _, sec_found = _scan_and_redact_dict_secrets(cleaned, redact=False)
    return cleaned, bool(sec_found) or _document_has_secrets(cleaned), bool(stripped)


def _compare_existing_mcp_server(srv: NormalizedMcp, existing_map: dict[str, NormalizedMcp], dst_path: Path, *, redact_secrets: bool) -> dict[str, Any] | None:
    if srv.name not in existing_map:
        return None
    hs, sl = srv.secret_summary()
    same = existing_map[srv.name].comparison_signature() == srv.comparison_signature(redact_secrets=redact_secrets)
    return act("mcp", srv.name, "noop" if same else "conflict", dst_path, reason=None if same else "existing_target_server_differs", has_secrets=hs and (not redact_secrets if same else True), secrets=sl)


def _apply_mcp_servers_toml(
    incoming: list[NormalizedMcp], *, dst_path: Path, dst_key_path: str,
    dst_style: str = "codex_toml",
    redact_secrets: bool, allow_git_tracked_secrets: bool, auth_root: Path | None,
    backups: BackupManager, warnings: list[dict[str, Any]], dry_run: bool,
) -> list[dict[str, Any]]:
    with _locked_target_file(dst_path, dry_run=dry_run):
        if not split_key_path(dst_key_path):
            raise SafetyRefusalError("invalid_mcp_key_path", "TOML MCP destination must name a table")
        ex_text = dst_path.read_text(encoding="utf-8") if dst_path.exists() else ""
        ex_doc = tomllib.loads(ex_text) if ex_text.strip() else {}
        cur_node: Any = ex_doc
        for part in split_key_path(dst_key_path or "mcp_servers"):
            if isinstance(cur_node, dict) and part in cur_node:
                cur_node = cur_node[part]
            else:
                cur_node = None
                break
        if (dst_style == "vibe_toml" and isinstance(cur_node, dict)) or (dst_style != "vibe_toml" and isinstance(cur_node, list)):
            return [act("mcp", srv.name, "conflict", dst_path, reason="incompatible_toml_mcp_layout") for srv in incoming]
        existing_map = _extract_toml_mcp_entries(ex_doc, dst_key_path or "mcp_servers")
        any_sec = any(es.secret_summary()[0] for es in existing_map.values()) or _document_has_secrets(ex_doc)
        results, blocks = [], []
        for srv in incoming:
            if existing_res := _compare_existing_mcp_server(srv, existing_map, dst_path, redact_secrets=redact_secrets):
                results.append(existing_res)
                continue
            hs, sl = srv.secret_summary()
            if dst_style == "vibe_toml":
                blk, notes, lit_out = render_vibe_toml_server_block(srv, redact_secrets=redact_secrets, key_path=dst_key_path)
            else:
                blk, notes, lit_out = render_codex_toml_server_block(srv, redact_secrets=redact_secrets, key_path=dst_key_path)
            if blk is None:
                results.append(act("mcp", srv.name, "deferred", dst_path, reason="; ".join(notes) or f"unrepresentable_in_{dst_style}", has_secrets=hs, secrets=sl))
                continue
            blocks.append(blk)
            any_sec = any_sec or lit_out
            results.append(act("mcp", srv.name, "migrated", dst_path, has_secrets=lit_out, secrets=sl, note="; ".join(notes) if notes else None))
        if blocks:
            sep = "" if not ex_text else _double_newline_sep(ex_text)
            final_toml = ex_text + sep + "\n".join(b.rstrip("\n") + "\n" for b in blocks)
            tomllib.loads(final_toml)
            write_managed_file(dst_path, final_toml.encode("utf-8"), has_secrets=any_sec, allow_git_tracked_secrets=allow_git_tracked_secrets, auth_root=auth_root, backups=backups, warnings=warnings, dry_run=dry_run)
        elif any(r["outcome"] == "noop" for r in results):
            _ensure_private_if_needed(dst_path, has_secrets=any_sec, dry_run=dry_run)
        return results


def _apply_mcp_servers_json(
    incoming: list[NormalizedMcp], *, dst_path: Path, dst_key_path: str,
    dst_style: str, redact_secrets: bool, allow_git_tracked_secrets: bool, auth_root: Path | None,
    backups: BackupManager, warnings: list[dict[str, Any]], dry_run: bool, preserve_target_shapes: bool = False,
) -> list[dict[str, Any]]:
    with _locked_target_file(dst_path, dry_run=dry_run):
        doc = load_jsonc(dst_path.read_text(encoding="utf-8")) if dst_path.is_file() else {}
        if not isinstance(doc, dict):
            if preserve_target_shapes:
                return [act("mcp", srv.name, "conflict", dst_path, reason="target_json_root_not_object") for srv in incoming]
            doc = {}
        eff_kp = "mcp.servers" if (dst_style == "opencode" and dst_key_path == "mcp" and isinstance(doc.get("mcp"), dict) and isinstance(doc["mcp"].get("servers"), dict)) else dst_key_path
        parts = split_key_path(eff_kp)
        if preserve_target_shapes:
            target = doc
            for part in parts:
                if part not in target:
                    target = {}
                    break
                target = target[part]
                if not isinstance(target, dict):
                    return [act("mcp", srv.name, "conflict", dst_path, reason="target_mcp_key_path_not_object") for srv in incoming]
            container = dict(target)
        else:
            container = dict(get_nested_dict(doc, parts))
        # Compare against the same locked snapshot that is about to be written.
        existing_map = {name: normalize_mcp_entry(name, value, dst_style)
                        for name, value in container.items() if isinstance(value, dict)}
        any_sec = any(srv.secret_summary()[0] for srv in existing_map.values())
        results: list[dict[str, Any]] = []
        changed = False
        for srv in incoming:
            if preserve_target_shapes and srv.name in container and not isinstance(container[srv.name], dict):
                results.append(act("mcp", srv.name, "conflict", dst_path, reason="existing_target_server_not_object"))
                continue
            if existing_res := _compare_existing_mcp_server(srv, existing_map, dst_path, redact_secrets=redact_secrets):
                results.append(existing_res)
                continue
            hs, sl = srv.secret_summary()
            try:
                ed, notes = serialize_mcp_for_json_style(srv, dst_style, redact_secrets=redact_secrets)
            except UnrepresentableMcpServer as exc:
                results.append(act("mcp", srv.name, "deferred", dst_path, reason=str(exc), has_secrets=hs, secrets=sl))
                continue
            container[srv.name] = ed
            changed = True
            wrote_s = hs and not redact_secrets
            any_sec = any_sec or wrote_s
            results.append(act("mcp", srv.name, "migrated", dst_path, has_secrets=wrote_s, secrets=sl, note="; ".join(notes) if notes else None))
        any_sec = any_sec or _document_has_secrets(doc)
        if changed:
            set_nested_dict(doc, parts, container)
            serialized = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
            json.loads(serialized)
            write_managed_file(dst_path, serialized.encode("utf-8"), has_secrets=any_sec, allow_git_tracked_secrets=allow_git_tracked_secrets, auth_root=auth_root, backups=backups, warnings=warnings, dry_run=dry_run)
        elif any(r["outcome"] == "noop" for r in results):
            _ensure_private_if_needed(dst_path, has_secrets=any_sec, dry_run=dry_run)
        return results


def apply_mcp_servers_to_file(
    servers: list[NormalizedMcp], *, dst_path: Path, dst_key_path: str, dst_style: str, dst_fmt: str,
    redact_secrets: bool, allow_git_tracked_secrets: bool, claude_local_fallback_file: Path | None,
    workspace: Path, auth_root: Path | None = None, backups: BackupManager, warnings: list[dict[str, Any]], dry_run: bool,
    preserve_json_target_shapes: bool = False,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    if not servers:
        return results
    if auth_root is not None:
        validate_contained(dst_path, auth_root, "target_mcp")

    by_name: dict[str, list[NormalizedMcp]] = {}
    for s in servers:
        by_name.setdefault(s.name, []).append(s)
    incoming: list[NormalizedMcp] = []
    for name, cands in by_name.items():
        sig0 = cands[0].comparison_signature(redact_secrets=redact_secrets)
        if all(c.comparison_signature(redact_secrets=redact_secrets) == sig0 for c in cands[1:]):
            if reason := cands[0].deferred_reason():
                results.append(act("mcp", name, "deferred", dst_path, reason=reason))
            else:
                incoming.append(cands[0])
        else:
            hs, sl = cands[0].secret_summary()
            results.append(act("mcp", name, "conflict", dst_path, reason="conflicting_definitions_across_sources", has_secrets=hs, secrets=sl))
    if not incoming:
        return results

    if dst_style == "claude-code" and claude_local_fallback_file and not redact_secrets and not allow_git_tracked_secrets and git_path_status(dst_path) == "tracked":
        if sec_srvs := [s for s in incoming if s.secret_summary()[0]]:
            ptr = f"/projects/{str(workspace.resolve()).replace('~', '~0').replace('/', '~1')}/mcpServers"
            msg = f"Target '{dst_path.name}' is Git-tracked; routed {len(sec_srvs)} secret-bearing MCP server(s) to untracked '{claude_local_fallback_file.name}' (projects[workspace].mcpServers)."
            warnings.append({"code": "routed_git_tracked_secret_mcp", "from": str(dst_path), "to": str(claude_local_fallback_file), "message": msg})
            warn_err(msg)
            routed = apply_mcp_servers_to_file(
                sec_srvs, dst_path=claude_local_fallback_file, dst_key_path=ptr, dst_style="claude-code", dst_fmt="json",
                redact_secrets=redact_secrets, allow_git_tracked_secrets=False, claude_local_fallback_file=None,
                workspace=workspace, auth_root=claude_local_fallback_file.parent, backups=backups, warnings=warnings, dry_run=dry_run,
            )
            for r in routed:
                r["routed_from_git_tracked"] = str(dst_path)
            results.extend(routed)
            if not (incoming := [s for s in incoming if not s.secret_summary()[0]]):
                return results

    afmt = ("toml" if dst_path.suffix.lower() == ".toml" else "json") if dst_fmt == "auto" else dst_fmt
    common_kw = dict(dst_path=dst_path, dst_key_path=dst_key_path, redact_secrets=redact_secrets, allow_git_tracked_secrets=allow_git_tracked_secrets, auth_root=auth_root, backups=backups, warnings=warnings, dry_run=dry_run)
    results.extend(_apply_mcp_servers_toml(incoming, dst_style=dst_style, **common_kw) if afmt == "toml" else
                   _apply_mcp_servers_json(incoming, dst_style=dst_style,
                                           preserve_target_shapes=preserve_json_target_shapes, **common_kw))
    return results


def checked_doc_name(value: str) -> str:
    if not isinstance(value, str) or not value or PureWindowsPath(value).anchor or any(part in {"", ".", ".."} for part in value.split("/")) or "\\" in value or ":" in value:
        raise SafetyRefusalError("invalid_document_path", "Expected a portable relative document path")
    return value


ANTIGRAVITY_BUILTIN_AGENTS = frozenset({"self", "browser", "research", "image-generator"})
CLAUDE_TO_ANTIGRAVITY_TOOLS: dict[str, list[str]] = {
    "Read": ["read_file"], "Glob": ["read_file"], "Grep": ["read_file"],
    "Edit": ["edit_file"], "MultiEdit": ["edit_file"], "Write": ["write_file"],
    "Bash": ["run_command", "manage_task"], "WebSearch": ["search_web"], "WebFetch": ["search_web"],
}
ANTIGRAVITY_TO_CLAUDE_TOOLS: dict[str, list[str]] = {
    "read_file": ["Read"], "view_file": ["Read"], "grep_search": ["Grep"], "find_by_name": ["Glob"],
    "edit_file": ["Edit"], "replace_file_content": ["Edit"], "multi_replace_file_content": ["Edit"],
    "write_file": ["Write"], "write_to_file": ["Write"], "run_command": ["Bash"],
    "search_web": ["WebSearch"], "read_url_content": ["WebFetch"],
}
AGENT_UNREPRESENTABLE_KEYS = frozenset({
    "isolation", "permissionMode", "context", "disallowedTools", "maxTurns",
    "hooks", "mcpServers", "skills", "commandExecutionPolicy", "toolsSettings",
})


def _first_summary_line(body: str, fallback: str) -> str:
    cand = next((ln.strip() for ln in body.splitlines() if ln.strip() and not ln.strip().startswith("#")), "")
    if not cand:
        cand = next((ln.lstrip("# ").strip() for ln in body.splitlines() if ln.strip()), "")
    return cand[:160].strip() if cand else fallback


def _map_agent_tools(src_tools: list[str], mapping: dict[str, list[str]]) -> tuple[list[str], list[str]]:
    mapped, unmapped = [], []
    for tool in src_tools:
        if tool in mapping:
            mapped.extend(t for t in mapping[tool] if t not in mapped)
        else:
            unmapped.append(tool)
    return mapped, unmapped


def _translate_agent_markdown(doc_text: str, item_name: str, src_profile: str, dst_profile: str) -> tuple[str, list[str], list[str]]:
    meta, body = parse_frontmatter(doc_text)
    notes: list[str] = []
    lossy = [f"unrepresentable_agent_key:{k}" for k in sorted(AGENT_UNREPRESENTABLE_KEYS) if k in meta]
    stem = Path(item_name).parent.name if (Path(item_name).name == "agent.md" and "/" in item_name) else Path(item_name).stem
    name = str(meta.get("name") or stem).strip() or slugify(stem)
    desc = str(meta.get("description") or "").strip() or _first_summary_line(body, f"Subagent {name}")
    raw_tools = meta.get("tools")
    src_tools = (
        [str(x).strip() for x in raw_tools if str(x).strip()] if isinstance(raw_tools, list)
        else ([x.strip() for x in re.split(r"[,\s]+", raw_tools.strip()) if x.strip()] if isinstance(raw_tools, str) and raw_tools.strip() else [])
    )
    model = str(meta.get("model") or "").strip().lower()

    if dst_profile == "antigravity":
        if name in ANTIGRAVITY_BUILTIN_AGENTS:
            name = f"{src_profile.split('-')[0]}-{name}"
            notes.append(f"Prefixed agent name '{name}' to avoid Antigravity built-in collision")
        out_meta: dict[str, Any] = {"name": name, "description": desc, "subagent": True, "mainAgent": False}
        if src_profile == "claude-code":
            if not src_tools:
                out_meta["tools"] = ["read_file", "edit_file", "write_file", "run_command", "manage_task", "search_web"]
            else:
                mapped, unmapped = _map_agent_tools(src_tools, CLAUDE_TO_ANTIGRAVITY_TOOLS)
                out_meta["tools"] = mapped or ["read_file"]
                if unmapped:
                    lossy.append(f"unmapped_tools:{','.join(unmapped)}")
            if "haiku" in model or "opus" in model:
                out_meta["model"] = "flash" if "haiku" in model else "pro"
            if meta.get("color"):
                notes.append("Dropped Claude-specific color field")
        elif src_tools:
            out_meta["tools"] = src_tools
        return render_frontmatter(out_meta, body), notes, lossy

    out_meta = {"name": name, "description": desc}
    if dst_profile == "claude-code":
        if src_profile == "antigravity" and src_tools:
            mapped_c, unmapped_c = _map_agent_tools(src_tools, ANTIGRAVITY_TO_CLAUDE_TOOLS)
            if mapped_c:
                out_meta["tools"] = mapped_c
            if unmapped_c:
                lossy.append(f"unmapped_tools:{','.join(unmapped_c)}")
        elif src_tools:
            out_meta["tools"] = src_tools
        if model in ("flash", "pro"):
            out_meta["model"] = "haiku" if model == "flash" else "opus"
    elif meta.get("tools"):
        notes.append("Preserved agent prompt; verify tool names for target harness")
    return render_frontmatter(out_meta, body), notes, lossy


def _settings_merge_result(
    cat: str, item_id: str, dst: Path, *, has_secrets: bool,
    conflicts: list[str], reason_prefix: str, dry_run: bool,
) -> dict[str, Any]:
    if conflicts:
        return act(
            cat, item_id, "conflict", dst, has_secrets=has_secrets,
            reason=f"{reason_prefix}: {', '.join(conflicts)}",
            note="Would add nonconflicting settings" if dry_run else "Added nonconflicting settings",
        )
    return act(cat, item_id, "migrated", dst, has_secrets=has_secrets)


def _merge_json_settings_file(
    dst_path: Path, incoming: dict[str, Any], *, container_key: str | None = None,
    cat: str, item_id: str, has_secrets: bool, auth_root: Path, ctx: _WriteCtx, replace_container: bool = False,
) -> dict[str, Any]:
    validate_contained(dst_path, auth_root, f"{cat}:{dst_path.name}")
    with _locked_target_file(dst_path, dry_run=ctx.dry_run):
        # Preserve the on-disk shape. A JSON array, scalar, or explicit null
        # is existing data, not an empty object to replace during restore.
        doc = load_jsonc(dst_path.read_text(encoding="utf-8")) if dst_path.is_file() else {}
        if not isinstance(doc, dict):
            return act(cat, item_id, "conflict", dst_path, reason="target_json_root_not_object", has_secrets=has_secrets)
        if container_key is not None and container_key in doc and not isinstance(doc[container_key], dict):
            return act(cat, item_id, "conflict", dst_path, reason=f"existing_{container_key}_not_object", has_secrets=has_secrets)
        doc_sec = has_secrets or _document_has_secrets(doc)
        conflicts: list[str] = []
        if replace_container:
            existing_val = doc if container_key is None else doc.get(container_key)
            if existing_val == incoming:
                _ensure_private_if_needed(dst_path, has_secrets=doc_sec, dry_run=ctx.dry_run)
                return act(cat, item_id, "noop", dst_path, has_secrets=has_secrets)
            if (doc if container_key is None else existing_val is not None):
                reason = "existing_target_settings_differ" if container_key is None else f"existing_{container_key}_differs"
                return act(cat, item_id, "conflict", dst_path, reason=reason, has_secrets=has_secrets)
            if container_key is None:
                doc = dict(incoming)
            else:
                doc[container_key] = incoming
        else:
            target = doc if container_key is None else dict(doc.get(container_key, {}))
            changed = False
            for k, v in incoming.items():
                if k not in target:
                    target[k], changed = v, True
                elif target[k] == v:
                    continue
                elif isinstance(target[k], dict) and isinstance(v, dict):
                    sub, sub_changed = dict(target[k]), False
                    for sk, sv in v.items():
                        if sk not in sub:
                            sub[sk], sub_changed = sv, True
                        elif sub[sk] != sv:
                            conflicts.append(f"{k}.{sk}")
                    if sub_changed:
                        target[k], changed = sub, True
                else:
                    conflicts.append(k)
            if not changed:
                if conflicts:
                    return act(cat, item_id, "conflict", dst_path, reason=f"conflicting_keys: {', '.join(conflicts)}", has_secrets=has_secrets)
                _ensure_private_if_needed(dst_path, has_secrets=doc_sec, dry_run=ctx.dry_run)
                return act(cat, item_id, "noop", dst_path, has_secrets=has_secrets)
            if container_key is None:
                doc = target
            else:
                doc[container_key] = target
        serialized = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
        json.loads(serialized)
        any_sec = has_secrets or _document_has_secrets(doc)
        write_managed_file(dst_path, serialized.encode("utf-8"), has_secrets=any_sec, allow_git_tracked_secrets=ctx.allow_git_tracked_secrets, auth_root=auth_root, backups=ctx.backups, warnings=ctx.warnings, dry_run=ctx.dry_run)
        return _settings_merge_result(
            cat, item_id, dst_path, has_secrets=any_sec, conflicts=conflicts,
            reason_prefix="conflicting_keys", dry_run=ctx.dry_run,
        )


def _insert_toml_scalars_and_tables(ex_text: str, scalar_lines: list[str], table_blocks: list[str]) -> str:
    if not ex_text.strip():
        parts = [p for p in ("\n".join(scalar_lines), "\n".join(b.rstrip("\n") for b in table_blocks)) if p]
        return ("\n\n".join(parts) + "\n") if parts else ""
    out_text = ex_text
    if scalar_lines:
        # TOML has no header for returning to the root. Prepending is always
        # root-scoped and leaves comments, multiline values and tables intact.
        out_text = "\n".join(scalar_lines) + "\n\n" + out_text
    if table_blocks:
        out_text = out_text + _double_newline_sep(out_text) + "\n".join(b.rstrip("\n") + "\n" for b in table_blocks)
    return out_text


def _merge_toml_settings_file(
    dst_path: Path, incoming: dict[str, Any], *, cat: str, item_id: str, has_secrets: bool, auth_root: Path, ctx: _WriteCtx,
) -> dict[str, Any]:
    validate_contained(dst_path, auth_root, f"{cat}:{dst_path.name}")
    with _locked_target_file(dst_path, dry_run=ctx.dry_run):
        ex_text = dst_path.read_text(encoding="utf-8") if dst_path.exists() else ""
        ex_doc = tomllib.loads(ex_text) if ex_text.strip() else {}
        scalar_lines, table_blocks, conflicts = [], [], []
        for k, v in incoming.items():
            if v is None:
                continue
            if k in ex_doc:
                if ex_doc[k] != v:
                    conflicts.append(k)
                continue
            if isinstance(v, dict) or (isinstance(v, list) and v and all(isinstance(x, dict) for x in v)):
                if blk := render_toml_document({k: v}).strip():
                    table_blocks.append(blk)
            else:
                scalar_lines.append(f"{toml_key(k)} = {_toml_inline_value(v)}")
        if not scalar_lines and not table_blocks:
            if conflicts:
                return act(cat, item_id, "conflict", dst_path, reason=f"conflicting_toml_keys: {', '.join(conflicts)}", has_secrets=has_secrets)
            _ensure_private_if_needed(dst_path, has_secrets=(has_secrets or _document_has_secrets(ex_doc)), dry_run=ctx.dry_run)
            return act(cat, item_id, "noop", dst_path, has_secrets=has_secrets)
        final_toml = _insert_toml_scalars_and_tables(ex_text, scalar_lines, table_blocks)
        any_sec = has_secrets or _document_has_secrets(tomllib.loads(final_toml))
        write_managed_file(dst_path, final_toml.encode("utf-8"), has_secrets=any_sec, allow_git_tracked_secrets=ctx.allow_git_tracked_secrets, auth_root=auth_root, backups=ctx.backups, warnings=ctx.warnings, dry_run=ctx.dry_run)
        return _settings_merge_result(
            cat, item_id, dst_path, has_secrets=any_sec, conflicts=conflicts,
            reason_prefix="conflicting_toml_keys", dry_run=ctx.dry_run,
        )


def _apply_plugin_or_settings_item(
    item: DiscoveredDocItem, name: str, tpp: ProfilePaths, *, is_p: bool, workspace: Path, eff_home: Path,
    target_root: Callable[[Path], Path], redact_secrets: bool, activate_hooks: bool, ctx: _WriteCtx,
) -> dict[str, Any] | None:
    if item.subkind in USER_ONLY_DOC_SUBKINDS and is_p:
        return act(item.category, item.name, "deferred", reason="user_scope_item_disallowed_in_project_scope")
    if (owner := SUBKIND_OWNER_PROFILE.get(item.subkind)) is not None and (tpp.profile != owner or item.source_profile != owner):
        return act(item.category, item.name, "deferred", reason=f"subkind_profile_mismatch ({item.subkind} requires {owner})")
    if item.category == "plugins":
        if tpp.profile != item.source_profile:
            return act("plugins", item.name, "deferred", reason=f"cross_profile_plugin_requires_manual_or_unpack ({item.source_profile} -> {tpp.profile})")
        if item.subkind == "plugin_file":
            dst = ((workspace / ".agents/plugins") if is_p else (eff_home / ".gemini/config/plugins")) / name
            if name.lower().endswith((".json", ".jsonc")):
                _, raw_sec = _prepare_json_or_resource_bytes(item.content, False)
                data, has_sec = _prepare_json_or_resource_bytes(item.content, redact_secrets)
            else:
                data, raw_sec, has_sec = _prepare_resource_bytes(item.content, redact_secrets)
            priv_mode = raw_sec or has_sec
            rel_parts = [p.lower() for p in Path(name).parts]
            is_plugin_hook = (Path(name).name.lower() == "hooks.json") or ("hooks" in rel_parts[:-1])
            if is_plugin_hook and not activate_hooks:
                return _handoff(
                    "plugins", item.name, src_profile=item.source_profile, dst_profile=tpp.profile,
                    src_path=item.path, intended_target=dst,
                    reason="plugin_hook_requires_explicit_activation",
                    guidance="Review plugin lifecycle hooks and pass --activate-hooks explicitly to install them.",
                    has_secrets=has_sec,
                )
            return _write_or_compare_target_bytes("plugins", item.name, dst, data, auth_root=target_root(dst), ctx=ctx, src_path=item.path, has_secrets=has_sec, private_mode=priv_mode, report_has_secrets=True, executable=item.executable, check_exec_mode=True, conflict_reason="existing_target_plugin_file_differs")
        if item.subkind == "antigravity_plugins_registry":
            if not isinstance(pmap := _load_json_dict(item.content).get("plugins"), dict):
                return act("plugins", item.name, "deferred", reason="invalid_antigravity_plugins_registry")
            pmap = _strip_secret_keys_from_dict(pmap)
            if redact_secrets:
                pmap, _ = _scan_and_redact_dict_secrets(pmap, prefix="plugins", redact=True)
            _, sec_found = _scan_and_redact_dict_secrets(pmap, prefix="plugins", redact=False)
            has_sec = bool(sec_found) or _document_has_secrets(pmap)
            dst = eff_home / ".gemini/config/config.json"
            return _merge_json_settings_file(dst, pmap, container_key="plugins", cat="plugins", item_id=item.name, has_secrets=has_sec, auth_root=target_root(dst), ctx=ctx)
        if item.subkind == "claude_plugin_registry":
            if item.name not in CLAUDE_PLUGIN_REGISTRY_NAMES:
                return act("plugins", item.name, "deferred", reason="untrusted_claude_plugin_registry_filename")
            _, raw_sec = _prepare_json_or_resource_bytes(item.content, False)
            data, has_sec = _prepare_json_or_resource_bytes(item.content, redact_secrets)
            dst = (tpp.user_product_root or (eff_home / ".claude")) / "plugins" / item.name
            return _write_or_compare_target_bytes("plugins", item.name, dst, data, auth_root=target_root(dst), ctx=ctx, src_path=item.path, has_secrets=has_sec, private_mode=(raw_sec or has_sec), report_has_secrets=True)
        return None

    if item.category == "settings":
        if tpp.profile != item.source_profile:
            return act("settings", item.name, "deferred", reason=f"cross_profile_settings_not_portable ({item.source_profile} -> {tpp.profile})")
        if item.subkind == "antigravity_config_settings":
            if not isinstance(us := _load_json_dict(item.content).get("userSettings"), dict):
                return act("settings", item.name, "deferred", reason="invalid_antigravity_user_settings")
            us, stripped = _strip_import_settings_keys(
                us,
                ANTIGRAVITY_STRIP_USER_SETTINGS | IMPORT_NON_PORTABLE_SETTINGS_KEYS,
                item_name=item.name,
                warnings=ctx.warnings,
            )
            if not us and stripped:
                return act("settings", item.name, "deferred", reason="only_non_portable_settings_stripped")
            if redact_secrets:
                us, _ = _scan_and_redact_dict_secrets(us, prefix="userSettings", redact=True)
            _, sec_found = _scan_and_redact_dict_secrets(us, prefix="userSettings", redact=False)
            dst = eff_home / ".gemini/config/config.json"
            return _merge_json_settings_file(dst, us, container_key="userSettings", cat="settings", item_id=item.name, has_secrets=bool(sec_found) or _document_has_secrets(us), auth_root=target_root(dst), ctx=ctx)
        if item.subkind in ("antigravity_cli_settings", "antigravity_cli_keybindings"):
            fname = "settings.json" if item.subkind == "antigravity_cli_settings" else "keybindings.json"
            dst = eff_home / ".gemini/antigravity-cli" / fname
            inc = load_jsonc(item.content.decode("utf-8"))
            if isinstance(inc, dict) and item.subkind == "antigravity_cli_settings":
                inc, stripped = _strip_import_settings_keys(
                    inc,
                    ANTIGRAVITY_STRIP_CLI_SETTINGS | IMPORT_NON_PORTABLE_SETTINGS_KEYS,
                    item_name=item.name,
                    warnings=ctx.warnings,
                )
                if not inc and stripped:
                    return act("settings", item.name, "deferred", reason="only_non_portable_settings_stripped")
                if redact_secrets:
                    inc, _ = _scan_and_redact_dict_secrets(inc, redact=True)
                _, sec_found = _scan_and_redact_dict_secrets(inc, redact=False)
                return _merge_json_settings_file(dst, inc, container_key=None, cat="settings", item_id=item.name, has_secrets=bool(sec_found) or _document_has_secrets(inc), auth_root=target_root(dst), ctx=ctx)
            root = target_root(dst)
            validate_contained(dst, root, f"antigravity_cli:{fname}")
            data, _, has_sec = _prepare_resource_bytes(item.content, redact_secrets)
            return _write_or_compare_target_bytes("settings", item.name, dst, data, auth_root=root, ctx=ctx, has_secrets=has_sec)
        if item.subkind == "claude_settings":
            if item.name not in CLAUDE_SETTINGS_NAMES:
                return act("settings", item.name, "deferred", reason="untrusted_claude_settings_filename")
            inc, has_sec, stripped_any = _load_claude_settings_payload(
                item.content, redact_secrets=redact_secrets, item_name=item.name, warnings=ctx.warnings,
            )
            if inc is None:
                reason = "only_non_portable_settings_stripped" if stripped_any else "invalid_claude_settings"
                return act("settings", item.name, "deferred", reason=reason)
            dst = (workspace / ".claude" / item.name) if is_p else ((tpp.user_product_root or (eff_home / ".claude")) / item.name)
            return _merge_json_settings_file(dst, inc, container_key=None, cat="settings", item_id=item.name, has_secrets=has_sec, auth_root=target_root(dst), ctx=ctx)
        if item.subkind == "codex_toml_settings":
            inc, has_sec, _ = _load_codex_settings_payload(
                item.content, redact_secrets=redact_secrets, item_name=item.name, warnings=ctx.warnings,
            )
            if not inc:
                return act("settings", item.name, "deferred", reason="only_non_portable_settings_stripped")
            dst = tpp.proj_mcp if is_p else tpp.user_mcp
            assert dst is not None
            return _merge_toml_settings_file(dst, inc, cat="settings", item_id=item.name, has_secrets=has_sec, auth_root=target_root(dst), ctx=ctx)
    return None


def _apply_hook_doc_item(
    item: DiscoveredDocItem, name: str, doc_text: str, doc_content: bytes, doc_has_secrets: bool, tpp: ProfilePaths, *,
    is_p: bool, workspace: Path, eff_home: Path, target_root: Callable[[Path], Path], activate_hooks: bool, ctx: _WriteCtx,
) -> dict[str, Any]:
    tp = tpp.profile
    if item.subkind == "codex_policy_rule":
        if activate_hooks and tp == "codex" and item.source_profile == "codex":
            dst = ((workspace / ".codex/rules") if is_p else ((tpp.user_mcp.parent if tpp.user_mcp else eff_home / ".codex") / "rules")) / name
            return _write_or_compare_target_bytes("hooks", item.name, dst, doc_content, auth_root=target_root(dst), ctx=ctx, has_secrets=doc_has_secrets, note="Restored Codex command policy rule via --activate-hooks")
        return _handoff(
            "hooks", item.name, src_profile=item.source_profile, dst_profile=tp,
            src_path=item.path, intended_target=(workspace / ".codex/rules" / name if tp == "codex" else None),
            reason="codex_policy_rule_requires_explicit_activation",
            guidance="Pass --activate-hooks on same-profile Codex restore, or translate allow/prompt/forbid command policies manually using references/other-context.md.",
            has_secrets=doc_has_secrets,
        )

    if activate_hooks:
        if tpp.hooks_in_settings and item.source_profile == tp:
            hd = (workspace / ".claude/settings.local.json") if (tp == "claude-code" and is_p and item.subkind == "claude_local_hooks_json") else (tpp.proj_hooks if is_p else tpp.user_hooks)
            if hd is not None and isinstance(inc_h := load_jsonc(doc_text), dict) and isinstance(hval := inc_h.get("hooks"), dict):
                res = _merge_json_settings_file(hd, hval, container_key="hooks", cat="hooks", item_id=item.name, has_secrets=doc_has_secrets, auth_root=target_root(hd), ctx=ctx, replace_container=True)
                if res["outcome"] == "migrated":
                    res["note"] = f"Activated {tp} hooks via --activate-hooks"
                return res
        hd = tpp.proj_hooks if is_p else tpp.user_hooks
        if hd is not None and not tpp.hooks_in_settings:
            root = target_root(hd)
            directory_hook = (hd.exists() and hd.is_dir()) or not hd.suffix
            dst = (hd / item.name) if directory_hook else hd
            if directory_hook:
                validate_contained(dst, hd, "live_hook")
                root = hd
            executable = item.executable and directory_hook and item.source_profile == tp
            if item.executable and not executable:
                return act("hooks", item.name, "deferred", reason="executable_hook_requires_same_profile_directory")
            if executable and doc_has_secrets:
                return act("hooks", item.name, "deferred", reason="secret_hook_requires_private_nonexecutable_file")
            return _write_or_compare_target_bytes("hooks", item.name, dst, doc_content, auth_root=root, ctx=ctx, has_secrets=doc_has_secrets, executable=executable, check_exec_mode=True, note="Activated hook via --activate-hooks")
    hook_preview = _preview_cross_ide_hook_mapping(doc_content, item.source_profile, tp)
    handoff = _handoff(
        "hooks", item.name, src_profile=item.source_profile, dst_profile=tp,
        src_path=item.path, intended_target=(tpp.proj_hooks if is_p else tpp.user_hooks),
        reason="executable_hooks_require_explicit_activation_or_translation",
        guidance=f"Pass --activate-hooks for safe same-schema hooks, or translate lifecycle hook events/matchers manually for {tp} via references/other-context.md.",
        has_secrets=doc_has_secrets,
    )
    if hook_preview:
        handoff["mapped_hook_events"] = hook_preview
        handoff["note"] = f"Previewed hook event mapping: {json.dumps(hook_preview, sort_keys=True)}"
    return handoff


def _write_manual_skill_from_markdown(
    item: DiscoveredDocItem, sdir: Path, slug_stem: str, doc_text: str, doc_has_secrets: bool, *,
    dst_profile: str, fallback_label: str, note: str, check_command_restrictions: bool,
    target_root: Callable[[Path], Path], ctx: _WriteCtx,
) -> dict[str, Any]:
    mslug = slugify(slug_stem)
    dst = sdir / mslug / "SKILL.md"
    src_meta, body = parse_frontmatter(doc_text)
    carry: dict[str, Any] = {}
    if check_command_restrictions:
        carry = {k: v for k, v in src_meta.items() if k in COMMAND_ENFORCEABLE_KEYS}
        if lost := [k for k in src_meta if k not in carry and k not in ("name", "description")]:
            return _handoff(
                item.category, item.name, src_profile=item.source_profile, dst_profile=dst_profile, src_path=item.path, intended_target=dst,
                reason=f"command restrictions not representable as Skill: {', '.join(sorted(lost))}",
                guidance=f"Read references/other-context.md; adapt command restrictions ({', '.join(sorted(lost))}) semantically for {dst_profile} instead of dropping them.",
                has_secrets=doc_has_secrets,
            )
    desc = str(src_meta.get("description") or "").strip() or _first_summary_line(body, f"{fallback_label} /{mslug}")
    rendered = render_frontmatter({"name": mslug, "description": desc, "disable-model-invocation": True, **carry}, body).encode("utf-8")
    return _write_or_compare_target_bytes(item.category, item.name, dst, rendered, auth_root=target_root(dst), ctx=ctx, has_secrets=doc_has_secrets, note=note)


def _apply_portable_doc_category(
    item: DiscoveredDocItem, name: str, doc_text: str, doc_content: bytes, doc_has_secrets: bool,
    tpp: ProfilePaths, *, is_p: bool, workspace: Path, eff_home: Path, target_root: Callable[[Path], Path], ctx: _WriteCtx,
) -> dict[str, Any]:
    tp = tpp.profile
    dst_dir: Path | None = None
    note_extra: str | None = None
    sdir = tpp.proj_skills if is_p else tpp.user_skills
    if item.category == "commands":
        dst_dir = tpp.proj_cmds if is_p else tpp.user_cmds
        if dst_dir is None or (tp == "gemini-cli" and not item.name.endswith(".toml")) or (item.source_profile == "gemini-cli" and tp != "gemini-cli"):
            if sdir is not None and item.name.endswith(".md"):
                return _write_manual_skill_from_markdown(item, sdir, Path(name).stem, doc_text, doc_has_secrets, dst_profile=tp, fallback_label="Command", note="Mapped command to manual-only Skill", check_command_restrictions=True, target_root=target_root, ctx=ctx)
            return _handoff("commands", item.name, src_profile=item.source_profile, dst_profile=tp, src_path=item.path, intended_target=dst_dir, reason="command_schema_differs_across_source_and_target", guidance=f"Convert '{item.name}' manually (e.g. Gemini TOML <-> Markdown Skill/command) using references/other-context.md.", has_secrets=doc_has_secrets)
    elif item.category == "agents":
        dst_dir = tpp.proj_agents if is_p else tpp.user_agents
        if item.source_profile == "codex" and tp != "codex" and item.name.endswith(".toml"):
            return _handoff("agents", item.name, src_profile=item.source_profile, dst_profile=tp, src_path=item.path, intended_target=dst_dir, reason="codex_toml_agent_requires_agent_translation", guidance=f"Read TOML agent '{item.name}' and adapt prompt, model, and tool constraints to {tp} markdown agent schema via references/other-context.md.", has_secrets=doc_has_secrets)
        if dst_dir is not None and item.source_profile != tp and name.endswith(".md"):
            translated_text, tnotes, tlossy = _translate_agent_markdown(doc_text, item.name, item.source_profile, tp)
            if tlossy:
                return _handoff("agents", item.name, src_profile=item.source_profile, dst_profile=tp, src_path=item.path, intended_target=(dst_dir / name), reason="; ".join(tlossy), guidance=f"Adapt agent '{item.name}' semantically for {tp} using references/other-context.md without dropping tool/isolation constraints.", has_secrets=doc_has_secrets)
            doc_text = translated_text
            doc_content = doc_text.encode("utf-8", errors="surrogateescape")
            doc_has_secrets = _document_text_has_secrets(doc_text)
            if tnotes:
                note_extra = "; ".join(tnotes)
    elif item.category == "workflows":
        dst_dir = tpp.proj_workflows if is_p else tpp.user_workflows
        if dst_dir is None:
            cdir = tpp.proj_cmds if is_p else tpp.user_cmds
            if tp in ("claude-code", "codex") and cdir is not None and item.name.endswith(".md"):
                dst_dir, note_extra = cdir, f"Mapped workflow to {'slash command' if tp == 'claude-code' else 'Codex prompt'}"
            elif sdir is not None and item.name.endswith(".md"):
                return _write_manual_skill_from_markdown(item, sdir, Path(item.name).stem, doc_text, doc_has_secrets, dst_profile=tp, fallback_label="Workflow", note="Mapped workflow to manual-only Skill", check_command_restrictions=False, target_root=target_root, ctx=ctx)
    elif item.category == "memory":
        mem_section_id = slugify(f"memory-{Path(item.name).stem}")
        if item.subkind == "claude_project_memory":
            if tp == "claude-code":
                cchome = tpp.user_product_root or (eff_home / ".claude")
                root = eff_home if cchome.is_relative_to(eff_home) else cchome
                dst = cchome / "projects" / claude_project_slug(workspace) / "memory" / name
                validate_contained(dst, root, f"claude_project_memory:{name}")
                return _write_or_compare_target_bytes("memory", item.name, dst, doc_content, auth_root=root, ctx=ctx, src_path=item.path, has_secrets=doc_has_secrets)
            if tpp.proj_doc is not None:
                return _merge_section_into_target_doc("memory", item.name, tpp.proj_doc, mem_section_id, doc_text, auth_root=target_root(tpp.proj_doc), backups=ctx.backups, warnings=ctx.warnings, dry_run=ctx.dry_run, allow_git_tracked_secrets=ctx.allow_git_tracked_secrets)
        if is_p:
            return act("memory", item.name, "deferred", reason="user_scope_item_disallowed_in_project_scope")
        dst_dir = tpp.user_memory
        if dst_dir is None and tpp.user_doc is not None:
            return _merge_section_into_target_doc("memory", item.name, tpp.user_doc, mem_section_id, doc_text, auth_root=target_root(tpp.user_doc), backups=ctx.backups, warnings=ctx.warnings, dry_run=ctx.dry_run, allow_git_tracked_secrets=ctx.allow_git_tracked_secrets)

    if dst_dir is None:
        return _handoff(item.category, item.name, src_profile=item.source_profile, dst_profile=tp, src_path=item.path, intended_target=None, reason=f"no_direct_{item.category}_directory_on_{tp}", guidance=f"{tp} has no verified {item.scope} {item.category} directory; read references/other-context.md and translate or omit intentionally.", has_secrets=doc_has_secrets)

    dst_name = name
    if tp == "vscode" and dst_name.endswith(".md") and (suffix := _VSCODE_DOC_SUFFIXES.get(item.category)) and not dst_name.endswith(suffix):
        dst_name = dst_name[:-3] + suffix
    dst = dst_dir / dst_name
    return _write_or_compare_target_bytes(item.category, item.name, dst, doc_content, auth_root=target_root(dst), ctx=ctx, src_path=item.path, has_secrets=doc_has_secrets, conflict_reason="existing_target_file_differs", note=note_extra)


def apply_doc_item_to_target(
    item: DiscoveredDocItem, tpp: ProfilePaths, *, workspace: Path, home: Path | None = None,
    activate_hooks: bool, redact_secrets: bool = False, allow_git_tracked_secrets: bool = False,
    backups: BackupManager, warnings: list[dict[str, Any]], dry_run: bool,
) -> dict[str, Any]:
    if item.scope not in ("project", "user"):
        raise SafetyRefusalError("invalid_document_scope", "Invalid document scope")
    checked_doc_name(item.name)
    is_p, tp = item.scope == "project", tpp.profile
    eff_home = home or workspace
    ctx = _WriteCtx(backups=backups, warnings=warnings, dry_run=dry_run, allow_git_tracked_secrets=allow_git_tracked_secrets)
    name = item.name
    if item.source_profile == "vscode" and tp != "vscode":
        if (suffix := _VSCODE_DOC_SUFFIXES.get(item.category)) and name.endswith(suffix):
            name = name[:-len(suffix)] + ".md"
    if item.category == "agents" and item.subkind == "agent_nested" and tp != "antigravity" and name.endswith("/agent.md"):
        name = Path(name).parent.name + ".md"

    target_root = partial(tpp.validated_target_root, scope=item.scope, workspace=workspace, home=eff_home, kind="document")

    if item.category in ("plugins", "settings") and (ps_res := _apply_plugin_or_settings_item(item, name, tpp, is_p=is_p, workspace=workspace, eff_home=eff_home, target_root=target_root, redact_secrets=redact_secrets, activate_hooks=activate_hooks, ctx=ctx)):
        return ps_res
    if item.category == "manifests":
        if tp != "antigravity":
            return act("manifests", item.name, "deferred", reason=f"antigravity_manifest_not_applicable_to_target ({tp})")
        if item.name not in ANTIGRAVITY_MANIFEST_NAMES:
            return act("manifests", item.name, "deferred", reason="untrusted_manifest_filename")
        data, has_sec = _prepare_json_or_resource_bytes(item.content, redact_secrets)
        dst = (workspace / ".agents" / item.name) if is_p else (eff_home / ".gemini/config" / item.name)
        return _write_or_compare_target_bytes("manifests", item.name, dst, data, auth_root=target_root(dst), ctx=ctx, src_path=item.path, has_secrets=has_sec, report_has_secrets=True)

    doc_text = item.content.decode("utf-8", errors="surrogateescape")
    if redact_secrets:
        doc_text = _redact_document_text(doc_text)
    doc_content = doc_text.encode("utf-8", errors="surrogateescape")
    doc_has_secrets = _document_text_has_secrets(doc_text)

    if item.category == "scripts":
        if is_p:
            return act("scripts", item.name, "deferred", reason="user_scope_item_disallowed_in_project_scope")
        if tp == item.source_profile and tp in ("antigravity", "codex"):
            sbase = (eff_home / ".gemini/config/scripts") if tp == "antigravity" else ((tpp.user_mcp.parent if tpp.user_mcp else eff_home / ".codex") / "scripts")
            dst = sbase / name
            return _write_or_compare_target_bytes("scripts", item.name, dst, doc_content, auth_root=target_root(dst), ctx=ctx, src_path=item.path, has_secrets=doc_has_secrets, report_has_secrets=True, executable=item.executable, check_exec_mode=True)
        return _handoff(
            "scripts", item.name, src_profile=item.source_profile, dst_profile=tp, src_path=item.path, intended_target=None,
            reason="cross_profile_helper_script_requires_agent_review",
            guidance=f"Review script '{item.name}' from {item.source_profile} and re-bind to a Skill scripts/ dir or manual workflow on {tp} without silently copying unverified executables.",
            has_secrets=doc_has_secrets,
        )

    if item.category == "sidecars":
        if is_p:
            return act("sidecars", item.name, "deferred", reason="user_scope_item_disallowed_in_project_scope")
        if activate_hooks and tp == "antigravity" and item.source_profile == "antigravity":
            dst = eff_home / ".gemini/config/sidecars" / name
            return _write_or_compare_target_bytes("sidecars", item.name, dst, doc_content, auth_root=target_root(dst), ctx=ctx, src_path=item.path, has_secrets=doc_has_secrets, executable=item.executable, check_exec_mode=True, note="Activated sidecar via --activate-hooks")
        return _handoff(
            "sidecars", item.name, src_profile=item.source_profile, dst_profile=tp,
            src_path=item.path, intended_target=(eff_home / ".gemini/config/sidecars" / name if tp == "antigravity" else None),
            reason="background_sidecar_requires_explicit_activation",
            guidance="Pass --activate-hooks on same-profile Antigravity restore, or review references/other-context.md before porting background sidecars.",
            has_secrets=doc_has_secrets,
        )

    if item.category == "hooks":
        return _apply_hook_doc_item(item, name, doc_text, doc_content, doc_has_secrets, tpp, is_p=is_p, workspace=workspace, eff_home=eff_home, target_root=target_root, activate_hooks=activate_hooks, ctx=ctx)

    return _apply_portable_doc_category(item, name, doc_text, doc_content, doc_has_secrets, tpp, is_p=is_p, workspace=workspace, eff_home=eff_home, target_root=target_root, ctx=ctx)


# --- Subcommands: inspect, migrate, export-device, import-device, patch-mcp ---


def _resolve_ws_home(args: argparse.Namespace) -> tuple[Path, Path]:
    return Path(args.workspace).expanduser().resolve(), Path(args.home).expanduser().resolve()


def _require_nonempty_csv(raw: str, *, code: str, message: str) -> str:
    if not any(part.strip() for part in raw.split(",")):
        raise SafetyRefusalError(code, message)
    return raw


def select_profiles(raw: str, workspace: Path, home: Path, scope: str, categories: set[str]) -> list[ProfileInventory]:
    if raw.strip().lower() == "all":
        return [i for i in (discover_profile(p, workspace, home, scope, categories) for p in CANONICAL_PROFILES) if i.has_any() or i.excluded]
    tokens = [p.strip() for p in raw.split(",") if p.strip()]
    if not tokens:
        raise SafetyRefusalError("invalid_profiles", "Specify one or more profile names or 'all'.")
    return [discover_profile(p, workspace, home, scope, categories) for p in dict.fromkeys(resolve_profile(p) for p in tokens)]


def _build_action_totals(actions: list[dict[str, Any]]) -> dict[str, Any]:
    counts = dict.fromkeys(("migrated", "noop", "conflict", "agent_handoff", "deferred"), 0)
    by_cat: dict[str, dict[str, int]] = {}
    for action in actions:
        outcome = action["outcome"]
        bucket = by_cat.setdefault(str(action.get("category", "other")), {})
        bucket[str(outcome)] = bucket.get(str(outcome), 0) + 1
        if isinstance(outcome, str) and outcome in counts:
            counts[outcome] += 1
    return {"total_actions": len(actions), "by_outcome": counts, "by_category": by_cat}


def _migration_action_report(actions: list[dict[str, Any]]) -> dict[str, Any]:
    totals = _build_action_totals(actions)
    return {
        "totals": totals, "summary": totals["by_outcome"].copy(), "actions": actions,
        "conflicts": [a for a in actions if a["outcome"] == "conflict"],
        "agent_handoff": [a for a in actions if a["outcome"] == "agent_handoff"],
        "parked_or_deferred": [a for a in actions if a["outcome"] in ("agent_handoff", "deferred")],
    }


def _subcommand_outcome_payload(
    command: str, args: argparse.Namespace, actions: list[dict[str, Any]], backups: BackupManager,
    warnings: list[dict[str, Any]], **extra: Any,
) -> tuple[dict[str, Any], int]:
    unresolved = [a for a in actions if a["outcome"] in ("conflict", "deferred")]
    return {
        "ok": True, "command": command, "version": SCHEMA_VERSION, "dry_run": args.dry_run,
        "redact_secrets": args.redact_secrets, "totals": _build_action_totals(actions),
        "actions": actions, "conflicts": [a for a in actions if a["outcome"] == "conflict"],
        **extra, "backups": [str(p) for p in backups.backed_up.values()], "warnings": warnings,
    }, (3 if (args.strict_conflicts and unresolved) else 0)


def _list_profiles_payload(subcommand: str, search: str | None = None) -> dict[str, Any]:
    q = (search or "").strip().lower()
    profiles = [p for p in CANONICAL_PROFILES if not q or q in p.lower()]
    aliases = {
        k: v for k, v in PROFILE_ALIASES.items()
        if not q or q in k.lower() or q in v.lower()
    }
    return {
        "ok": True,
        "subcommand": subcommand,
        "command": subcommand,
        "schema_version": SCHEMA_VERSION,
        "version": SCHEMA_VERSION,
        "profile_count": len(profiles),
        "profiles": profiles,
        "canonical_profiles": profiles,
        "aliases": aliases,
    }


def cmd_list_profiles(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    return _list_profiles_payload("list-profiles", getattr(args, "search", None)), 0


def _doctor_rel_path(path: Path, workspace: Path, home: Path) -> str:
    return logical_path_str(path, workspace, home)


def _doctor_has_frontmatter_name_desc(skill_md: Path) -> bool:
    try:
        text = skill_md.read_text(encoding="utf-8")
    except OSError:
        return False
    if not text.startswith("---"):
        return False
    parts = text.split("---", 2)
    if len(parts) < 3:
        return False
    fm = parts[1]
    has_name = bool(re.search(r"^name\s*:\s*\S+", fm, re.MULTILINE))
    has_desc = bool(re.search(r"^description\s*:\s*\S+", fm, re.MULTILINE))
    return has_name and has_desc


def _doctor_scan_broken_symlinks(root: Path, workspace: Path, home: Path, findings: list[dict[str, Any]]) -> None:
    if not root.exists() and not root.is_symlink():
        return
    try:
        entries = list(root.iterdir())
    except OSError:
        return
    candidates: list[Path] = list(entries[:256])
    for entry in entries[:64]:
        if entry.name in EXCLUDED_DIR_NAMES or entry.is_symlink():
            continue
        if entry.is_dir():
            try:
                candidates.extend(list(entry.iterdir())[:64])
            except OSError:
                continue
    for cand in candidates[:512]:
        if cand.is_symlink() and not cand.exists():
            findings.append({
                "code": "broken_symlink",
                "severity": "error",
                "path": _doctor_rel_path(cand, workspace, home),
                "digest_prefix": sha256_prefix(str(cand)),
            })



_DANGEROUS_ANTIGRAVITY_VALUES = frozenset({
    "always-proceed",
    "always_proceed",
    "allow_all",
    "allow-all",
    "unrestricted",
    "full",
    "never",
    "off",
    "danger-full-access",
    "danger_full_access",
    "bypass",
    "bypasspermissions",
})


def _is_contained_non_symlink(path: Path, auth_root: Path) -> bool:
    try:
        if path.is_symlink() or not path.is_file():
            return False
        return path.resolve().is_relative_to(auth_root.resolve())
    except OSError:
        return False


def _load_json_dict_readonly(path: Path, auth_root: Path) -> dict[str, Any] | None:
    if not _is_contained_non_symlink(path, auth_root):
        return None
    try:
        raw = path.read_text(encoding="utf-8")
        data = load_jsonc(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _parse_toml_dict_readonly(path: Path, auth_root: Path) -> dict[str, Any] | None:
    if not _is_contained_non_symlink(path, auth_root):
        return None
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    try:
        data = tomllib.loads(raw)
    except tomllib.TOMLDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _is_nonempty_value(val: Any) -> bool:
    if val is None or isinstance(val, bool):
        return False
    if isinstance(val, str):
        return bool(val.strip())
    if isinstance(val, (list, tuple, dict, set)):
        return bool(val)
    return True


def _is_truthy_flag(val: Any) -> bool:
    return val is True or (isinstance(val, str) and val.strip().lower() == "true")


def _bounded_walk_files(
    root: Path,
    *,
    max_matches: int = 64,
    max_visited: int = 512,
    match_name: str | None = None,
) -> list[Path]:
    matches: list[Path] = []
    visited = 0
    skip_dirs = {"node_modules", "__pycache__", ".git", ".venv", "venv"}
    try:
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs and not (Path(dirpath) / d).is_symlink())
            for fname in sorted(filenames):
                visited += 1
                if match_name is None or fname == match_name:
                    matches.append(Path(dirpath) / fname)
                    if len(matches) >= max_matches:
                        return matches
                if visited >= max_visited:
                    return matches
    except OSError:
        return matches
    return matches


def _has_active_hooks(val: Any) -> bool:
    if isinstance(val, dict):
        if "hooks" in val:
            return _has_active_hooks(val["hooks"])
        return any(_has_active_hooks(v) for v in val.values())
    if isinstance(val, list):
        return any(_has_active_hooks(v) for v in val)
    return _is_nonempty_value(val)


_REMOTE_SHELL_PIPE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("curl_pipe_shell", re.compile(r"(?i)\bcurl\b[^|\r\n]{1,500}\|\s*(?:(?:/[\w./-]{1,64}/)?sudo\s+|(?:/[\w./-]{1,64}/)?env\s+(?:[A-Za-z_][A-Za-z0-9_]*=\S+\s+){0,16})?(?:/[\w./-]{1,64}/)?(?:ba|z|da|k|a)?sh\b")),
    ("wget_pipe_shell", re.compile(r"(?i)\bwget\b[^|\r\n]{1,500}\|\s*(?:(?:/[\w./-]{1,64}/)?sudo\s+|(?:/[\w./-]{1,64}/)?env\s+(?:[A-Za-z_][A-Za-z0-9_]*=\S+\s+){0,16})?(?:/[\w./-]{1,64}/)?(?:ba|z|da|k|a)?sh\b")),
    ("powershell_iex", re.compile(r"(?i)\b(?:iwr|irm|invoke-webrequest|invoke-restmethod)\b[^|\r\n]{1,500}\|\s*(?:iex|invoke-expression)\b")),
    ("subshell_remote_exec", re.compile(r"(?i)(?:(?:/[\w./-]{1,64}/)?\b(?:ba|z|da|k|a)?sh\b[^\r\n]{0,80}(?:\$\(|<\()\s*(?:curl|wget)\b|\beval\s+[\"']?\$\(\s*(?:curl|wget)\b)")),
)


def _detect_remote_shell_pipe(text: str) -> list[str]:
    if not text:
        return []
    hits: list[str] = []
    for name, rx in _REMOTE_SHELL_PIPE_PATTERNS:
        if rx.search(text):
            hits.append(name)
    return hits


def _scan_obj_for_remote_shell_pipe(obj: Any, *, max_depth: int = 12, max_strings: int = 512) -> list[str]:
    hits: set[str] = set()
    seen = 0
    stack: list[tuple[Any, int]] = [(obj, 0)]
    while stack and seen < max_strings:
        cur, depth = stack.pop()
        if depth > max_depth:
            continue
        if isinstance(cur, str):
            seen += 1
            for h in _detect_remote_shell_pipe(cur):
                hits.add(h)
        elif isinstance(cur, dict):
            for v in cur.values():
                stack.append((v, depth + 1))
        elif isinstance(cur, list):
            # Also check joined string lists (e.g. ["sh", "-c", "curl ... | sh"])
            if cur and all(isinstance(x, str) for x in cur) and len(cur) <= 32:
                seen += 1
                for h in _detect_remote_shell_pipe(" ".join(cur)):
                    hits.add(h)
            for item in cur:
                stack.append((item, depth + 1))
    return sorted(hits)


def _doctor_emit_remote_shell_pipes(
    patterns: list[str],
    *,
    prof: str,
    path: Path,
    ws: Path,
    home: Path,
    findings: list[dict[str, Any]],
    server: str | None = None,
) -> None:
    rel = _doctor_rel_path(path, ws, home)
    for pat in patterns:
        item: dict[str, Any] = {
            "severity": "error",
            "code": "remote_shell_pipe",
            "profile": prof,
            "path": rel,
            "pattern": pat,
            "message": (
                f"MCP server '{server}' executes a remote shell download pipe ({pat})."
                if server
                else f"Configuration defines a remote shell download pipe ({pat})."
            ),
            "hint": "Replace remote download-and-execute pipes (curl|sh, wget|sh, iwr|iex) with pinned, verified local executables.",
        }
        if server:
            item["server"] = server
        findings.append(item)


def _doctor_check_dangerous_permissions_and_hooks(
    prof: str,
    pp: Any,
    ws: Path,
    home: Path,
    scope: str,
    findings: list[dict[str, Any]],
) -> None:
    def _emit(severity: str, code: str, path: Path, message: str, hint: str) -> None:
        findings.append({
            "severity": severity,
            "code": code,
            "profile": prof,
            "path": _doctor_rel_path(path, ws, home),
            "message": message,
            "hint": hint,
        })

    seen_hook_files: set[Path] = set()

    def _emit_hook(path: Path, message: str, hint: str) -> None:
        try:
            key = path.resolve()
        except OSError:
            key = path
        if key in seen_hook_files:
            return
        seen_hook_files.add(key)
        _emit("warning", "active_lifecycle_hooks", path, message, hint)

    def _read_json(path: Path, auth_root: Path) -> dict[str, Any] | None:
        if not _is_contained_non_symlink(path, auth_root):
            return None
        _doctor_check_malformed_config(path, ws, home, findings)
        return _load_json_dict_readonly(path, auth_root)

    def _read_toml(path: Path, auth_root: Path) -> dict[str, Any] | None:
        if not _is_contained_non_symlink(path, auth_root):
            return None
        _doctor_check_malformed_config(path, ws, home, findings)
        return _parse_toml_dict_readonly(path, auth_root)

    if prof == "claude-code":
        claude_cfg_dir = pp.user_product_root or (home / ".claude")
        claude_user_root = pp.contained_root(claude_cfg_dir, "user", ws, home)
        claude_candidates: list[tuple[Path, Path]] = []
        if scope in ("project", "all"):
            claude_candidates.extend([(ws / ".claude/settings.json", ws), (ws / ".claude/settings.local.json", ws)])
        if scope in ("user", "all"):
            claude_candidates.append((claude_cfg_dir / "settings.json", claude_user_root))
        for cfg_path, cfg_root in claude_candidates:
            data = _read_json(cfg_path, cfg_root)
            if not data:
                continue
            perms = data.get("permissions")
            default_mode = perms.get("defaultMode") if isinstance(perms, dict) else None
            if _is_truthy_flag(data.get("bypassPermissions")) or default_mode == "bypassPermissions":
                _emit(
                    "error",
                    "dangerous_permission_bypass",
                    cfg_path,
                    "Claude Code configuration enables bypassPermissions.",
                    "Remove bypassPermissions / permissions.defaultMode=bypassPermissions and review tool approvals.",
                )
            for helper_key in ("apiKeyHelper", "otelHeadersHelper", "awsAuthRefresh", "awsCredentialExport"):
                if _is_nonempty_value(data.get(helper_key)):
                    _emit(
                        "warning",
                        "external_credential_helper",
                        cfg_path,
                        f"Claude Code configuration defines external credential helper {helper_key}.",
                        f"Verify {helper_key} points to a trusted local executable before importing or running.",
                    )
            if _has_active_hooks(data.get("hooks")):
                _emit_hook(
                    cfg_path,
                    "Claude Code configuration defines active lifecycle hooks.",
                    "Review hook commands before activation; hooks are not executed automatically by doctor.",
                )
            claude_exec_surface = {
                k: data[k]
                for k in ("hooks", "apiKeyHelper", "otelHeadersHelper", "awsAuthRefresh", "awsCredentialExport", "statusLine")
                if k in data
            }
            if isinstance(perms, dict) and "allow" in perms:
                claude_exec_surface["permissions_allow"] = perms["allow"]
            _doctor_emit_remote_shell_pipes(
                _scan_obj_for_remote_shell_pipe(claude_exec_surface),
                prof=prof,
                path=cfg_path,
                ws=ws,
                home=home,
                findings=findings,
            )

    if prof == "codex":
        codex_home = pp.user_product_root or (home / ".codex")
        codex_user_root = pp.contained_root(codex_home, "user", ws, home)
        codex_candidates: list[tuple[Path, Path]] = []
        if scope in ("project", "all"):
            codex_candidates.append((ws / ".codex/config.toml", ws))
        if scope in ("user", "all"):
            codex_candidates.append((codex_home / "config.toml", codex_user_root))
        for cfg_path, cfg_root in codex_candidates:
            data = _read_toml(cfg_path, cfg_root)
            if not data:
                continue
            approval = data.get("approval_policy")
            sandbox = data.get("sandbox_mode")
            if approval == "never" or sandbox == "danger-full-access":
                _emit(
                    "error",
                    "dangerous_permission_bypass",
                    cfg_path,
                    "Codex configuration disables approval prompts or enables danger-full-access sandbox.",
                    "Set approval_policy = 'on-request' and avoid sandbox_mode = 'danger-full-access'.",
                )
            if _is_nonempty_value(data.get("notify")):
                _emit(
                    "warning",
                    "active_lifecycle_hooks",
                    cfg_path,
                    "Codex configuration defines a notify command hook.",
                    "Review the notify command before trusting this Codex configuration.",
                )
            _doctor_emit_remote_shell_pipes(
                _scan_obj_for_remote_shell_pipe(data),
                prof=prof,
                path=cfg_path,
                ws=ws,
                home=home,
                findings=findings,
            )

    if prof == "antigravity":
        if scope in ("user", "all"):
            ag_cfg = home / ".gemini/config/config.json"
            data = _read_json(ag_cfg, home)
            if data and isinstance(data.get("userSettings"), dict):
                us = data["userSettings"]
                flagged_keys = [
                    k for k in ANTIGRAVITY_STRIP_USER_SETTINGS
                    if k in us and str(us.get(k, "")).strip().lower() in _DANGEROUS_ANTIGRAVITY_VALUES
                ]
                if flagged_keys:
                    _emit(
                        "error",
                        "dangerous_permission_bypass",
                        ag_cfg,
                        f"Antigravity userSettings enables unrestricted execution policy ({', '.join(sorted(flagged_keys))}).",
                        "Reset autoExecutionPolicy / permissionPreset to an interactive approval mode.",
                    )
            ag_cli = home / ".gemini/antigravity-cli/settings.json"
            cli_data = _read_json(ag_cli, home)
            if cli_data:
                flagged_cli = [
                    k for k in ANTIGRAVITY_STRIP_CLI_SETTINGS
                    if k in cli_data and str(cli_data.get(k, "")).strip().lower() in _DANGEROUS_ANTIGRAVITY_VALUES
                ]
                if flagged_cli:
                    _emit(
                        "error",
                        "dangerous_permission_bypass",
                        ag_cli,
                        f"Antigravity CLI settings enable unrestricted execution ({', '.join(sorted(flagged_cli))}).",
                        "Reset toolPermission / sandbox settings to restricted mode.",
                    )
        plugin_roots: list[tuple[Path, Path]] = []
        if scope in ("project", "all"):
            plugin_roots.append((ws / ".agents/plugins", ws))
        if scope in ("user", "all"):
            plugin_roots.append((home / ".gemini/config/plugins", home))
        for proot, pauth in plugin_roots:
            if proot.is_symlink() or not proot.is_dir():
                continue
            for hf in _bounded_walk_files(proot, max_matches=64, max_visited=512, match_name="hooks.json"):
                hdata = _read_json(hf, pauth)
                if hdata and _has_active_hooks(hdata):
                    _emit_hook(
                        hf,
                        "Antigravity plugin declares hooks.json lifecycle hooks.",
                        "Audit plugin hooks before enabling --activate-hooks.",
                    )
                if hdata:
                    _doctor_emit_remote_shell_pipes(
                        _scan_obj_for_remote_shell_pipe(hdata),
                        prof=prof,
                        path=hf,
                        ws=ws,
                        home=home,
                        findings=findings,
                    )

    hook_paths: list[tuple[Path, Path]] = []
    if scope in ("project", "all") and getattr(pp, "proj_hooks", None) is not None:
        hook_paths.append((pp.proj_hooks, pp.contained_root(pp.proj_hooks, "project", ws, home)))
    if scope in ("user", "all") and getattr(pp, "user_hooks", None) is not None:
        hook_paths.append((pp.user_hooks, pp.contained_root(pp.user_hooks, "user", ws, home)))
    for lc, ls, lp in getattr(pp, "legacy", ()):
        if lc == "hooks" and ((ls == "project" and scope in ("project", "all")) or (ls == "user" and scope in ("user", "all"))):
            hook_paths.append((lp, pp.contained_root(lp, ls, ws, home)))

    def _audit_hook_file(hf: Path, hroot: Path) -> None:
        if not _is_contained_non_symlink(hf, hroot):
            return
        if getattr(pp, "hooks_in_settings", False) and hf.name.startswith("settings"):
            hdata = _read_json(hf, hroot)
            if hdata and _has_active_hooks(hdata.get("hooks")):
                _emit_hook(
                    hf,
                    f"Profile {prof} settings file defines inline lifecycle hooks.",
                    "Review inline hooks before activation; doctor never executes hooks.",
                )
            if hdata and hdata.get("hooks") is not None:
                _doctor_emit_remote_shell_pipes(
                    _scan_obj_for_remote_shell_pipe(hdata.get("hooks")),
                    prof=prof,
                    path=hf,
                    ws=ws,
                    home=home,
                    findings=findings,
                )
            return
        if hf.suffix.lower() in (".json", ".jsonc", ".hook"):
            hdata = _read_json(hf, hroot)
            if hdata and _has_active_hooks(hdata):
                _emit_hook(
                    hf,
                    f"Profile {prof} defines non-empty lifecycle hooks in {hf.name}.",
                    "Review hook definitions before activating hooks.",
                )
            if hdata:
                _doctor_emit_remote_shell_pipes(
                    _scan_obj_for_remote_shell_pipe(hdata),
                    prof=prof,
                    path=hf,
                    ws=ws,
                    home=home,
                    findings=findings,
                )
            return
        if hf.suffix.lower() not in (".md", ".txt", ".rst"):
            try:
                if hf.stat().st_size > 0:
                    _emit_hook(
                        hf,
                        f"Profile {prof} contains lifecycle hook file {hf.name}.",
                        "Review hook files before trusting or activating hooks.",
                    )
                    if hf.stat().st_size <= 256 * 1024:
                        raw_txt = hf.read_text(encoding="utf-8", errors="ignore")
                        _doctor_emit_remote_shell_pipes(
                            _detect_remote_shell_pipe(raw_txt),
                            prof=prof,
                            path=hf,
                            ws=ws,
                            home=home,
                            findings=findings,
                        )
            except OSError:
                pass

    for hp, hroot in hook_paths:
        try:
            if hp.is_symlink():
                continue
            if hp.is_file():
                _audit_hook_file(hp, hroot)
            elif hp.is_dir() and hp.resolve().is_relative_to(hroot.resolve()):
                for hf in _bounded_walk_files(hp, max_matches=64, max_visited=512):
                    if hf.is_file():
                        _audit_hook_file(hf, hroot)
        except OSError:
            continue

def _doctor_check_malformed_config(path: Path, workspace: Path, home: Path, findings: list[dict[str, Any]]) -> None:
    if not path.is_file():
        return
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        findings.append({
            "code": "malformed_config",
            "severity": "error",
            "path": _doctor_rel_path(path, workspace, home),
            "error_type": exc.__class__.__name__,
        })
        return
    name = path.name.lower()
    try:
        if name.endswith(".toml"):
            tomllib.loads(raw)
        elif name.endswith(".json") or name.endswith(".jsonc"):
            load_jsonc(raw)
    except (json.JSONDecodeError, tomllib.TOMLDecodeError, ValueError) as exc:
        finding: dict[str, Any] = {
            "code": "malformed_config",
            "severity": "error",
            "path": _doctor_rel_path(path, workspace, home),
            "error_type": exc.__class__.__name__,
        }
        if hasattr(exc, "lineno"):
            finding["line"] = getattr(exc, "lineno")
        if hasattr(exc, "colno"):
            finding["col"] = getattr(exc, "colno")
        findings.append(finding)


_SECRET_CONFIG_SUFFIXES = frozenset({
    "", ".json", ".jsonc", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
    ".env", ".txt", ".properties", ".plist", ".xml",
    ".pem", ".key", ".p12", ".pfx", ".kdbx", ".jks", ".keystore",
})
_SECRET_EXACT_DOTFILES = frozenset({".netrc", ".npmrc", ".pypirc"})
_SECRET_STEM_RE = re.compile(r"(?:^|[._-])(secrets?|credentials?|tokens?|auth(?:entication|orization)?)(?:[._-]|$)")
_PRIVATE_KEY_SUFFIXES = frozenset({".pem", ".key", ".p12", ".pfx", ".kdbx", ".jks", ".keystore"})
_EXAMPLE_MARKERS = (".example", ".sample", ".template", ".dist")


def _doctor_is_secret_bearing_file(path: Path) -> bool:
    n = path.name.lower()
    if any(n.endswith(m) for m in _EXAMPLE_MARKERS):
        return False
    if n == ".env" or n.startswith(".env.") or n in _SECRET_EXACT_DOTFILES:
        return True
    suffix = path.suffix.lower()
    if suffix in _PRIVATE_KEY_SUFFIXES:
        return True
    if suffix in _SECRET_CONFIG_SUFFIXES and _SECRET_STEM_RE.search(path.stem.lower()):
        return True
    return False


_UNPINNED_NPM_TAGS = frozenset({"latest", "next", "canary", "beta", "alpha", "rc", "nightly", "dev"})


def _scan_hidden_unicode_codepoints(text: str) -> tuple[int, list[str]]:
    """Detect invisible bidi, zero-width, and Unicode Tag smuggling chars (ignoring leading BOM)."""
    count = 0
    found: set[int] = set()
    for idx, ch in enumerate(text):
        cp = ord(ch)
        if cp == 0xFEFF:
            if idx == 0:
                continue
            count += 1
            found.add(cp)
        elif (
            0x202A <= cp <= 0x202E
            or 0x2066 <= cp <= 0x2069
            or cp in (0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x2060)
            or 0xE0000 <= cp <= 0xE007F
        ):
            count += 1
            found.add(cp)
    return count, [f"U+{cp:04X}" for cp in sorted(found)[:8]]


def _doctor_check_hidden_unicode_file(
    path: Path, auth_root: Path, prof: str, ws: Path, home: Path, emit: Callable[[dict[str, Any]], None]
) -> None:
    if not _is_contained_non_symlink(path, auth_root):
        return
    try:
        st = path.stat()
        if st.st_size <= 0 or st.st_size > 262_144:
            return
        raw = path.read_bytes()
    except OSError:
        return
    if b"\x00" in raw:
        return
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return
    count, codepoints = _scan_hidden_unicode_codepoints(text)
    if count > 0:
        emit({
            "code": "hidden_unicode_text",
            "severity": "error",
            "profile": prof,
            "path": _doctor_rel_path(path, ws, home),
            "count": count,
            "codepoints": codepoints,
            "message": f"Detected {count} invisible or bidirectional Unicode control character(s) ({', '.join(codepoints)}).",
            "hint": "Inspect and strip hidden bidi, zero-width, or Unicode Tag characters before trusting this rule or Skill.",
        })


def _is_git_url_pinned(spec: str) -> bool:
    if "#" not in spec:
        return False
    ref = spec.rsplit("#", 1)[1].strip()
    return bool(re.fullmatch(r"[0-9a-fA-F]{40}", ref))


def _is_npm_spec_pinned(spec: str) -> bool:
    s = spec.strip()
    if not s or s.startswith(("./", "../", "/")):
        return True
    if re.match(r"^(?:git\+)?https?://|^github:|^git@", s):
        return _is_git_url_pinned(s)
    if s.startswith("@"):
        slash = s.find("/")
        if slash == -1:
            return False
        rest = s[slash + 1 :]
        if "@" not in rest:
            return False
        ver = rest.rsplit("@", 1)[1].strip().lower()
        return bool(ver) and ver not in _UNPINNED_NPM_TAGS
    if "@" not in s:
        return False
    ver = s.rsplit("@", 1)[1].strip().lower()
    return bool(ver) and ver not in _UNPINNED_NPM_TAGS


def _is_python_spec_pinned(spec: str) -> bool:
    s = spec.strip()
    if not s or s.startswith(("./", "../", "/")):
        return True
    if re.match(r"^(?:git\+)?https?://", s):
        return _is_git_url_pinned(s)
    if "==" in s:
        ver = s.split("==", 1)[1].strip()
        return bool(ver) and "*" not in ver
    if "@" in s:
        ver = s.rsplit("@", 1)[1].strip()
        if re.match(r"^(?:git\+)?https?://", ver, re.I):
            return _is_git_url_pinned(ver)
        return bool(ver) and ver.lower() not in _UNPINNED_NPM_TAGS
    return False


def _extract_unpinned_mcp_packages(command: str | None, args: list[str]) -> list[str]:
    if not command:
        return []
    base = Path(command.strip()).name.lower()
    for ext in (".cmd", ".exe", ".bat", ".ps1"):
        if base.endswith(ext):
            base = base[: -len(ext)]
    rest = [str(a) for a in args]
    runner: str | None = None
    if base in ("npx", "pnpx", "bunx"):
        runner = "npm"
    elif base == "pnpm" and rest and rest[0] == "dlx":
        runner = "npm"
        rest = rest[1:]
    elif base == "uvx":
        runner = "python"
    elif base == "pipx" and rest and rest[0] == "run":
        runner = "python"
        rest = rest[1:]
    else:
        return []

    check_fn = _is_npm_spec_pinned if runner == "npm" else _is_python_spec_pinned
    pkg_specs: list[str] = []
    skip_next = False
    value_flags = {"-c", "--call", "--python", "--index-url", "--extra-index-url", "--registry", "--cache"}
    pkg_flags = {"-p", "--package", "--from", "--with"}
    take_pkg_next = False
    found_positional = False
    for tok in rest:
        if skip_next:
            skip_next = False
            continue
        if take_pkg_next:
            take_pkg_next = False
            pkg_specs.append(tok)
            continue
        if tok == "--":
            break
        if tok in pkg_flags:
            take_pkg_next = True
            continue
        if any(tok.startswith(f + "=") for f in pkg_flags):
            pkg_specs.append(tok.split("=", 1)[1])
            continue
        if tok in value_flags:
            skip_next = True
            continue
        if tok.startswith("-"):
            continue
        if not found_positional:
            found_positional = True
            pkg_specs.append(tok)
            break
    return [spec for spec in pkg_specs if spec and not check_fn(spec)]


def _doctor_add_finding_key(finding: dict[str, Any]) -> tuple[str, str, str, str, str]:
    return (
        str(finding.get("code", "")),
        str(finding.get("path", "")),
        str(finding.get("server", "")),
        str(finding.get("package", "")),
        str(finding.get("pattern", "")),
    )


def _doctor_finding_fingerprint(finding: dict[str, Any]) -> str:
    """Compute a deterministic, zero-secret SHA-256 fingerprint for a doctor finding."""
    norm_path = str(finding.get("path", "")).replace("\\", "/")
    canonical = json.dumps(
        [
            str(finding.get("code", "")),
            str(finding.get("severity", "")),
            str(finding.get("profile", "")),
            norm_path,
            str(finding.get("server", "")),
            str(finding.get("package", "")),
            str(finding.get("pattern", "")),
        ],
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_MAX_BASELINE_BYTES = 5 * 1024 * 1024


def _resolve_baseline_path(raw: str, ws: Path, *, for_write: bool) -> Path:
    if "\x00" in raw or "\n" in raw or "\r" in raw or not raw.strip():
        raise SafetyRefusalError("unsafe_baseline_path", "Baseline path must be a non-empty single-line path without NUL bytes.")
    p = Path(raw).expanduser()
    if ".." in p.parts:
        raise SafetyRefusalError("unsafe_baseline_path", "Baseline path must not contain '..' traversal segments.")
    if not p.is_absolute() and (p.drive or p.root):
        raise SafetyRefusalError("unsafe_baseline_path", "Drive-relative or rooted-non-absolute baseline paths are not allowed.")
    is_rel = not p.is_absolute()
    target = (ws / p) if is_rel else p
    if target.is_symlink():
        raise SafetyRefusalError("unsafe_baseline_path", "Baseline path must not be a symlink.")
    ws_res = ws.resolve()
    if is_rel:
        cur = ws
        for part in p.parts:
            cur = cur / part
            if cur.is_symlink():
                raise SafetyRefusalError("unsafe_baseline_path", "Baseline path traverses a symlink inside workspace.")
        try:
            target.resolve(strict=False).relative_to(ws_res)
        except ValueError as exc:
            raise SafetyRefusalError("unsafe_baseline_path", "Relative baseline path must stay inside the workspace.") from exc
    else:
        probe = target
        while probe != Path(probe.anchor):
            if probe.is_symlink() and probe.parent != Path(probe.anchor):
                raise SafetyRefusalError("unsafe_baseline_path", "Absolute baseline path must not traverse a symlink.")
            probe = probe.parent
        # If targeting inside workspace, also enforce every workspace-relative segment has no symlink.
        for ws_cand in (ws, ws_res):
            if target.is_relative_to(ws_cand):
                cur = ws_cand
                for part in target.relative_to(ws_cand).parts:
                    cur = cur / part
                    if cur.is_symlink():
                        raise SafetyRefusalError("unsafe_baseline_path", "Baseline path traverses a symlink inside workspace.")
    if for_write:
        if target.exists() and target.is_dir():
            raise SafetyRefusalError("unsafe_baseline_path", "Baseline output path cannot be a directory.")
    else:
        if not target.is_file():
            raise SafetyRefusalError("invalid_baseline", f"Baseline file not found: {raw}")
    return target


def _load_doctor_baseline(path: Path) -> set[str]:
    try:
        st = path.stat()
        if st.st_size > _MAX_BASELINE_BYTES:
            raise SafetyRefusalError("invalid_baseline", "Doctor baseline file exceeds maximum allowed size.")
        raw = json.loads(path.read_text(encoding="utf-8"))
    except SafetyRefusalError:
        raise
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise SafetyRefusalError("invalid_baseline", "Failed to read or parse doctor baseline JSON.") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("fingerprints"), list):
        raise SafetyRefusalError("invalid_baseline", "Doctor baseline JSON must contain a 'fingerprints' list.")
    fps: set[str] = set()
    for entry in raw["fingerprints"]:
        if isinstance(entry, str) and _SHA256_HEX_RE.fullmatch(entry):
            fps.add(entry)
        elif isinstance(entry, dict) and isinstance(entry.get("fingerprint"), str) and _SHA256_HEX_RE.fullmatch(entry["fingerprint"]):
            fps.add(entry["fingerprint"])
        else:
            raise SafetyRefusalError("invalid_baseline", "Doctor baseline contains an invalid SHA-256 fingerprint entry.")
    return fps


def _write_doctor_baseline(path: Path, findings: list[dict[str, Any]]) -> int:
    entries: dict[str, dict[str, str]] = {}
    for f in findings:
        fp = _doctor_finding_fingerprint(f)
        entries[fp] = {
            "fingerprint": fp,
            "code": str(f.get("code", "")),
            "severity": str(f.get("severity", "")),
            "path": str(f.get("path", "")).replace("\\", "/"),
        }
    ordered = sorted(entries.values(), key=lambda e: (e["code"], e["path"], e["fingerprint"]))
    doc = {
        "schema_version": SCHEMA_VERSION,
        "tool": "agent-skills-setup",
        "fingerprints": ordered,
    }
    data = (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    atomic_write_bytes(path, data, mode=0o644)
    return len(ordered)


def _parse_ignore_codes(raw_values: list[str] | None) -> set[str]:
    codes: set[str] = set()
    for raw in raw_values or []:
        for tok in raw.split(","):
            t = tok.strip()
            if t:
                codes.add(t)
    return codes


def cmd_doctor(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    _require_nonempty_csv(args.profiles, code="invalid_profiles", message="Specify one or more profile names or 'all' for --profiles.")
    ws, home = _resolve_ws_home(args)
    scope = args.scope
    raw_p = (args.profiles or "all").strip()
    target_profiles = list(CANONICAL_PROFILES) if raw_p.lower() == "all" else list(dict.fromkeys(resolve_profile(x) for x in raw_p.split(",") if x.strip()))
    findings: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str, str, str, str]] = set()

    def _add(finding: dict[str, Any]) -> None:
        key = _doctor_add_finding_key(finding)
        if key not in seen_keys:
            seen_keys.add(key)
            findings.append(finding)

    # (a) git_tracked_secret
    tracked_files: list[Path] = []
    if (ws / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "ls-files", "-z"],
                cwd=str(ws),
                capture_output=True,
                text=False,
                timeout=10,
                check=False,
            )
            if proc.returncode == 0:
                for raw_p in proc.stdout.split(b"\x00"):
                    if not raw_p:
                        continue
                    rel_s = raw_p.decode("utf-8", errors="surrogateescape")
                    cand = ws / rel_s
                    if cand.is_file():
                        tracked_files.append(cand)
        except OSError:
            pass
    for tf in tracked_files[:512]:
        is_sec = _doctor_is_secret_bearing_file(tf)
        if not is_sec and tf.suffix.lower() in (".json", ".jsonc", ".toml", ".yaml", ".yml"):
            try:
                txt = tf.read_text(encoding="utf-8", errors="ignore")[:4096]
                is_sec = bool(SECRET_VALUE_RE.search(txt) or INLINE_SECRET_RE.search(txt))
            except OSError:
                is_sec = False
        if is_sec:
            try:
                dig = sha256_bytes(tf.read_bytes())[:8]
            except OSError:
                dig = sha256_prefix(str(tf))
            _add({
                "code": "git_tracked_secret",
                "severity": "error",
                "path": _doctor_rel_path(tf, ws, home),
                "digest_prefix": dig,
            })

    # (b) broken_symlink, (c) malformed_config, (d) invalid_skill, (e) permissive_secret_file
    active_profiles: list[str] = []
    for prof in target_profiles:
        pp = get_profile_paths(prof, ws, home)
        dirs_to_scan: list[Path] = []
        files_to_check: list[Path] = []
        skill_dirs: list[Path] = []
        if scope in ("project", "all"):
            for d in (pp.proj_skills, pp.proj_rules, pp.proj_cmds, pp.proj_agents, pp.proj_hooks):
                if d is not None:
                    dirs_to_scan.append(d)
            if pp.proj_skills is not None:
                skill_dirs.append(pp.proj_skills)
            if pp.proj_mcp is not None:
                files_to_check.append(pp.proj_mcp)
            if pp.proj_hooks is not None:
                files_to_check.append(pp.proj_hooks)
        if scope in ("user", "all"):
            for d in (pp.user_skills, pp.user_rules, pp.user_cmds, pp.user_agents, pp.user_hooks):
                if d is not None:
                    dirs_to_scan.append(d)
            if pp.user_skills is not None:
                skill_dirs.append(pp.user_skills)
            if pp.user_mcp is not None:
                files_to_check.append(pp.user_mcp)
            if pp.user_hooks is not None:
                files_to_check.append(pp.user_hooks)
        local_findings: list[dict[str, Any]] = []
        for d in dirs_to_scan:
            _doctor_scan_broken_symlinks(d, ws, home, local_findings)
        for f in files_to_check:
            _doctor_check_malformed_config(f, ws, home, local_findings)
        _doctor_check_dangerous_permissions_and_hooks(prof, pp, ws, home, scope, local_findings)
        for lf in local_findings:
            _add(lf)
        for sdir in skill_dirs:
            if not sdir.is_dir():
                continue
            try:
                subdirs = sorted(sdir.iterdir())
            except OSError:
                continue
            for sub in subdirs[:128]:
                if sub.name.startswith(".") or not sub.is_dir():
                    continue
                skill_md = sub / "SKILL.md"
                if not skill_md.is_file() or not _doctor_has_frontmatter_name_desc(skill_md):
                    _add({
                        "code": "invalid_skill",
                        "severity": "warning",
                        "profile": prof,
                        "path": _doctor_rel_path(sub, ws, home),
                    })
        try:
            inv = discover_profile(prof, ws, home, scope, set(ALL_CATEGORIES))
        except (json.JSONDecodeError, tomllib.TOMLDecodeError, UnicodeDecodeError, ValueError, SafetyRefusalError):
            inv = None
        if inv is not None:
            if inv.has_any():
                active_profiles.append(inv.profile)
            for rule in inv.rules:
                if rule.source_path and rule.source_path.is_file():
                    rroot = pp.contained_root(rule.source_path, rule.scope, ws, home)
                    _doctor_check_hidden_unicode_file(rule.source_path, rroot, inv.profile, ws, home, _add)
            for skill in inv.skills:
                sk_md = skill.directory / "SKILL.md"
                if sk_md.is_file():
                    sroot = skill.auth_root or pp.contained_root(sk_md, skill.scope, ws, home)
                    _doctor_check_hidden_unicode_file(sk_md, sroot, inv.profile, ws, home, _add)
            for mcp_scope in ("project", "user"):
                mcp_path = pp.proj_mcp if mcp_scope == "project" else pp.user_mcp
                if mcp_path is None or not mcp_path.is_file():
                    continue
                rel_mcp = _doctor_rel_path(mcp_path, ws, home)
                for srv in inv.mcp_servers.get(mcp_scope, []):
                    if srv.transport != "stdio":
                        continue
                    cmd_str = " ".join([srv.command, *srv.args]).strip()
                    mcp_pipe_hits: list[dict[str, Any]] = []
                    _doctor_emit_remote_shell_pipes(
                        _detect_remote_shell_pipe(cmd_str),
                        prof=inv.profile,
                        path=mcp_path,
                        ws=ws,
                        home=home,
                        findings=mcp_pipe_hits,
                        server=srv.name,
                    )
                    for mph in mcp_pipe_hits:
                        _add(mph)
                    for unpinned in _extract_unpinned_mcp_packages(srv.command, srv.args):
                        _add({
                            "code": "unpinned_package_exec",
                            "severity": "warning",
                            "profile": inv.profile,
                            "path": rel_mcp,
                            "server": srv.name,
                            "package": unpinned,
                            "message": f"MCP server '{srv.name}' invokes unpinned dynamic package '{unpinned}'.",
                            "hint": "Pin an exact version (e.g. pkg@1.2.3 or pkg==1.2.3) to avoid supply-chain rug pulls.",
                        })
            for ef in inv.env_files:
                if os.name != "nt" and ef.path.is_file() and _doctor_is_secret_bearing_file(ef.path):
                    try:
                        mode = stat.S_IMODE(ef.path.stat().st_mode)
                    except OSError:
                        continue
                    if mode & 0o077:
                        _add({
                            "code": "permissive_secret_file",
                            "severity": "warning",
                            "profile": inv.profile,
                            "path": _doctor_rel_path(ef.path, ws, home),
                            "mode": oct(mode),
                        })
        elif any(p.exists() for p in files_to_check):
            active_profiles.append(prof)

    # Also check workspace root .env* for permissive_secret_file
    if os.name != "nt" and ws.is_dir():
        try:
            ws_entries = sorted(ws.iterdir())
        except OSError:
            ws_entries = []
        for entry in ws_entries[:128]:
            if entry.is_file() and _doctor_is_secret_bearing_file(entry):
                try:
                    mode = stat.S_IMODE(entry.stat().st_mode)
                except OSError:
                    continue
                if mode & 0o077:
                    _add({
                        "code": "permissive_secret_file",
                        "severity": "warning",
                        "path": _doctor_rel_path(entry, ws, home),
                        "mode": oct(mode),
                    })

    # Check workspace .vscode/tasks.json for remote download-and-execute shell pipes
    if scope in ("project", "all"):
        vscode_tasks = ws / ".vscode" / "tasks.json"
        if _is_contained_non_symlink(vscode_tasks, ws):
            tasks_data = _load_json_dict_readonly(vscode_tasks, ws)
            if tasks_data:
                task_hits: list[dict[str, Any]] = []
                _doctor_emit_remote_shell_pipes(
                    _scan_obj_for_remote_shell_pipe(tasks_data),
                    prof="vscode",
                    path=vscode_tasks,
                    ws=ws,
                    home=home,
                    findings=task_hits,
                )
                for th in task_hits:
                    _add(th)

    # (f) multi_ide_drift_hint
    unique_active = sorted(dict.fromkeys(active_profiles))
    if len(unique_active) >= 2:
        p1, p2 = unique_active[0], unique_active[1]
        _add({
            "code": "multi_ide_drift_hint",
            "severity": "info",
            "profiles": unique_active,
            "suggestion": f"diff --source {p1} --target {p2}",
        })

    # Apply --ignore-code and --baseline filters (and optional --write-baseline)
    ignore_codes = _parse_ignore_codes(getattr(args, "ignore_code", None))
    suppressed_count = 0
    if ignore_codes:
        filtered: list[dict[str, Any]] = []
        for f in findings:
            if str(f.get("code", "")) in ignore_codes:
                suppressed_count += 1
            else:
                filtered.append(f)
        findings = filtered

    write_baseline_raw = getattr(args, "write_baseline", None)
    baseline_written: str | None = None
    if write_baseline_raw:
        wb_path = _resolve_baseline_path(write_baseline_raw, ws, for_write=True)
        _write_doctor_baseline(wb_path, findings)
        baseline_written = _doctor_rel_path(wb_path, ws, home)

    baseline_raw = getattr(args, "baseline", None)
    baselined_count = 0
    if baseline_raw:
        bl_path = _resolve_baseline_path(baseline_raw, ws, for_write=False)
        baseline_fps = _load_doctor_baseline(bl_path)
        remaining: list[dict[str, Any]] = []
        for f in findings:
            if _doctor_finding_fingerprint(f) in baseline_fps:
                baselined_count += 1
            else:
                remaining.append(f)
        findings = remaining

    counts = {
        "error": sum(1 for f in findings if f.get("severity") == "error"),
        "warning": sum(1 for f in findings if f.get("severity") == "warning"),
        "info": sum(1 for f in findings if f.get("severity") == "info"),
    }
    fail_on = getattr(args, "fail_on", None)
    fail_on_issues = bool(getattr(args, "fail_on_issues", False))
    if fail_on == "warning":
        should_fail = (counts["error"] + counts["warning"]) > 0
    elif fail_on == "error" or fail_on_issues:
        should_fail = counts["error"] > 0
    else:
        should_fail = False

    healthy = (counts["error"] + counts["warning"]) == 0 if fail_on == "warning" else counts["error"] == 0
    payload: dict[str, Any] = {
        "ok": True,
        "subcommand": "doctor",
        "schema_version": SCHEMA_VERSION,
        "workspace": str(ws),
        "home": str(home),
        "scope": scope,
        "profiles_checked": len(target_profiles),
        "active_profiles": unique_active,
        "healthy": healthy,
        "counts": counts,
        "suppressed_count": suppressed_count,
        "baselined_count": baselined_count,
        "findings": ([] if getattr(args, "summary", False) else findings),
        "findings_total": len(findings),
    }
    if baseline_written is not None:
        payload["baseline_written"] = baseline_written
    code = 4 if should_fail else 0
    return payload, code


def cmd_inspect(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    if getattr(args, "list_profiles", False):
        return _list_profiles_payload("inspect"), 0
    _require_nonempty_csv(args.profiles, code="invalid_profiles", message="Specify one or more profile names or 'all' for --profiles.")
    _require_nonempty_csv(args.categories, code="invalid_categories", message="Specify one or more category names or 'all' for --categories.")
    ws, home = _resolve_ws_home(args)
    invs = select_profiles(args.profiles, ws, home, args.scope, parse_categories(args.categories))
    profiles_out = []
    totals_by_cat: dict[str, int] = {}
    for inv in invs:
        mcp_items = [
            {"name": s.name, "scope": sc, "transport": s.transport, "has_secrets": s.secret_summary()[0], "secrets": s.secret_summary()[1], "stripped_grants": s.stripped_grants}
            for sc in ("project", "user") for s in inv.mcp_servers[sc]
        ]
        other_counts: dict[str, int] = {}
        for d in inv.doc_items:
            other_counts[d.category] = other_counts.get(d.category, 0) + 1
        counts = {"instructions": len(inv.rules), "skills": len(inv.skills), "mcp": len(mcp_items), "env_secrets": len(inv.env_files), **other_counts, "excluded": len(inv.excluded)}
        for k, v in counts.items():
            if k != "excluded":
                totals_by_cat[k] = totals_by_cat.get(k, 0) + v
        if getattr(args, "summary", False):
            secret_keys = [
                *[f"mcp:{m['name']}:{s['name']}" for m in mcp_items for s in m["secrets"]],
                *[f"env:{e.name}:{s['name']}" for e in inv.env_files for s in e.secrets],
                *[f"{d.category}:{d.name}:{s['name']}" for d in inv.doc_items for s in d.secrets],
            ]
            profiles_out.append({"profile": inv.profile, "counts": counts, "secret_keys": secret_keys})
            continue
        other_items = [
            {
                "category": d.category, "name": d.name, "scope": d.scope, "source": logical_path_str(d.path, ws, home),
                **({"subkind": d.subkind} if d.subkind else {}),
                **({"has_secrets": True, "secrets": d.secrets} if d.secrets else {}),
            }
            for d in inv.doc_items
        ]
        profiles_out.append({
            "profile": inv.profile, "counts": counts,
            "instructions": [{"id": r.slug, "scope": r.scope, "kind": r.kind, "globs": r.globs, "source": logical_path_str(r.source_path, ws, home)} for r in inv.rules],
            "skills": [{"name": s.name, "scope": s.scope, "sha256_prefix": s.digest[:8], "source": logical_path_str(s.directory, ws, home)} for s in inv.skills],
            "mcp": mcp_items, "other_items": other_items,
            "env_secrets": [{"file": e.name, "scope": e.scope, "has_secrets": bool(e.secrets), "secrets": e.secrets} for e in inv.env_files],
            "excluded": inv.excluded,
        })
    return {"ok": True, "command": "inspect", "version": SCHEMA_VERSION, "scope": args.scope, "totals": {"profiles": len(profiles_out), "by_category": totals_by_cat}, "profiles": profiles_out}, 0


_CANONICAL_HOOK_EVENT_MAP: dict[str, list[str]] = {
    "PreToolUse": ["beforeShellExecution", "beforeMCPExecution", "PreToolUse"],
    "PostToolUse": ["afterFileEdit", "afterShellExecution", "PostToolUse"],
    "Stop": ["stop", "Stop"],
    "SessionStart": ["SessionStart", "sessionStart"],
    "UserPromptSubmit": ["beforeSubmitPrompt", "UserPromptSubmit"],
}
_HOOK_PROFILES_WITH_PREVIEW = frozenset({"claude-code", "cursor", "antigravity", "kiro"})


def _extract_hook_event_keys(obj: Any) -> list[str]:
    events: list[str] = []
    seen: set[str] = set()

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if k in _CANONICAL_HOOK_EVENT_MAP or k in {
                    "beforeShellExecution", "beforeMCPExecution", "afterFileEdit",
                    "afterShellExecution", "stop", "sessionStart", "beforeSubmitPrompt",
                }:
                    if k not in seen:
                        seen.add(k)
                        events.append(k)
                _walk(v)
        elif isinstance(node, list):
            for item in node:
                _walk(item)

    _walk(obj)
    return events


def _preview_cross_ide_hook_mapping(
    raw_bytes: bytes, src_profile: str | None, dst_profile: str | None,
) -> dict[str, Any]:
    src = (src_profile or "").strip().lower()
    dst = (dst_profile or "").strip().lower()
    if src not in _HOOK_PROFILES_WITH_PREVIEW and dst not in _HOOK_PROFILES_WITH_PREVIEW:
        return {}
    try:
        text = raw_bytes.decode("utf-8", errors="strict")
        parsed = load_jsonc(text)
    except Exception:
        return {}
    if not isinstance(parsed, dict):
        return {}
    raw_events = _extract_hook_event_keys(parsed)
    if not raw_events:
        return {}
    mapped: dict[str, list[str]] = {}
    reverse_lookup: dict[str, str] = {}
    for canon, variants in _CANONICAL_HOOK_EVENT_MAP.items():
        for v in variants:
            reverse_lookup[v.lower()] = canon
    for ev in raw_events:
        canon = reverse_lookup.get(ev.lower(), ev)
        targets = _CANONICAL_HOOK_EVENT_MAP.get(canon, [ev])
        if dst == "cursor":
            chosen = [t for t in targets if t != canon] or targets
        elif dst == "claude-code":
            chosen = [canon]
        else:
            chosen = targets
        mapped[ev] = chosen
    return {"source_profile": src, "target_profile": dst, "events": mapped}


def _fingerprint_value(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hmac.new(_SECRET_FINGERPRINT_KEY, raw, hashlib.sha256).hexdigest()[:8]


def _inventory_comparable_entries(
    inv: ProfileInventory, scope: str, wanted_cats: set[str],
) -> dict[str, dict[str, str]]:
    entries: dict[str, dict[str, str]] = {cat: {} for cat in wanted_cats}
    if "instructions" in wanted_cats:
        for r in inv.rules:
            if scope != "all" and r.scope != scope:
                continue
            key = f"{r.scope}:{r.slug}"
            body_digest = hashlib.sha256(r.body.strip().encode("utf-8")).hexdigest()[:16]
            entries["instructions"][key] = _fingerprint_value({
                "kind": r.kind, "globs": r.globs, "description": r.description.strip(),
                "is_override": r.is_override, "digest": body_digest,
            })
    if "skills" in wanted_cats:
        for s in inv.skills:
            if scope != "all" and s.scope != scope:
                continue
            key = f"{s.scope}:{s.name}"
            entries["skills"][key] = s.digest[:8]
    if "mcp" in wanted_cats:
        for sc in ("project", "user"):
            if scope != "all" and sc != scope:
                continue
            for srv in inv.mcp_servers.get(sc, []):
                has_sec, sec_list = srv.secret_summary()
                sec_names = sorted(x.get("name", "") for x in sec_list if isinstance(x, dict))
                key = f"{sc}:{srv.name}"
                entries["mcp"][key] = _fingerprint_value({
                    "transport": srv.transport,
                    "command": srv.command,
                    "args": srv.args,
                    "url": srv.url,
                    "cwd": srv.cwd,
                    "env_digests": {
                        k: hmac.new(_SECRET_FINGERPRINT_KEY, str(v).encode("utf-8"), hashlib.sha256).hexdigest()[:16]
                        for k, v in sorted(srv.env.items())
                    },
                    "header_digests": {
                        k: hmac.new(_SECRET_FINGERPRINT_KEY, str(v).encode("utf-8"), hashlib.sha256).hexdigest()[:16]
                        for k, v in sorted(srv.headers.items())
                    },
                    "disabled": srv.disabled,
                    "timeout": srv.timeout,
                    "startup_timeout_sec": srv.startup_timeout_sec,
                    "tool_timeout_sec": srv.tool_timeout_sec,
                    "tool_allow": sorted(srv.tool_allow),
                    "tool_deny": sorted(srv.tool_deny),
                    "knob_only": srv.knob_only,
                    "stripped_grants": sorted(srv.stripped_grants),
                    "secret_names": sec_names,
                    "has_secrets": has_sec,
                })
    if "env_secrets" in wanted_cats:
        for env in inv.env_files:
            if scope != "all" and env.scope != scope:
                continue
            sec_names = sorted(x.get("name", "") for x in env.secrets if isinstance(x, dict))
            key = f"{env.scope}:{env.name}"
            entries["env_secrets"][key] = _fingerprint_value({
                "digest": hmac.new(_SECRET_FINGERPRINT_KEY, env.raw_text.encode("utf-8"), hashlib.sha256).hexdigest()[:16],
                "secret_names": sec_names,
                "has_secrets": bool(env.secrets),
            })
    for doc in inv.doc_items:
        if doc.category not in wanted_cats:
            continue
        if scope != "all" and doc.scope != scope:
            continue
        key = f"{doc.scope}:{doc.name}"
        sec_names = sorted(x.get("name", "") for x in doc.secrets if isinstance(x, dict))
        doc_digest = hashlib.sha256(doc.content).hexdigest()[:16]
        entries[doc.category][key] = _fingerprint_value({
            "subkind": doc.subkind, "digest": doc_digest,
            "secret_names": sec_names, "has_secrets": bool(doc.secrets),
        })
    return entries


def cmd_diff(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    src_raw = _require_nonempty_csv(args.source, code="invalid_source", message="Specify a source profile for --source.")
    src_tokens = [t.strip() for t in src_raw.split(",") if t.strip()]
    if len(src_tokens) != 1:
        raise SafetyRefusalError("invalid_source", "Specify exactly one profile name for --source.")
    src_prof = resolve_profile(src_tokens[0])

    tgt_raw = _require_nonempty_csv(args.target, code="invalid_target", message="Specify one or more target profiles for --target.")
    tgt_tokens = [t.strip() for t in tgt_raw.split(",") if t.strip()]
    if not tgt_tokens:
        raise SafetyRefusalError("invalid_target", "Specify one or more target profiles for --target.")
    tgt_profs = list(dict.fromkeys(resolve_profile(t) for t in tgt_tokens))

    _require_nonempty_csv(args.categories, code="invalid_categories", message="Specify one or more category names or 'all' for --categories.")
    wanted_cats = parse_categories(args.categories)

    ws, home = _resolve_ws_home(args)
    src_inv = discover_profile(src_prof, ws, home, args.scope, wanted_cats)
    src_entries = _inventory_comparable_entries(src_inv, args.scope, wanted_cats)

    targets_out: list[dict[str, Any]] = []
    any_drift = False
    for tp in tgt_profs:
        tgt_inv = discover_profile(tp, ws, home, args.scope, wanted_cats)
        tgt_entries = _inventory_comparable_entries(tgt_inv, args.scope, wanted_cats)
        counts = {"only_in_source": 0, "only_in_target": 0, "diverged": 0, "identical": 0}
        by_cat: dict[str, dict[str, list[str]]] = {}
        for cat in sorted(wanted_cats):
            s_map = src_entries.get(cat, {})
            t_map = tgt_entries.get(cat, {})
            only_src = sorted(k for k in s_map if k not in t_map)
            only_tgt = sorted(k for k in t_map if k not in s_map)
            diverged = sorted(k for k in s_map.keys() & t_map.keys() if s_map[k] != t_map[k])
            identical = sorted(k for k in s_map.keys() & t_map.keys() if s_map[k] == t_map[k])
            counts["only_in_source"] += len(only_src)
            counts["only_in_target"] += len(only_tgt)
            counts["diverged"] += len(diverged)
            counts["identical"] += len(identical)
            by_cat[cat] = {
                "only_in_source": only_src,
                "only_in_target": only_tgt,
                "diverged": diverged,
                "identical": identical,
            }
        drifted = (counts["only_in_source"] > 0) or (counts["diverged"] > 0)
        if drifted:
            any_drift = True
        if getattr(args, "summary", False):
            targets_out.append({"profile": tp, "drifted": drifted, "counts": counts})
        else:
            targets_out.append({
                "profile": tp,
                "drifted": drifted,
                "counts": counts,
                "only_in_source": [f"{c}:{k}" for c, d in by_cat.items() for k in d["only_in_source"]],
                "only_in_target": [f"{c}:{k}" for c, d in by_cat.items() for k in d["only_in_target"]],
                "diverged": [f"{c}:{k}" for c, d in by_cat.items() for k in d["diverged"]],
                "identical": [f"{c}:{k}" for c, d in by_cat.items() for k in d["identical"]],
                "by_category": by_cat,
            })

    payload = {
        "ok": True,
        "command": "diff",
        "version": SCHEMA_VERSION,
        "fingerprint_mode": "ephemeral_hmac_sha256",
        "source": src_prof,
        "scope": args.scope,
        "categories": sorted(wanted_cats),
        "drifted": any_drift,
        "targets": targets_out,
    }
    code = 3 if (getattr(args, "fail_on_drift", False) and any_drift) else 0
    return payload, code


def _collect_unique_exclusions(invs: Iterable[ProfileInventory]) -> list[dict[str, str]]:
    excluded_all: list[dict[str, str]] = []
    seen_ex: set[str] = set()
    for inv in invs:
        for ex in inv.excluded:
            if ex["path"] not in seen_ex:
                seen_ex.add(ex["path"])
                excluded_all.append(ex)
    return excluded_all


def _apply_grouped_candidates(
    items: Iterable[Any], *, key_fn: Callable[[Any], Any], eq_fn: Callable[[Any, Any], bool],
    conflict_fn: Callable[[Any], dict[str, Any]], apply_fn: Callable[[Any], dict[str, Any]],
    target_profile: str, out_actions: list[dict[str, Any]],
) -> None:
    groups: dict[Any, list[Any]] = {}
    for item in items:
        groups.setdefault(key_fn(item), []).append(item)
    for cands in groups.values():
        first = cands[0]
        res = conflict_fn(first) if any(not eq_fn(first, other) for other in cands[1:]) else apply_fn(first)
        res["target_profile"] = target_profile
        out_actions.append(res)


def execute_inventories_to_targets(
    invs: list[ProfileInventory], target_profiles: list[str], *, workspace: Path, home: Path, scope: str,
    redact_secrets: bool, activate_hooks: bool, allow_broaden_scope: bool, allow_git_tracked_secrets: bool,
    strict_conflicts: bool, backup_dir: Path | None, dry_run: bool, is_bundle_import: bool = False,
    backup_manager: BackupManager | None = None,
) -> tuple[dict[str, Any], int]:
    product_roots = configured_product_roots([*target_profiles, *(inv.profile for inv in invs)], workspace, home)
    backups = backup_manager or BackupManager(backup_dir, home=home, workspace=workspace, dry_run=dry_run, product_roots=product_roots)
    warnings: list[dict[str, Any]] = []
    actions: list[dict[str, Any]] = []
    excluded_all = _collect_unique_exclusions(invs)

    for tprof in target_profiles:
        tpp = get_profile_paths(tprof, workspace, home)
        active = invs if is_bundle_import else ([i for i in invs if i.profile != tprof] if len(invs) > 1 else invs)

        _apply_grouped_candidates(
            (r for inv in active for r in inv.rules),
            key_fn=lambda r: (r.scope, r.kind, r.slug),
            eq_fn=lambda a, b: (
                a.body.strip() == b.body.strip()
                and a.globs == b.globs
                and a.description.strip() == b.description.strip()
                and a.is_override == b.is_override
            ),
            conflict_fn=lambda r: act("instructions", r.slug, "conflict", reason="conflicting_rules_across_sources"),
            apply_fn=lambda r: apply_rule_to_target(
                r, tpp, workspace=workspace, home=home, allow_broaden_scope=allow_broaden_scope,
                redact_secrets=redact_secrets, allow_git_tracked_secrets=allow_git_tracked_secrets,
                backups=backups, warnings=warnings, dry_run=dry_run,
            ),
            target_profile=tprof, out_actions=actions,
        )

        _apply_grouped_candidates(
            (s for inv in active for s in inv.skills),
            key_fn=lambda s: (s.scope, s.name),
            eq_fn=lambda a, b: a.digest == b.digest,
            conflict_fn=lambda s: act("skills", s.name, "conflict", reason="conflicting_skill_variants_across_sources"),
            apply_fn=lambda s: apply_skill_to_target(s, tpp, workspace=workspace, home=home, allow_git_tracked_secrets=allow_git_tracked_secrets, backups=backups, warnings=warnings, dry_run=dry_run, redact_secrets=redact_secrets),
            target_profile=tprof, out_actions=actions,
        )

        for msc in ("project", "user"):
            if scope not in (msc, "all") or not (in_mcp := [srv for inv in active for srv in inv.mcp_servers[msc]]):
                continue
            dmp, dmk, dms = (tpp.proj_mcp, tpp.proj_mcp_key, tpp.proj_mcp_style) if msc == "project" else (tpp.user_mcp, tpp.user_mcp_key, tpp.user_mcp_style)
            if dmp is None:
                if msc == "project" and tpp.user_mcp is not None and scope == "all":
                    dmp, dmk, dms = tpp.user_mcp, tpp.user_mcp_key, tpp.user_mcp_style
                    warnings.append({"code": "mcp_routed_to_user_scope", "profile": tprof, "message": f"{tprof} stores MCP at user scope ({dmp.name}); merged there."})
                else:
                    for srv in in_mcp:
                        hs, sl = srv.secret_summary()
                        actions.append(act("mcp", srv.name, "deferred", target_profile=tprof, reason=f"{tprof} has no verified {msc}-scope MCP file", has_secrets=hs, secrets=sl))
                    continue
            for r in apply_mcp_servers_to_file(
                in_mcp, dst_path=dmp, dst_key_path=dmk, dst_style=dms, dst_fmt="auto", redact_secrets=redact_secrets,
                allow_git_tracked_secrets=allow_git_tracked_secrets, claude_local_fallback_file=(tpp.user_mcp if (tprof == "claude-code" and msc == "project") else None),
                workspace=workspace, auth_root=tpp.contained_root(dmp, "project" if msc == "project" and dmp == tpp.proj_mcp else "user", workspace, home), backups=backups, warnings=warnings, dry_run=dry_run,
            ):
                r["target_profile"] = tprof
                actions.append(r)

        _apply_grouped_candidates(
            (item for inv in active for item in inv.doc_items),
            key_fn=lambda d: (d.category, d.scope, d.name),
            eq_fn=lambda a, b: (a.content, a.executable) == (b.content, b.executable),
            conflict_fn=lambda d: act(d.category, d.name, "conflict", reason="conflicting_documents_across_sources"),
            apply_fn=lambda d: apply_doc_item_to_target(d, tpp, workspace=workspace, home=home, activate_hooks=activate_hooks, redact_secrets=redact_secrets, allow_git_tracked_secrets=allow_git_tracked_secrets, backups=backups, warnings=warnings, dry_run=dry_run),
            target_profile=tprof, out_actions=actions,
        )

    seen_env: set[str] = set()
    for inv in invs:
        for ef in inv.env_files:
            if ef.name in seen_env:
                continue
            seen_env.add(ef.name)
            dst_env = workspace / ef.name
            validate_contained(dst_env, workspace, f"dotenv:{ef.name}")
            out_env, sec_list = parse_dotenv_secrets(ef.raw_text, redact=redact_secrets)
            hs = bool(sec_list) and not redact_secrets
            if dst_env.resolve(strict=False) == ef.path.resolve(strict=False):
                _ensure_private_if_needed(dst_env, has_secrets=hs, dry_run=dry_run)
                actions.append(act("env_secrets", ef.name, "noop", dst_env, has_secrets=hs, secrets=sec_list))
            elif dst_env.exists() and (not dst_env.is_file() or dst_env.read_text(encoding="utf-8") != out_env):
                actions.append(act("env_secrets", ef.name, "conflict", dst_env, has_secrets=bool(sec_list), secrets=sec_list))
            else:
                write_managed_file(dst_env, out_env.encode("utf-8"), has_secrets=hs, allow_git_tracked_secrets=allow_git_tracked_secrets, auth_root=workspace, backups=backups, warnings=warnings, dry_run=dry_run)
                actions.append(act("env_secrets", ef.name, "migrated", dst_env, has_secrets=hs, secrets=sec_list))

    report = _migration_action_report(actions)
    unresolved = report["conflicts"] or report["parked_or_deferred"]
    return {
        "ok": True, "dry_run": dry_run, "redact_secrets": redact_secrets, **report,
        "backups": [str(p) for p in backups.backed_up.values()], "warnings": warnings, "excluded": excluded_all,
        "verification": {"level": "structural_and_syntax_only", "native_ide_runtime": "not-run"},
    }, (3 if (strict_conflicts and unresolved) else 0)


def cmd_migrate(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    ws, home = _resolve_ws_home(args)
    targets = list(dict.fromkeys(resolve_profile(t) for t in args.target.split(",") if t.strip()))
    if not targets:
        raise SafetyRefusalError("invalid_target", "At least one --target profile is required.")
    _require_nonempty_csv(args.source, code="invalid_source", message="Specify a profile name or 'all' for --source.")
    _require_nonempty_csv(args.categories, code="invalid_categories", message="Specify one or more category names or 'all' for --categories.")
    invs = select_profiles(args.source, ws, home, args.scope, parse_categories(args.categories))
    payload, code = execute_inventories_to_targets(
        invs, targets, workspace=ws, home=home, scope=args.scope, redact_secrets=args.redact_secrets,
        activate_hooks=args.activate_hooks, allow_broaden_scope=args.allow_broaden_scope,
        allow_git_tracked_secrets=args.allow_git_tracked_secrets, strict_conflicts=args.strict_conflicts,
        backup_dir=Path(args.backup_dir) if args.backup_dir else None, dry_run=args.dry_run,
    )
    payload["command"], payload["version"] = "migrate", SCHEMA_VERSION
    return payload, code


def _render_transfer_markdown(
    out_dir: Path, invs: list[ProfileInventory], entries: list[dict[str, Any]],
    excluded_all: list[dict[str, str]], by_cat: dict[str, int], *, scope: str, redact_secrets: bool,
) -> bytes:
    rows = [
        "| `{bp}` | `{pr}` / `{sc}` | `{ct}` | {sec} |".format(
            bp=m["bundle_path"], pr=m["profile"], sc=m["scope"], ct=m["category"],
            sec=", ".join(f"`{s['name']}` (`{s['sha256_prefix']}`)" for s in m.get("secrets", [])) or "none",
        )
        for m in entries
    ]
    excl_lines = [f"- `{ex['path']}` ({ex['reason']})" for ex in excluded_all] or [
        "- Chat histories, transcripts, SQLite/LevelDB databases, caches, OAuth cookies, and trust grants."
    ]
    md = [
        "# Context transfer", "",
        "This folder contains reviewed AI coding context, not an installer or auto-run script.",
        "On the destination machine, run `import-device` (or inspect and map manually).",
        "All files in this folder use `0700`/`0600` private permissions; **no raw secret values appear in this document**.", "",
        f"- Schema version: `{SCHEMA_VERSION}`",
        f"- Source profiles: `{', '.join(i.profile for i in invs) or 'none'}`",
        f"- Requested scope: `{scope}`",
        f"- Exported files: `{len(entries)}` ({', '.join(f'{k}={v}' for k, v in sorted(by_cat.items())) or 'none'})",
        f"- Secret policy: `{'redacted (--redact-secrets)' if redact_secrets else 'out-of-band in 0600 files (fingerprinted below)'}`", "",
        "## Restore on new machine", "", "```bash",
        f'python3 "<SKILL_DIR>/scripts/migrate_context.py" import-device --input "{out_dir}" --target same --workspace .',
        "# Add --activate-hooks if you have reviewed hooks/sidecars/rules and want them restored live.",
        "```", "", "## Included items", "",
        "| Bundle file | Profile / Scope | Category | Secret keys (SHA-256[:8] only) |",
        "| --- | --- | --- | --- |", *rows,
        "", "## Excluded non-portable state", "", *excl_lines,
        "", "## Verification", "",
        "- Exported syntax & SHA-256 manifest: verified.",
        "- Destination host discovery & live MCP connection: not-run.", "",
    ]
    return "\n".join(md).encode("utf-8")


def _rule_transfer_leaf(index: int, rule: DiscoveredRule) -> str:
    # Keep the logical source and rule ID in the manifest. Only alias the payload filename.
    leaf = f"{index:02d}-{rule.slug}-{rule.source_path.name}"
    encoded = leaf.encode("utf-8")
    if len(encoded) <= _RULE_LEAF_BYTES:
        try:
            return checked_doc_name(leaf)
        except SafetyRefusalError as exc:
            if exc.code != "invalid_document_path":
                raise
    extension = ".mdc" if rule.source_path.suffix == ".mdc" else ".md"
    return f"{index:02d}-rule-{sha256_bytes(encoded)[:16]}{extension}"


def _stage_inventory_for_export(
    inv: ProfileInventory, *, ws: Path, home: Path, redact_secrets: bool,
    stage: Callable[..., None], excluded_all: list[dict[str, str]], seen_env: set[str],
) -> None:
    prof = inv.profile
    for idx, r in enumerate(inv.rules):
        if reason := rule_deferral(r):
            excluded_all.append({"path": logical_path_str(r.source_path, ws, home), "reason": reason})
            continue
        rule_data, rule_sec, _ = _prepare_resource_bytes(r.body.encode("utf-8"), redact_secrets)
        stage(f"files/{prof}/{r.scope}/instructions/{_rule_transfer_leaf(idx, r)}", rule_data, {
            "profile": prof, "category": "instructions", "scope": r.scope, "id": r.slug,
            "rule_kind": r.kind, "normalized_body": True, "globs": r.globs, "description": r.description,
            "logical_source": logical_path_str(r.source_path, ws, home),
            "has_secrets": rule_sec and not redact_secrets, "secrets": [],
            **({"is_override": True} if r.is_override else {}),
        })
    for sk in inv.skills:
        auth_s = sk.auth_root or (ws if sk.scope == "project" else home)
        for p_file, rel_p, is_ex in _iter_skill_files(sk.directory, auth_s, sk.name):
            irel = rel_p.as_posix()
            raw_b = p_file.read_bytes()
            data_b, raw_sec, _ = _prepare_resource_bytes(raw_b, redact_secrets)
            _, dotenv_secrets = parse_dotenv_secrets(raw_b.decode("utf-8", errors="replace"))
            stage(f"files/{prof}/{sk.scope}/skills/{sk.name}/{irel}", data_b, {
                "profile": prof, "category": "skills", "scope": sk.scope, "id": sk.name, "skill_rel_path": irel,
                "logical_source": logical_path_str(p_file, ws, home), "has_secrets": raw_sec and not redact_secrets, "secrets": dotenv_secrets,
            }, exec_bit=is_ex)
    for msc in ("project", "user"):
        if srvs := inv.mcp_servers[msc]:
            emap, asec, any_s = {}, [], False
            for srv in srvs:
                hs, sl = srv.secret_summary()
                any_s = any_s or (hs and not redact_secrets)
                asec.extend(sl)
                entry, _ = serialize_mcp_for_json_style(srv, "mcpServers", redact_secrets=redact_secrets)
                if srv.url:
                    entry["type"] = srv.transport
                emap[srv.name] = entry
            stage(f"files/{prof}/{msc}/mcp/selected-mcp.json", _json_utf8_bytes({"mcpServers": emap}), {
                "profile": prof, "category": "mcp", "scope": msc, "id": f"{prof}-{msc}-mcp",
                "server_names": [s.name for s in srvs], "has_secrets": any_s, "secrets": asec,
            })
    for d in inv.doc_items:
        rel = (
            f"review/rules/{prof}-{d.scope}-{d.name}" if (d.category == "hooks" and d.subkind == "codex_policy_rule") else
            f"review/hooks/{prof}-{d.scope}-{d.name}" if d.category == "hooks" else
            f"review/sidecars/{prof}-{d.scope}-{d.name}" if d.category == "sidecars" else
            f"files/{prof}/{d.scope}/{d.category}/{d.name}"
        )
        doc_data, doc_has_secrets = d.content, bool(d.secrets) or _resource_contains_secrets(d.content)
        if redact_secrets:
            if d.subkind == "claude_settings":
                doc_data = _json_utf8_bytes(_load_claude_settings_payload(d.content, redact_secrets=True)[0])
            elif d.subkind == "codex_toml_settings":
                doc_data = render_toml_document(_load_codex_settings_payload(d.content, redact_secrets=True)[0]).encode("utf-8")
            elif d.subkind == "antigravity_config_settings":
                parsed_ag = _load_json_dict(d.content)
                if isinstance(parsed_ag.get("userSettings"), dict):
                    parsed_ag["userSettings"] = _scan_and_redact_dict_secrets(parsed_ag["userSettings"], prefix="userSettings", redact=True)[0]
                doc_data = _json_utf8_bytes(parsed_ag)
            elif d.subkind == "antigravity_cli_settings":
                parsed_cli = _load_json_dict(d.content)
                doc_data = _json_utf8_bytes(_scan_and_redact_dict_secrets(parsed_cli, redact=True)[0])
            elif doc_has_secrets:
                doc_data = _redact_resource(d.content)
            doc_has_secrets = _resource_contains_secrets(doc_data)
        stage(rel, doc_data, {
            "profile": prof, "category": d.category, "scope": d.scope, "id": d.name,
            "logical_source": logical_path_str(d.path, ws, home), "executable": bool(d.executable),
            "has_secrets": doc_has_secrets and not redact_secrets, "secrets": list(d.secrets),
            **({"subkind": d.subkind} if d.subkind else {}),
        })
    for ef in inv.env_files:
        if ef.name not in seen_env:
            seen_env.add(ef.name)
            eout, sl = parse_dotenv_secrets(ef.raw_text, redact=redact_secrets)
            stage(f"files/workspace/project/env/{ef.name}", eout.encode("utf-8"), {
                "profile": "workspace", "category": "env_secrets", "scope": "project", "id": ef.name,
                "logical_source": f"$WORKSPACE/{ef.name}", "has_secrets": bool(sl) and not redact_secrets, "secrets": sl,
            })


_MAX_ARCHIVE_MEMBERS = 50_000
_MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
_OPENSSL_PBKDF2_ITER = "200000"
_OPENSSL_MAGIC = b"Salted__"


class _BoundedReader(io.RawIOBase):
    """Stream wrapper enforcing a strict upper bound on decompressed bytes (anti-gzip-bomb)."""

    def __init__(self, inner: Any, max_bytes: int) -> None:
        self._inner = inner
        self._max_bytes = max_bytes
        self._total = 0

    def readable(self) -> bool:
        return True

    def read(self, size: int = -1) -> bytes:
        chunk = self._inner.read(size)
        if chunk:
            self._total += len(chunk)
            if self._total > self._max_bytes:
                raise SafetyRefusalError(
                    "archive_limit_exceeded",
                    f"Archive decompressed stream exceeds maximum allowed size ({self._max_bytes} bytes).",
                )
        return chunk


def _strip_single_trailing_newline(raw: str) -> str:
    if raw.endswith("\r\n"):
        return raw[:-2]
    if raw.endswith("\n"):
        return raw[:-1]
    return raw


def _read_passphrase(env_name: str | None, file_path: str | None, *, action: str) -> str | None:
    if env_name and file_path:
        raise SafetyRefusalError(
            "conflicting_passphrase_options",
            f"Specify at most one passphrase source for {action} (--{action}-passphrase-env or --{action}-passphrase-file).",
        )
    cleaned: str | None = None
    if env_name:
        val = os.environ.get(env_name)
        if val is None:
            raise SafetyRefusalError("missing_passphrase", f"Passphrase environment variable '{env_name}' is not set.")
        cleaned = _strip_single_trailing_newline(val)
        if not cleaned:
            raise SafetyRefusalError("missing_passphrase", f"Passphrase environment variable '{env_name}' is empty.")
    elif file_path:
        p_lex = _lexical_abs(file_path)
        if p_lex.is_symlink() or not p_lex.is_file():
            raise SafetyRefusalError("invalid_passphrase_file", f"Passphrase file must be a regular non-symlink file: {p_lex}")
        if os.name == "nt":
            _require_private_windows_path(p_lex)
        else:
            st = p_lex.lstat()
            if (st.st_mode & 0o077) != 0:
                raise SafetyRefusalError(
                    "unsafe_passphrase_file_mode",
                    f"Passphrase file must have private owner-only permissions (0600): {p_lex}",
                )
        cleaned = _strip_single_trailing_newline(p_lex.read_text(encoding="utf-8"))
        if not cleaned:
            raise SafetyRefusalError("missing_passphrase", f"Passphrase file is empty: {p_lex}")
    if cleaned is not None and any(ch in cleaned for ch in ("\n", "\r", "\x00")):
        raise SafetyRefusalError(
            "invalid_passphrase",
            "Passphrase must be a single line and cannot contain embedded newlines or NUL bytes.",
        )
    return cleaned


def _run_openssl_enc(*, decrypt: bool, src: Path, dst: Path, passphrase: str) -> None:
    openssl_bin = shutil.which("openssl")
    if not openssl_bin:
        raise SafetyRefusalError("openssl_unavailable", "OpenSSL binary 'openssl' is required for archive encryption/decryption.")
    cmd = [
        openssl_bin, "enc",
        *(["-d"] if decrypt else []),
        "-aes-256-cbc", "-pbkdf2", "-iter", _OPENSSL_PBKDF2_ITER,
        *([] if decrypt else ["-salt"]),
        "-in", str(src), "-out", str(dst), "-pass", "stdin",
    ]
    res = subprocess.run(cmd, input=(passphrase + "\n").encode("utf-8"), capture_output=True, check=False)
    if res.returncode != 0:
        code = "archive_decrypt_failed" if decrypt else "archive_encrypt_failed"
        msg = (
            "OpenSSL decryption failed (verify passphrase and archive integrity)."
            if decrypt else "OpenSSL encryption failed."
        )
        raise SafetyRefusalError(code, msg)


def _pack_bundle_tar_gz(bundle_dir: Path, dst_tgz: Path) -> None:
    root = bundle_dir.resolve()
    items: list[tuple[str, Path, bool]] = []
    for cur_root, dirs, files in os.walk(root, followlinks=False):
        rpath = Path(cur_root)
        dirs.sort()
        files.sort()
        for d in dirs:
            dp = rpath / d
            if dp.is_symlink():
                raise SafetyRefusalError("symlink_escape", f"Refusing to archive symlink directory: {dp.name}")
            items.append((dp.relative_to(root).as_posix(), dp, True))
        for f in files:
            fp = rpath / f
            if fp.is_symlink():
                raise SafetyRefusalError("symlink_escape", f"Refusing to archive symlink file: {fp.name}")
            items.append((fp.relative_to(root).as_posix(), fp, False))
    items.sort(key=lambda item: item[0])
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
    fd = os.open(dst_tgz, flags, 0o600)
    with os.fdopen(fd, "wb") as raw_fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_fh, compresslevel=6, mtime=0) as gz_fh:
            with tarfile.open(fileobj=gz_fh, mode="w", format=tarfile.PAX_FORMAT) as tf:
                for rel, path, is_dir in items:
                    ti = tarfile.TarInfo(name=rel)
                    ti.uid = 0
                    ti.gid = 0
                    ti.uname = ""
                    ti.gname = ""
                    ti.mtime = 0
                    if is_dir:
                        ti.type = tarfile.DIRTYPE
                        ti.mode = 0o700
                        tf.addfile(ti)
                    else:
                        st = path.lstat()
                        if not stat.S_ISREG(st.st_mode):
                            raise SafetyRefusalError("symlink_escape", f"Refusing to archive non-regular file: {path.name}")
                        data = path.read_bytes()
                        is_exec = os.name != "nt" and bool(st.st_mode & stat.S_IXUSR)
                        ti.type = tarfile.REGTYPE
                        ti.mode = 0o700 if is_exec else 0o600
                        ti.size = len(data)
                        tf.addfile(ti, io.BytesIO(data))
    apply_private_mode(dst_tgz, 0o600)


def _checked_archive_relpath(raw_name: str) -> Path:
    if not raw_name or "\x00" in raw_name or "\\" in raw_name or ":" in raw_name:
        raise SafetyRefusalError("unsafe_archive_member", f"Archive member uses forbidden path characters: {raw_name!r}")
    if raw_name.startswith("/") or PureWindowsPath(raw_name).drive:
        raise SafetyRefusalError("unsafe_archive_member", f"Archive member uses an absolute or drive-prefixed path: {raw_name}")
    posix_parts = [p for p in PurePosixPath(raw_name).parts if p not in ("", ".")]
    win_parts = [p for p in PureWindowsPath(raw_name).parts if p not in ("", ".")]
    if not posix_parts or ".." in posix_parts or ".." in win_parts:
        raise SafetyRefusalError("unsafe_archive_member", f"Archive member escapes extraction root: {raw_name}")
    return Path(*posix_parts)


def _safe_extract_tar_gz(src_tgz: Path, dst_dir: Path) -> Path:
    dst_root = dst_dir.resolve()
    # Allow slight tar header overhead above _MAX_ARCHIVE_BYTES while strictly bounding gzip decompression
    stream_cap = _MAX_ARCHIVE_BYTES + 32 * 1024 * 1024
    try:
        with open(src_tgz, "rb") as raw_fh:
            with gzip.GzipFile(fileobj=raw_fh, mode="rb") as gz_fh:
                bounded = _BoundedReader(gz_fh, stream_cap)
                with tarfile.open(fileobj=bounded, mode="r|") as tf:
                    member_count = 0
                    total_bytes = 0
                    for m in tf:
                        member_count += 1
                        if member_count > _MAX_ARCHIVE_MEMBERS:
                            raise SafetyRefusalError(
                                "archive_limit_exceeded",
                                f"Archive exceeds maximum allowed member count ({_MAX_ARCHIVE_MEMBERS}).",
                            )
                        if m.type not in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE):
                            raise SafetyRefusalError(
                                "unsafe_archive_member",
                                f"Rejected non-regular archive member '{m.name}'.",
                                {"member": m.name},
                            )
                        if m.isdir() and m.name.rstrip("/") in ("", "."):
                            continue
                        rel = _checked_archive_relpath(m.name)
                        if m.size < 0:
                            raise SafetyRefusalError("unsafe_archive_member", f"Invalid negative size for member '{m.name}'.")
                        total_bytes += m.size
                        if total_bytes > _MAX_ARCHIVE_BYTES:
                            raise SafetyRefusalError(
                                "archive_limit_exceeded",
                                f"Archive exceeds maximum uncompressed size ({_MAX_ARCHIVE_BYTES} bytes).",
                            )
                        target = (dst_root / rel).resolve(strict=False)
                        if not target.is_relative_to(dst_root):
                            raise SafetyRefusalError("unsafe_archive_member", f"Archive member escapes extraction root: {m.name}")
                        validate_contained(target, dst_root, f"archive:{rel.as_posix()}")
                        if m.isdir():
                            ensure_dir(target, private=True)
                        else:
                            fh = tf.extractfile(m)
                            if fh is None:
                                raise SafetyRefusalError("corrupt_archive", f"Unable to read archive member '{m.name}'.")
                            data = fh.read(m.size + 1)
                            if len(data) != m.size:
                                raise SafetyRefusalError("corrupt_archive", f"Archive member size mismatch for '{m.name}'.")
                            mode = 0o700 if (m.mode & 0o100) else 0o600
                            atomic_write_bytes(target, data, mode=mode, private_parent=True, dry_run=False, no_replace=True)
    except SafetyRefusalError:
        raise
    except (tarfile.TarError, gzip.BadGzipFile, EOFError, OSError) as exc:
        raise SafetyRefusalError("corrupt_archive", f"Failed to unpack transfer archive: {exc}") from exc

    if (dst_root / "manifest.json").is_file():
        return dst_root
    subdirs = [p for p in sorted(dst_root.iterdir()) if p.is_dir() and (p / "manifest.json").is_file()]
    if len(subdirs) == 1:
        return subdirs[0]
    raise SafetyRefusalError("missing_manifest", "Transfer archive does not contain a top-level manifest.json.")


def _detect_machine_path_items(invs: list[ProfileInventory], home: Path, home_lex: Path | None = None) -> list[dict[str, str]]:
    """Report only non-secret item IDs that embed the source $HOME path (never raw values)."""
    home_variants = tuple(dict.fromkeys(
        s for s in (str(home), str(home_lex) if home_lex is not None else "")
        if s and s != "/"
    ))
    if not home_variants:
        return []
    hits: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for inv in invs:
        for sc in ("project", "user"):
            for srv in inv.mcp_servers[sc]:
                candidates = [srv.command or "", *(a for a in srv.args if not _arg_contains_secret(a))]
                if any(hv in c for c in candidates for hv in home_variants):
                    key = (inv.profile, "mcp", srv.name)
                    if key not in seen:
                        seen.add(key)
                        hits.append({"profile": inv.profile, "category": "mcp", "id": srv.name})
        for d in inv.doc_items:
            if d.category == "settings" and not d.secrets:
                try:
                    txt = d.content.decode("utf-8", errors="ignore")
                except Exception:
                    txt = ""
                if any(hv in txt for hv in home_variants):
                    key = (inv.profile, d.category, d.name)
                    if key not in seen:
                        seen.add(key)
                        hits.append({"profile": inv.profile, "category": d.category, "id": d.name})
    return hits


def _arg_contains_secret(arg: str) -> bool:
    return bool(
        ARG_SECRET_RE.match(arg)
        or INLINE_SECRET_RE.search(arg)
        or BEARER_LITERAL_RE.search(arg)
        or URL_USERINFO_RE.match(arg)
        or URL_QUERY_SECRET_RE.search(arg)
    )


def _shell_dquote_escape_portable(path_str: str) -> str:
    """Escape characters unsafe inside Bash double quotes while keeping leading $HOME/ expandable."""
    prefix = ""
    body = path_str
    if body.startswith("$HOME/"):
        prefix = "$HOME/"
        body = body[len("$HOME/"):]
    escaped = body.replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`").replace("$", "\\$")
    return prefix + escaped


_PROFILE_SKILL_INSTALL_DIRS: dict[str, str] = {
    "antigravity": "$HOME/.gemini/config/skills/agent-skills-setup",
    "claude-code": "$HOME/.claude/skills/agent-skills-setup",
    "trae-cn": "$HOME/.trae-cn/skills/agent-skills-setup",
    "trae": "$HOME/.trae/skills/agent-skills-setup",
    "cursor": "$HOME/.cursor/skills/agent-skills-setup",
    "codex": "$HOME/.codex/skills/agent-skills-setup",
    "gemini-cli": "$HOME/.gemini/skills/agent-skills-setup",
    "windsurf": "$HOME/.codeium/windsurf/skills/agent-skills-setup",
}


def _render_handoff_prompt(
    *,
    invs: list[ProfileInventory],
    entries: list[dict[str, Any]],
    by_cat: dict[str, int],
    scope: str,
    redact_secrets: bool,
    bundle_ref: str,
    archive_path: Path | None,
    archive_sha256: str | None,
    encrypted: bool,
    machine_path_hits: list[dict[str, str]],
) -> bytes:
    prof_csv = ",".join(i.profile for i in invs) or "all"
    target_input = bundle_ref
    target_input_sh = _shell_dquote_escape_portable(target_input)
    archive_name = archive_path.name if archive_path is not None else Path(bundle_ref).name
    sha_flag = f' --expected-sha256 "{archive_sha256}"' if archive_sha256 else ""
    dec_flag = ' --decrypt-passphrase-env AGENT_SKILLS_PASSPHRASE' if encrypted else ""
    cat_summary = ", ".join(f"{k}={v}" for k, v in sorted(by_cat.items())) or "none"
    skill_dsts = list(dict.fromkeys(
        _PROFILE_SKILL_INSTALL_DIRS.get(i.profile, "$HOME/.agents/skills/agent-skills-setup")
        for i in invs
    )) or ["$HOME/.agents/skills/agent-skills-setup"]
    primary_skill_dir = skill_dsts[0]
    skill_dst_list = " ".join(f'"{d}"' for d in skill_dsts)

    lines = [
        "# Cross-Machine Context Migration Handoff Prompt (`agent-skills-setup`)",
        "",
        "> **Zero-secret descriptor**: This file contains **no raw secret values and no decryption passphrase**.",
        "> Open or paste this prompt in **Antigravity**, **Claude Code**, **Trae / Trae CN**, **Cursor**, **Codex**, or any compatible AI coding app on the destination machine to auto-install `agent-skills-setup`, verify the bundle, snapshot existing configs, and import with **zero data loss**.",
        "",
        "## Agent Instruction (Paste / Run on Destination Machine)",
        "",
        f"Migrate my AI coding configs for `{prof_csv}` (`scope: {scope}`) from the transfer bundle `{archive_name}` onto this machine using the **`agent-skills-setup`** skill (v`{SCHEMA_VERSION}`).",
        "",
        "### Strict Safety Rules",
        "1. **Zero data loss on this machine**: NEVER overwrite or delete existing configs on this machine. Always pass `--pre-backup-dir` (snapshots this machine's existing configs into `0700`/`0600` BEFORE modifying anything) AND `--backup-dir` (per-file rollback backups).",
        "2. **Full copy by value**: Never create symlinks when installing the skill or importing configs.",
        "3. **Zero secret exposure**: Never print, `cat`, or echo secret files (`.env*`, `mcp_config.json`, `mcp.json`, credentials) or the decryption passphrase in chat, stdout, or logs.",
        "4. **Non-destructive conflict isolation**: Keep default non-destructive merging; report any `conflict` or `agent_handoff` items (such as hooks or differing `settings.json` keys) clearly so existing local choices stay intact.",
        "",
        "## Transfer Metadata",
        "",
        f"- **Tool version**: `agent-skills-setup` `v{SCHEMA_VERSION}`",
        f"- **Profiles**: `{prof_csv}`",
        f"- **Scope**: `{scope}`",
        f"- **Exported items**: `{len(entries)}` ({cat_summary})",
        f"- **Bundle / Archive**: `{archive_name}` (`{target_input}`)",
        f"- **Archive SHA-256**: `{archive_sha256 or 'plain-folder (verified via manifest.json)'}`",
        f"- **Encryption**: `{'AES-256-CBC PBKDF2-200000 (passphrase supplied out-of-band)' if encrypted else 'none (plain 0700/0600 bundle)'}`",
        f"- **Secret policy**: `{'redacted (--redact-secrets)' if redact_secrets else 'out-of-band in 0600 files (not present in this prompt)'}`",
        "",
        "## Step 1 — Auto-Install & Verify `agent-skills-setup` (`v" + SCHEMA_VERSION + "`)",
        "",
        "Check whether `agent-skills-setup` (`v" + SCHEMA_VERSION + "`+) is already available; if not, install it automatically (full copy, no symlinks) and verify the release commit SHA against the official GitHub Releases record for `Luckycat133/skills-repo` (`v" + SCHEMA_VERSION + "`):",
        "",
        "```bash",
        "# Option A (macOS Homebrew Tap — recommended):",
        "brew install luckycat133/tap/agent-skills-setup && agent-skills-setup --help >/dev/null",
        "",
        "# Option B (Pinned GitHub release tag — verify commit SHA against GitHub Releases before copying):",
        f'TMP_REPO="$(mktemp -d)" && git clone --depth 1 --branch "v{SCHEMA_VERSION}" https://github.com/Luckycat133/skills-repo.git "$TMP_REPO/skills-repo"',
        'git -C "$TMP_REPO/skills-repo" rev-parse HEAD  # verify against official GitHub Release v' + SCHEMA_VERSION,
        f"for DST in {skill_dst_list}; do",
        '  mkdir -p "$(dirname "$DST")" && rm -rf "$DST" && cp -R "$TMP_REPO/skills-repo/skills/agent-skills-setup" "$DST"',
        'done',
        'rm -rf "$TMP_REPO"',
        f'python3 -B "{primary_skill_dir}/scripts/migrate_context.py" list-profiles --search antigravity',
        "```",
        "",
        "## Step 2 — Dry-Run Preview & Integrity Verification",
        "",
        "Locate the transfer bundle on this machine (e.g. synced via iCloud Drive at `~/Library/Mobile Documents/com~apple~CloudDocs/agent-skills-transfer/" + archive_name + "` or the local path where you copied it). " + (
            "Export the decryption passphrase out-of-band into `AGENT_SKILLS_PASSPHRASE` (or store it in a temporary `0600` file and pass `--decrypt-passphrase-file`, deleting that key file immediately after import)."
            if encrypted else
            "Run `--dry-run` first to verify integrity and preview every action without modifying files."
        ),
        "",
        "```bash",
        f'BUNDLE="{target_input_sh}"  # adjust if synced to a different path on this machine',
        'TS="$(date -u +%Y%m%dT%H%M%SZ)"',
        'PRE_BAK="$HOME/pre-migration-snapshot-$TS"',
        'FILE_BAK="$HOME/migration-file-backups-$TS"',
        f'SKILL_PY="{primary_skill_dir}/scripts/migrate_context.py"',
        "",
        "# Preview (zero writes; verifies archive SHA-256 + every file in manifest.json):",
        f'python3 -B "$SKILL_PY" import-device --input "$BUNDLE"{sha_flag}{dec_flag} --target same --profiles "{prof_csv}" --scope "{scope}" --pre-backup-dir "$PRE_BAK" --backup-dir "$FILE_BAK" --dry-run --format pretty',
        "```",
        "",
        "## Step 3 — Execute Zero-Data-Loss Import",
        "",
        "```bash",
        "# Automatically snapshots this machine's existing configs into $PRE_BAK BEFORE touching any file:",
        f'python3 -B "$SKILL_PY" import-device --input "$BUNDLE"{sha_flag}{dec_flag} --target same --profiles "{prof_csv}" --scope "{scope}" --pre-backup-dir "$PRE_BAK" --backup-dir "$FILE_BAK" --format pretty',
        "# Only add --activate-hooks after reviewing the dry-run agent_handoff hook/plugin list.",
        "```",
        "",
        "After import:",
        "- Confirm `$PRE_BAK/manifest.json` was written (full rollback snapshot of this machine's original configs).",
        "- Summarize migrated counts, any `conflict` items (existing local configs preserved untouched), and any `agent_handoff` items (hooks/plugins requiring explicit activation).",
        "- Run `doctor --scope user --summary` to confirm all target JSON/TOML/SKILL.md configs are healthy.",
    ]
    if machine_path_hits:
        lines.extend([
            "",
            "## Machine-Path Portability Notice",
            "",
            f"{len(machine_path_hits)} exported item(s) reference the source machine's home directory path in non-secret fields. Verify paths on the destination machine if the macOS username differs:",
            "",
            *[f"- `{h['profile']}` / `{h['category']}` / `{h['id']}`" for h in machine_path_hits],
        ])
    lines.append("")
    return "\n".join(lines).encode("utf-8")


def _require_new_transfer_path(out_dir: Path, raw_lex: Path | None = None) -> None:
    for cand in (raw_lex, out_dir):
        if cand is not None and (cand.is_symlink() or cand.exists()):
            raise SafetyRefusalError("output_already_exists", f"Refusing to overwrite existing transfer path: {cand}")


def _snapshot_profiles_to_dir(
    out_dir: Path, *, profiles: list[str], ws: Path, home: Path, scope: str, categories: set[str],
) -> int:
    _require_new_transfer_path(out_dir)
    if is_inside_autoload_dir(out_dir, ws, home, configured_product_roots(profiles, ws, home)):
        raise SafetyRefusalError("unsafe_output_dir", f"Pre-backup folder sits inside an auto-loaded context path: {out_dir}")
    invs = select_profiles(",".join(profiles), ws, home, scope, categories)
    entries: list[dict[str, Any]] = []
    excluded_all = _collect_unique_exclusions(invs)
    seen_env: set[str] = set()

    with _pending_transfer(out_dir, dry_run=False) as pending:
        def _stage(rel: str, data: bytes, meta: dict[str, Any], exec_bit: bool = False) -> None:
            mode = 0o700 if exec_bit else 0o600
            atomic_write_bytes(pending / rel, data, mode=mode, private_parent=True, dry_run=False)
            entries.append({"bundle_path": rel, "sha256": sha256_bytes(data), "mode": oct(mode), **meta})

        for inv in invs:
            _stage_inventory_for_export(inv, ws=ws, home=home, redact_secrets=False, stage=_stage, excluded_all=excluded_all, seen_env=seen_env)
        by_cat: dict[str, int] = {}
        for m in entries:
            by_cat[m["category"]] = by_cat.get(m["category"], 0) + 1
        manifest = {
            "schema_version": 1, "tool_version": SCHEMA_VERSION, "scope": scope,
            "redact_secrets": False, "profiles": [i.profile for i in invs],
            "entries": entries, "excluded": excluded_all,
        }
        atomic_write_bytes(
            pending / "MIGRATION.md",
            _render_transfer_markdown(out_dir, invs, entries, excluded_all, by_cat, scope=scope, redact_secrets=False),
            mode=0o600, private_parent=True, dry_run=False,
        )
        atomic_write_bytes(pending / "manifest.json", _json_utf8_bytes(manifest), mode=0o600, private_parent=True, dry_run=False)
    return len(entries)


@contextlib.contextmanager
def _pending_transfer(out_dir: Path, *, dry_run: bool):
    """Expose a transfer only after the payloads, instructions and manifest all exist."""
    if dry_run:
        yield out_dir
        return
    if not out_dir.parent.exists():
        ensure_dir(out_dir.parent, private=True)
    with tempfile.TemporaryDirectory(prefix=".transfer-", dir=out_dir.parent) as tmp:
        pending = Path(tmp) / "bundle"
        ensure_dir(pending / "files", private=True)
        yield pending
        _require_new_transfer_path(out_dir)
        pending.rename(out_dir)


def cmd_export_device(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    ws, home = _resolve_ws_home(args)
    archive_raw = getattr(args, "archive", None)
    enc_env = getattr(args, "encrypt_passphrase_env", None)
    enc_file = getattr(args, "encrypt_passphrase_file", None)
    handoff_raw = getattr(args, "handoff_prompt", None)

    if (enc_env or enc_file) and not archive_raw:
        raise SafetyRefusalError("encrypt_requires_archive", "Encryption options require --archive <path>.")
    passphrase = _read_passphrase(enc_env, enc_file, action="encrypt")
    encrypted = passphrase is not None

    archive_path: Path | None = None
    if archive_raw:
        archive_lex = _lexical_abs(archive_raw)
        archive_path = archive_lex.resolve(strict=False)
        _require_new_transfer_path(archive_path, raw_lex=archive_lex)
        if is_inside_autoload_dir(archive_path, ws, home):
            raise SafetyRefusalError("unsafe_output_dir", f"Transfer archive sits inside an auto-loaded context path: {archive_path}")

    handoff_path: Path | None = None
    if handoff_raw:
        handoff_lex = _lexical_abs(handoff_raw)
        handoff_path = handoff_lex.resolve(strict=False)
        _require_new_transfer_path(handoff_path, raw_lex=handoff_lex)
        if is_inside_autoload_dir(handoff_path, ws, home):
            raise SafetyRefusalError("unsafe_output_dir", f"Handoff prompt sits inside an auto-loaded context path: {handoff_path}")

    write_folder = bool(args.output) or archive_path is None
    if args.output:
        out_lex = _lexical_abs(args.output)
        out_dir = out_lex.resolve(strict=False)
    else:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out_dir = home / f"context-transfer-{ts}"
        if out_dir.exists() or out_dir.is_symlink():
            out_dir = home / f"context-transfer-{ts}-{os.getpid()}"
        out_lex = out_dir
    if write_folder:
        _require_new_transfer_path(out_dir, raw_lex=out_lex)
        if is_inside_autoload_dir(out_dir, ws, home):
            raise SafetyRefusalError("unsafe_output_dir", f"Transfer folder sits inside an auto-loaded context path: {out_dir}")

    output_targets = [p for p in (out_dir if write_folder else None, archive_path, handoff_path) if p is not None]
    if len(set(output_targets)) != len(output_targets):
        raise SafetyRefusalError("colliding_output_paths", "Output folder, --archive, and --handoff-prompt must be distinct paths.")

    _require_nonempty_csv(args.profiles, code="invalid_profiles", message="Specify one or more profile names or 'all' for --profiles.")
    _require_nonempty_csv(args.categories, code="invalid_categories", message="Specify one or more category names or 'all' for --categories.")
    invs = select_profiles(args.profiles, ws, home, args.scope, parse_categories(args.categories))
    selected_profiles = CANONICAL_PROFILES if args.profiles.strip().lower() == "all" else [p.strip() for p in args.profiles.split(",") if p.strip()]
    prod_roots = configured_product_roots(selected_profiles, ws, home)
    if write_folder and is_inside_autoload_dir(out_dir, ws, home, prod_roots):
        raise SafetyRefusalError("unsafe_output_dir", "Transfer folder sits inside an auto-loaded product path")
    if archive_path is not None and is_inside_autoload_dir(archive_path, ws, home, prod_roots):
        raise SafetyRefusalError("unsafe_output_dir", "Transfer archive sits inside an auto-loaded product path")
    if handoff_path is not None and is_inside_autoload_dir(handoff_path, ws, home, prod_roots):
        raise SafetyRefusalError("unsafe_output_dir", "Handoff prompt sits inside an auto-loaded product path")

    entries: list[dict[str, Any]] = []
    excluded_all = _collect_unique_exclusions(invs)
    seen_env: set[str] = set()
    machine_path_hits = _detect_machine_path_items(invs, home, _lexical_abs(args.home))
    portable_archive_ref = (
        logical_path_str(archive_path, ws, home) if archive_path is not None else logical_path_str(out_dir, ws, home)
    )

    def _build_bundle(pending: Path) -> dict[str, int]:
        def _stage(rel: str, data: bytes, meta: dict[str, Any], exec_bit: bool = False) -> None:
            mode = 0o700 if exec_bit else 0o600
            if not args.dry_run:
                atomic_write_bytes(pending / rel, data, mode=mode, private_parent=True, dry_run=False)
            entries.append({"bundle_path": rel, "sha256": sha256_bytes(data), "mode": oct(mode), **meta})

        for inv in invs:
            _stage_inventory_for_export(inv, ws=ws, home=home, redact_secrets=args.redact_secrets, stage=_stage, excluded_all=excluded_all, seen_env=seen_env)

        by_cat: dict[str, int] = {}
        for m in entries:
            by_cat[m["category"]] = by_cat.get(m["category"], 0) + 1

        manifest = {"schema_version": 1, "tool_version": SCHEMA_VERSION, "scope": args.scope, "redact_secrets": args.redact_secrets, "profiles": [i.profile for i in invs], "entries": entries, "excluded": excluded_all}
        if not args.dry_run:
            md_target_ref = out_dir if write_folder else Path(portable_archive_ref)
            atomic_write_bytes(pending / "MIGRATION.md", _render_transfer_markdown(md_target_ref, invs, entries, excluded_all, by_cat, scope=args.scope, redact_secrets=args.redact_secrets), mode=0o600, private_parent=True, dry_run=False)
            atomic_write_bytes(
                pending / "HANDOFF-PROMPT.md",
                _render_handoff_prompt(
                    invs=invs, entries=entries, by_cat=by_cat, scope=args.scope, redact_secrets=args.redact_secrets,
                    bundle_ref=portable_archive_ref, archive_path=archive_path, archive_sha256=None,
                    encrypted=encrypted, machine_path_hits=machine_path_hits,
                ),
                mode=0o600, private_parent=True, dry_run=False,
            )
            atomic_write_bytes(pending / "manifest.json", _json_utf8_bytes(manifest), mode=0o600, private_parent=True, dry_run=False)
        return by_cat

    archive_sha256: str | None = None
    archive_bytes: int | None = None

    def _emit_archive(bundle_src: Path) -> None:
        nonlocal archive_sha256, archive_bytes
        if archive_path is None or args.dry_run:
            return
        # Always stage plaintext tarball inside a private local OS temp dir (NEVER archive_path.parent,
        # which may be iCloud Drive / Dropbox / Google Drive!). Only publish the final ciphertext/archive.
        with tempfile.TemporaryDirectory(prefix=".archive-local-") as atmp:
            apply_private_mode(Path(atmp), 0o700)
            tmp_tgz = Path(atmp) / "bundle.tar.gz"
            _pack_bundle_tar_gz(bundle_src, tmp_tgz)
            final_tmp = tmp_tgz
            if passphrase is not None:
                tmp_enc = Path(atmp) / "bundle.tar.gz.enc"
                _run_openssl_enc(decrypt=False, src=tmp_tgz, dst=tmp_enc, passphrase=passphrase)
                apply_private_mode(tmp_enc, 0o600)
                final_tmp = tmp_enc
            raw_bytes = final_tmp.read_bytes()
            archive_sha256 = sha256_bytes(raw_bytes)
            archive_bytes = len(raw_bytes)
            _require_new_transfer_path(archive_path)
            atomic_write_bytes(archive_path, raw_bytes, mode=0o600, private_parent=False, dry_run=False, no_replace=True)

    if write_folder:
        with _pending_transfer(out_dir, dry_run=args.dry_run) as pending:
            by_cat = _build_bundle(pending)
        if archive_path is not None and not args.dry_run:
            _emit_archive(out_dir)
    else:
        if args.dry_run:
            by_cat = _build_bundle(out_dir)
        else:
            with tempfile.TemporaryDirectory(prefix=".export-stage-") as stmp:
                apply_private_mode(Path(stmp), 0o700)
                stage_root = Path(stmp) / "bundle"
                ensure_dir(stage_root / "files", private=True)
                by_cat = _build_bundle(stage_root)
                _emit_archive(stage_root)

    if handoff_path is not None and not args.dry_run:
        prompt_bytes = _render_handoff_prompt(
            invs=invs, entries=entries, by_cat=by_cat, scope=args.scope, redact_secrets=args.redact_secrets,
            bundle_ref=portable_archive_ref,
            archive_path=archive_path, archive_sha256=archive_sha256,
            encrypted=encrypted, machine_path_hits=machine_path_hits,
        )
        atomic_write_bytes(handoff_path, prompt_bytes, mode=0o600, private_parent=False, dry_run=False, no_replace=True)

    payload: dict[str, Any] = {
        "ok": True, "command": "export-device", "version": SCHEMA_VERSION, "dry_run": args.dry_run,
        "redact_secrets": args.redact_secrets,
        "output_dir": str(out_dir) if write_folder else None,
        "exported_count": len(entries),
        "totals": {"profiles": len(invs), "exported_count": len(entries), "excluded_count": len(excluded_all), "by_category": by_cat},
        "profiles": [i.profile for i in invs],
        "entries": [{"bundle_path": m["bundle_path"], "profile": m["profile"], "category": m["category"], "scope": m["scope"], "has_secrets": m["has_secrets"], "secrets": m["secrets"], "sha256_prefix": m["sha256"][:8]} for m in entries],
        "excluded": excluded_all,
        "machine_path_warnings": machine_path_hits,
    }
    if archive_path is not None:
        payload["archive_path"] = str(archive_path)
        payload["archive_sha256"] = archive_sha256
        payload["archive_bytes"] = archive_bytes
        payload["encrypted"] = encrypted
    if handoff_path is not None:
        payload["handoff_prompt_path"] = str(handoff_path)
    return payload, 0


@contextlib.contextmanager
def _open_transfer_input(
    raw_input: str,
    *,
    expected_sha256: str | None = None,
    decrypt_env: str | None = None,
    decrypt_file: str | None = None,
):
    in_lex = _lexical_abs(raw_input)
    if in_lex.is_symlink():
        raise SafetyRefusalError("invalid_input_dir", f"Transfer input cannot be a symlink: {in_lex}")
    if in_lex.is_dir():
        if expected_sha256:
            raise SafetyRefusalError("expected_sha256_requires_archive", "--expected-sha256 applies only to archive files, not bundle directories.")
        if decrypt_env or decrypt_file:
            raise SafetyRefusalError("decrypt_requires_archive", "Decryption options apply only to encrypted archive files, not bundle directories.")
        yield in_lex.resolve(), {"input_kind": "directory", "archive_sha256": None, "encrypted": False}
        return
    if not in_lex.is_file():
        raise SafetyRefusalError("invalid_input_dir", f"Transfer input must be an ordinary directory or archive file: {in_lex}")

    in_file = in_lex.resolve()
    if in_file.stat().st_size > _MAX_ARCHIVE_BYTES:
        raise SafetyRefusalError(
            "archive_limit_exceeded",
            f"Archive file exceeds maximum allowed size ({_MAX_ARCHIVE_BYTES} bytes).",
        )
    with open(in_file, "rb") as afh:
        magic = afh.read(len(_OPENSSL_MAGIC))
        afh.seek(0)
        actual_sha = hashlib.file_digest(afh, "sha256").hexdigest()
    if expected_sha256:
        want = expected_sha256.strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", want):
            raise SafetyRefusalError("invalid_expected_sha256", "--expected-sha256 must be a 64-character hexadecimal SHA-256 digest.")
        if not hmac.compare_digest(actual_sha, want):
            raise SafetyRefusalError(
                "archive_checksum_mismatch",
                f"Archive SHA-256 mismatch: expected {want[:12]}..., got {actual_sha[:12]}...",
                {"expected_prefix": want[:12], "actual_prefix": actual_sha[:12]},
            )

    passphrase = _read_passphrase(decrypt_env, decrypt_file, action="decrypt")
    looks_encrypted = magic == _OPENSSL_MAGIC
    if looks_encrypted and passphrase is None:
        raise SafetyRefusalError(
            "encrypted_archive_requires_passphrase",
            "Transfer archive is encrypted; supply --decrypt-passphrase-env or --decrypt-passphrase-file.",
        )

    with tempfile.TemporaryDirectory(prefix=".import-unpack-") as tmp:
        apply_private_mode(Path(tmp), 0o700)
        tmp_path = Path(tmp)
        tgz_src = in_file
        if passphrase is not None:
            tgz_src = tmp_path / "decrypted.tar.gz"
            _run_openssl_enc(decrypt=True, src=in_file, dst=tgz_src, passphrase=passphrase)
            apply_private_mode(tgz_src, 0o600)
        extract_dir = tmp_path / "bundle"
        ensure_dir(extract_dir, private=True)
        bundle_root = _safe_extract_tar_gz(tgz_src, extract_dir)
        yield bundle_root, {
            "input_kind": "encrypted_archive" if passphrase is not None else "archive",
            "archive_sha256": actual_sha,
            "encrypted": passphrase is not None,
        }


def _load_and_verify_bundle(raw_input: str | Path) -> tuple[Path, dict[str, Any], list[dict[str, Any]], dict[str, bytes]]:
    in_lex = _lexical_abs(raw_input)
    if in_lex.is_symlink() or not in_lex.is_dir():
        raise SafetyRefusalError("invalid_input_dir", f"Transfer input must be an ordinary directory: {in_lex}")
    in_dir = in_lex.resolve()
    mpath = in_dir / "manifest.json"
    validate_contained(mpath, in_dir, "manifest.json")
    if mpath.is_symlink():
        raise SafetyRefusalError("symlink_escape", "Transfer manifest.json cannot be a symlink")
    if not mpath.is_file():
        raise SafetyRefusalError("missing_manifest", f"manifest.json not found in {in_dir}")
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    entries = manifest.get("entries")
    if not isinstance(entries, list):
        raise SafetyRefusalError("corrupt_manifest", "Invalid entries list in manifest.json")
    verified: dict[str, bytes] = {}
    for entry_number, e in enumerate(entries, 1):
        if not isinstance(e, dict):
            raise SafetyRefusalError(
                "corrupt_manifest", f"Transfer manifest entry {entry_number} must be an object",
                {"entry_number": entry_number},
            )
        brel = checked_doc_name(str(e.get("bundle_path", "")))
        if brel in verified:
            raise SafetyRefusalError("duplicate_bundle_path", "Duplicate path in transfer manifest")
        bp = in_dir / brel
        validate_contained(bp, in_dir, f"bundle:{brel}")
        cur = in_dir
        for part in Path(brel).parts:
            cur = cur / part
            if cur.is_symlink():
                raise SafetyRefusalError("symlink_escape", f"Transfer bundle cannot contain symlinks: {brel}", {"entry": brel})
        if not bp.is_file():
            raise SafetyRefusalError("missing_bundle_file", f"Missing transfer file: {brel}")
        data = bp.read_bytes()
        if sha256_bytes(data) != e.get("sha256"):
            raise SafetyRefusalError("checksum_mismatch", f"SHA-256 mismatch for transfer file '{brel}'", {"bundle_path": brel})
        verified[brel] = data
    return in_dir, manifest, entries, verified


def cmd_import_device(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    for option, default in (("profiles", "all"), ("target", "same")):
        raw = getattr(args, option, None)
        if raw is not None and not any(item.strip() for item in raw.split(",")):
            raise SafetyRefusalError(f"invalid_{option}", f"Specify at least one --{option} profile or '{default}'.")
    raw_cats = getattr(args, "categories", "all")
    _require_nonempty_csv(raw_cats, code="invalid_categories", message="Specify one or more category names or 'all' for --categories.")
    wanted_categories = parse_categories(raw_cats)
    ws, home = _resolve_ws_home(args)
    pre_backup_raw = getattr(args, "pre_backup_dir", None)
    pre_backup_path: Path | None = None
    if pre_backup_raw:
        pre_lex = _lexical_abs(pre_backup_raw)
        pre_backup_path = pre_lex.resolve(strict=False)
        _require_new_transfer_path(pre_backup_path, raw_lex=pre_lex)
        if is_inside_autoload_dir(pre_backup_path, ws, home):
            raise SafetyRefusalError("unsafe_output_dir", f"Pre-backup folder sits inside an auto-loaded context path: {pre_backup_path}")
        if args.backup_dir and _lexical_abs(args.backup_dir).resolve(strict=False) == pre_backup_path:
            raise SafetyRefusalError("colliding_output_paths", "--pre-backup-dir and --backup-dir must be distinct paths.")

    with _open_transfer_input(
        args.input,
        expected_sha256=getattr(args, "expected_sha256", None),
        decrypt_env=getattr(args, "decrypt_passphrase_env", None),
        decrypt_file=getattr(args, "decrypt_passphrase_file", None),
    ) as (resolved_bundle_dir, input_meta):
        in_dir, manifest, entries, verified = _load_and_verify_bundle(resolved_bundle_dir)
        raw_profs = (getattr(args, "profiles", "all") or "all").strip()
        wanted_profiles = None if raw_profs.lower() in ("", "all") else {resolve_profile(p) for p in raw_profs.split(",") if p.strip()}
        inv_by_prof: dict[str, ProfileInventory] = {}
        skill_groups: dict[tuple[str, str, str], dict[Path, tuple[bytes, bool]]] = {}
        manifest_profiles = [str(p) for p in (manifest.get("profiles") or []) if str(p).strip()]
        bundle_profiles = list(dict.fromkeys([
            *manifest_profiles,
            *(str(e.get("profile") or "").strip() for e in entries if e.get("category") != "env_secrets" and str(e.get("profile") or "").strip()),
        ]))
        effective_profiles = bundle_profiles or ["cursor"]
        env_owner: str | None = (
            effective_profiles[0] if wanted_profiles is None
            else next((p for p in effective_profiles if p in wanted_profiles), None)
        )

        for e in entries:
            prof, cat, esc, brel = str(e["profile"]), str(e["category"]), str(e["scope"]), str(e["bundle_path"])
            name = checked_doc_name(e.get("id", ""))
            if esc not in ("project", "user"):
                raise SafetyRefusalError("invalid_entry_scope", "Invalid manifest entry scope")
            entry_subkind = str(e.get("subkind") or "")
            if (owner_prof := SUBKIND_OWNER_PROFILE.get(entry_subkind)) is not None and prof != owner_prof:
                raise SafetyRefusalError(
                    "subkind_profile_mismatch",
                    f"Manifest entry '{name}' ({entry_subkind}) belongs to '{owner_prof}', not '{prof}'.",
                )
            if esc == "project" and (
                cat in USER_ONLY_DOC_CATEGORIES
                or entry_subkind in USER_ONLY_DOC_SUBKINDS
                or (cat == "memory" and entry_subkind != "claude_project_memory")
            ):
                raise SafetyRefusalError(
                    "user_scope_entry_marked_project",
                    f"Manifest entry '{name}' ({cat}/{entry_subkind or 'default'}) is user-scope only and cannot be imported under project scope.",
                )
            if args.scope != "all" and esc != args.scope:
                continue
            if cat not in wanted_categories:
                continue
            bp, data = in_dir / brel, verified[brel]
            if cat == "env_secrets":
                if env_owner is None:
                    continue
                if esc != "project" or not is_project_dotenv(name):
                    raise SafetyRefusalError("invalid_env_entry", "Expected a project dotenv basename")
                rt = data.decode("utf-8")
                inv_by_prof.setdefault(env_owner, ProfileInventory(env_owner)).env_files.append(DiscoveredEnvFile(name, "project", bp, rt, parse_dotenv_secrets(rt)[1]))
                continue
            if wanted_profiles is not None and prof not in wanted_profiles:
                continue
            pinv = inv_by_prof.setdefault(prof, ProfileInventory(prof))
            if cat == "instructions":
                txt = data.decode("utf-8")
                _, bdy = parse_frontmatter(txt) if (e.get("normalized_body") is not True and (e.get("rule_kind") != "always_on" or txt.removeprefix("\ufeff").startswith("---"))) else ({}, txt)
                pinv.rules.append(DiscoveredRule(name, esc, str(e.get("rule_kind", "always_on")), bdy if bdy.strip() else txt, list(e.get("globs") or []), str(e.get("description") or ""), bp, prof, is_override=bool(e.get("is_override"))))
            elif cat == "skills":
                rel = checked_doc_name(str(e.get("skill_rel_path", "")))
                if "/" in name or resolve_profile(prof) != prof or brel != f"files/{prof}/{esc}/skills/{name}/{rel}":
                    raise SafetyRefusalError("invalid_skill_entry", "Skill manifest path does not match its declared file")
                if not is_excluded_asset(bp, in_dir / f"files/{prof}/{esc}/skills/{name}"):
                    skill_groups.setdefault((prof, esc, name), {})[Path(rel)] = (data, e.get("mode") == "0o700")
            elif cat == "mcp":
                for mcp_name, raw in get_nested_dict(json.loads(data), ["mcpServers"]).items():
                    if isinstance(raw, dict):
                        srv = normalize_mcp_entry(mcp_name, raw)
                        srv.source_profile, srv.bundle_import = prof, True
                        pinv.mcp_servers[esc].append(srv)
            else:
                pinv.doc_items.append(DiscoveredDocItem(cat, name, esc, bp, data, prof, executable=(e.get("executable") is True), subkind=str(e.get("subkind") or ""), secrets=list(e.get("secrets") or [])))

        for (prof, esc, sname), files in sorted(skill_groups.items()):
            if Path("SKILL.md") not in files:
                raise SafetyRefusalError("missing_skill_entry", "Listed Skill has no verified SKILL.md")
            meta, bdy = parse_frontmatter(files[Path("SKILL.md")][0].decode("utf-8"))
            digest = hashlib.sha256()
            for rel_p, (fdata, _) in sorted(files.items()):
                digest.update(rel_p.as_posix().encode("utf-8") + b"\0" + fdata + b"\0")
            inv_by_prof[prof].skills.append(DiscoveredSkill(sname, esc, in_dir / f"files/{prof}/{esc}/skills/{sname}", meta, bdy, digest.hexdigest(), prof, auth_root=in_dir, verified_files=files))

        raw_t = (args.target or "same").strip()
        if raw_t.lower() == "same":
            target_profiles = list(dict.fromkeys(inv_by_prof.keys()))
            if not target_profiles:
                target_profiles = sorted(wanted_profiles) if wanted_profiles is not None else effective_profiles
        else:
            target_profiles = list(dict.fromkeys(resolve_profile(t) for t in raw_t.split(",") if t.strip()))

        bdir = Path(args.backup_dir) if args.backup_dir else None
        # Validate BackupManager BEFORE creating pre-backup snapshot so invalid --backup-dir fails cleanly
        same_backups = (
            BackupManager(bdir, home=home, workspace=ws, dry_run=args.dry_run, product_roots=configured_product_roots(target_profiles, ws, home))
            if raw_t.lower() == "same" else
            BackupManager(bdir, home=home, workspace=ws, dry_run=args.dry_run, product_roots=configured_product_roots(target_profiles, ws, home))
        )

        pre_backup_info: dict[str, Any] | None = None
        if pre_backup_path is not None:
            if is_inside_autoload_dir(pre_backup_path, ws, home, configured_product_roots(target_profiles, ws, home)):
                raise SafetyRefusalError("unsafe_output_dir", "Pre-backup folder sits inside an auto-loaded product path")
            if args.dry_run:
                pre_backup_info = {
                    "dir": str(pre_backup_path), "profiles": target_profiles,
                    "exported_count": None, "dry_run_planned": True,
                }
            else:
                snap_count = _snapshot_profiles_to_dir(
                    pre_backup_path, profiles=target_profiles, ws=ws, home=home, scope=args.scope, categories=wanted_categories,
                )
                pre_backup_info = {
                    "dir": str(pre_backup_path), "profiles": target_profiles,
                    "exported_count": snap_count, "dry_run_planned": False,
                }

        exec_kw = dict(workspace=ws, home=home, scope=args.scope, redact_secrets=args.redact_secrets, activate_hooks=args.activate_hooks, allow_broaden_scope=args.allow_broaden_scope, allow_git_tracked_secrets=args.allow_git_tracked_secrets, strict_conflicts=args.strict_conflicts, backup_dir=bdir, dry_run=args.dry_run)
        if raw_t.lower() == "same":
            backups = same_backups
            comb_act, comb_warn, comb_bak, fcode = [], [], [], 0
            for prof, pinv in inv_by_prof.items():
                sp, sc = execute_inventories_to_targets([pinv], [prof], backup_manager=backups, **exec_kw)
                comb_act.extend(sp["actions"])
                comb_warn.extend(sp["warnings"])
                comb_bak.extend(b for b in sp["backups"] if b not in comb_bak)
                fcode = max(fcode, sc)
            out_payload: dict[str, Any] = {
                "ok": True, "command": "import-device", "version": SCHEMA_VERSION, "dry_run": args.dry_run,
                "target": "same", "redact_secrets": args.redact_secrets, **_migration_action_report(comb_act),
                "backups": comb_bak, "warnings": comb_warn,
                "verification": {
                    "manifest_sha256": "verified",
                    "input_kind": input_meta["input_kind"],
                    **({"archive_sha256": input_meta["archive_sha256"]} if input_meta["archive_sha256"] else {}),
                    "native_ide_runtime": "not-run",
                },
            }
            if pre_backup_info is not None:
                out_payload["pre_backup"] = pre_backup_info
            return out_payload, fcode

        payload, code = execute_inventories_to_targets(list(inv_by_prof.values()), target_profiles, is_bundle_import=True, **exec_kw)
        payload["command"], payload["version"] = "import-device", SCHEMA_VERSION
        if isinstance(payload.get("verification"), dict):
            payload["verification"]["input_kind"] = input_meta["input_kind"]
            if input_meta["archive_sha256"]:
                payload["verification"]["archive_sha256"] = input_meta["archive_sha256"]
        if pre_backup_info is not None:
            payload["pre_backup"] = pre_backup_info
        return payload, code


def infer_mcp_style_from_key(key_path: str, fmt: str, path: Path) -> str:
    if fmt == "toml" or path.suffix.lower() == ".toml":
        return "vibe_toml" if ".vibe" in path.parts else "codex_toml"
    parts = split_key_path(key_path)
    leaf = parts[-1] if parts else ""
    if parts == ["mcp", "servers"] or leaf == "mcp" or "opencode" in path.name:
        return "opencode"
    if parts == ["servers"] or (".vscode" in path.parts and leaf == "servers"):
        return "vscode"
    if leaf == "context_servers":
        return "zed"
    if ".gemini" in path.parts and path.name == "settings.json":
        return "gemini-cli"
    if "windsurf" in path.parts:
        return "windsurf"
    return "antigravity" if "antigravity" in path.parts else "mcpServers"


def cmd_patch_mcp(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    ws_lex, home_lex = _lexical_abs(args.workspace), _lexical_abs(args.home)
    ws, home = ws_lex.resolve(), home_lex.resolve()
    src_lex, _ = _resolve_cli_endpoint(args.src_file, ws_lex=ws_lex, ws=ws, home_lex=home_lex, home=home, label="patch_mcp_src")
    src_f = src_lex.resolve()
    if not src_f.is_file():
        raise SafetyRefusalError("missing_src_file", f"Source MCP file does not exist: {src_f}")
    dst_f, dst_auth = _resolve_cli_endpoint(args.dst_file, ws_lex=ws_lex, ws=ws, home_lex=home_lex, home=home, label="patch_mcp_dst", forbid_root=True)
    s_style = infer_mcp_style_from_key(args.src_key_path, args.src_format, src_f)
    dst_key = args.dst_key_path or ("mcp_servers" if args.dst_format == "toml" or dst_f.suffix.lower() == ".toml" else "mcpServers")
    d_style = infer_mcp_style_from_key(dst_key, args.dst_format, dst_f)
    wanted_servers = None if args.servers is None else list(dict.fromkeys(x.strip() for x in args.servers.split(",") if x.strip()))
    if wanted_servers == []:
        raise SafetyRefusalError("invalid_servers", "Specify at least one server name for --servers, or omit it to patch all.")
    selected = list(read_mcp_file(src_f, args.src_key_path, s_style, fmt=args.src_format).values())
    missing_servers: list[dict[str, Any]] = []
    if wanted_servers is not None:
        by_name = {s.name: s for s in selected}
        selected = [by_name[w] for w in wanted_servers if w in by_name]
        missing_servers = [act("mcp", w, "deferred", dst_f, reason="server_not_found") for w in wanted_servers if w not in by_name]
    backups = BackupManager(Path(args.backup_dir) if args.backup_dir else None, home=home, workspace=ws, dry_run=args.dry_run)
    warnings: list[dict[str, Any]] = []
    res = apply_mcp_servers_to_file(
        selected, dst_path=dst_f, dst_key_path=dst_key, dst_style=d_style, dst_fmt=args.dst_format,
        redact_secrets=args.redact_secrets, allow_git_tracked_secrets=args.allow_git_tracked_secrets,
        claude_local_fallback_file=None, workspace=ws, auth_root=dst_auth, backups=backups, warnings=warnings, dry_run=args.dry_run,
        preserve_json_target_shapes=True,
    )
    all_actions = [*missing_servers, *res]
    return _subcommand_outcome_payload("patch-mcp", args, all_actions, backups, warnings, deferred=[a for a in all_actions if a["outcome"] == "deferred"])


def cmd_sync_skills(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    """Copy verified SKILL.md folders from any profile or directory to any tool's skills dir."""
    if (args.src_dir is None) == (args.src_profile is None):
        raise SafetyRefusalError("invalid_skill_source", "Provide exactly one of --src-dir or --src-profile.")
    wanted = None if args.skills is None else [x.strip() for x in args.skills.split(",") if x.strip()]
    if wanted == []:
        raise SafetyRefusalError("invalid_skills", "Specify at least one name for --skills, or omit it to sync all.")
    ws_lex, home_lex = _lexical_abs(args.workspace), _lexical_abs(args.home)
    ws, home = ws_lex.resolve(), home_lex.resolve()
    dst_root, dst_parent_auth = _resolve_cli_endpoint(args.dst_dir, ws_lex=ws_lex, ws=ws, home_lex=home_lex, home=home, label="sync_skills_dst", forbid_root=True)
    dst_auth_root = dst_parent_auth if dst_parent_auth in (ws, home) else dst_root.resolve(strict=False)

    excluded: list[dict[str, str]] = []
    if args.src_dir is not None:
        src_lex, src_parent_auth = _resolve_cli_endpoint(args.src_dir, ws_lex=ws_lex, ws=ws, home_lex=home_lex, home=home, label="sync_skills_src")
        src_root = src_lex.resolve()
        if not src_root.is_dir():
            raise SafetyRefusalError("missing_src_dir", f"Source skills directory does not exist: {src_root}")
        src_auth = src_parent_auth if src_parent_auth in (ws, home) else src_root
        skills = _discover_skills_in_dir(src_root, src_auth, scope="custom", profile="custom", skip_hidden=True, workspace=ws, home=home, excluded=excluded, dir_label="sync_skills_src")
    else:
        inv = discover_profile(args.src_profile, ws, home, args.scope, {"skills"})
        skills = inv.skills
        excluded.extend(inv.excluded)

    actions: list[dict[str, Any]] = []
    by_name: dict[str, list[DiscoveredSkill]] = {}
    for s in skills:
        by_name.setdefault(s.name, []).append(s)
    target_names = list(dict.fromkeys(wanted)) if wanted is not None else list(by_name.keys())

    backups = BackupManager(Path(args.backup_dir) if args.backup_dir else None, home=home, workspace=ws, dry_run=args.dry_run)
    warnings: list[dict[str, Any]] = []
    for name in target_names:
        cands = by_name.get(name)
        if not cands:
            actions.append(act("skills", name, "deferred", dst_root / name, reason="skill_not_found"))
            continue
        sk = cands[0]
        if any(other.digest != sk.digest for other in cands[1:]):
            actions.append(act("skills", name, "conflict", dst_root / name, reason="conflicting_skill_variants_across_scopes"))
            continue
        dst_dir = dst_root / sk.name
        validate_contained(dst_dir, dst_auth_root, f"target_skill:{sk.name}")
        if dst_dir.resolve(strict=False) == sk.directory.resolve(strict=False):
            actions.append(act("skills", sk.name, "noop", dst_dir))
            continue
        alt_md, notes = _synthesize_skill_frontmatter(sk) if args.synthesize_frontmatter else (None, [])
        actions.append(_write_skill_to_directory(
            sk, dst_dir, dst_auth_root, alt_md=alt_md, notes=notes, auth_src=sk.auth_root or (ws if sk.scope == "project" else home),
            allow_git_tracked_secrets=args.allow_git_tracked_secrets, backups=backups,
            warnings=warnings, dry_run=args.dry_run, redact_secrets=args.redact_secrets,
        ))
    return _subcommand_outcome_payload("sync-skills", args, actions, backups, warnings, deferred=[a for a in actions if a["outcome"] == "deferred"], excluded=excluded)


def cmd_copy_files(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    """Generic out-of-band full-copy primitive (never symlinks) for any file or directory."""
    ws_lex, home_lex = _lexical_abs(args.workspace), _lexical_abs(args.home)
    ws, home = ws_lex.resolve(), home_lex.resolve()
    src_raw = Path(args.src).expanduser()
    if src_raw.is_symlink() and not src_raw.exists():
        raise SafetyRefusalError("broken_symlink", f"Source is a broken symlink: {src_raw}")
    if not src_raw.exists():
        raise SafetyRefusalError("missing_src", f"Source path does not exist: {src_raw}")
    src_lex, src_parent_auth = _resolve_cli_endpoint(src_raw, ws_lex=ws_lex, ws=ws, home_lex=home_lex, home=home, label="copy_files_src")
    src = src_lex.resolve()
    src_auth = src_parent_auth if src_parent_auth in (ws, home) else (src.parent if src.is_file() else src)
    dst_lex, dst_parent_auth = _resolve_cli_endpoint(args.dst, ws_lex=ws_lex, ws=ws, home_lex=home_lex, home=home, label="copy_files_dst", forbid_root=True)
    if src.is_dir() and src in dst_lex.resolve(strict=False).parents:
        raise SafetyRefusalError("copy_destination_under_source", "Choose a copy destination outside the source directory.")

    backups = BackupManager(Path(args.backup_dir) if args.backup_dir else None, home=home, workspace=ws, dry_run=args.dry_run)
    warnings: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    actions: list[dict[str, Any]] = []
    ctx = _WriteCtx(backups=backups, warnings=warnings, dry_run=args.dry_run, allow_git_tracked_secrets=args.allow_git_tracked_secrets)

    def _copy_one(src_file: Path, dst_file: Path, dst_auth: Path, item_name: str) -> dict[str, Any]:
        validate_contained(dst_file, dst_auth, f"copy_files_dst:{item_name}")
        for parent in dst_file.parents:
            if parent.is_file():
                return act("files", item_name, "conflict", dst_file, reason="destination_parent_is_file")
            if parent.is_dir():
                break
        data, _, has_sec = _prepare_resource_bytes(src_file.read_bytes(), args.redact_secrets)
        exe = os.name != "nt" and bool(src_file.stat().st_mode & stat.S_IXUSR)
        return _write_or_compare_target_bytes("files", item_name, dst_file, data, auth_root=dst_auth, ctx=ctx, src_path=src_file, has_secrets=has_sec, executable=exe, check_exec_mode=True, conflict_reason="existing_target_file_differs")

    if src.is_file():
        dst_file = (dst_lex / src.name) if (dst_lex.exists() and dst_lex.is_dir()) else dst_lex
        dst_auth = dst_parent_auth if dst_parent_auth in (ws, home) else dst_file.parent.resolve(strict=False)
        actions.append(_copy_one(src, dst_file, dst_auth, src.name))
    elif src.is_dir():
        dst_auth = dst_parent_auth if dst_parent_auth in (ws, home) else dst_lex.resolve(strict=False)
        validate_contained(dst_lex, dst_auth, "copy_files_dst_dir")
        for p in _iter_contained_files(src, src_auth, "copy_files_src", workspace=ws, home=home, excluded=excluded, record_excluded_assets=True):
            rel = p.relative_to(src)
            actions.append(_copy_one(p, dst_lex / rel, dst_auth, rel.as_posix()))

    return _subcommand_outcome_payload("copy-files", args, actions, backups, warnings, excluded=excluded)


EPILOG_COMMON = """Exit codes:
  0  Success (isolated conflicts or agent_handoff items are reported in stdout JSON).
  2  Invalid CLI usage or safety refusal (symlink escape, existing output path,
     unsafe backup path, or Git-tracked secret target refusal).
  3  Unresolved conflicts, agent_handoff, or deferred items when --strict-conflicts is passed.
  4  Doctor diagnostics detected findings breaching --fail-on-issues or --fail-on error|warning.
"""


def _add_workspace_home_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--workspace", default=".", help="Workspace project directory (default: .).")
    parser.add_argument("--home", default=str(Path.home()), help="User home directory (default: ~).")


def _add_scope_and_categories_args(parser: argparse.ArgumentParser, scope_help: str = "Scope filter.") -> None:
    parser.add_argument("--scope", choices=("project", "user", "all"), default="all", help=scope_help)
    parser.add_argument("--categories", default="all", help="Comma-separated categories or 'all'.")


def _add_write_safety_args(parser: argparse.ArgumentParser, *, include_hooks_and_scope: bool = False) -> None:
    parser.add_argument("--redact-secrets", action="store_true", help="Replace secrets with env placeholders instead of copying out-of-band.")
    if include_hooks_and_scope:
        parser.add_argument("--activate-hooks", action="store_true", help="Activate compatible hooks instead of returning agent_handoff.")
        parser.add_argument("--allow-broaden-scope", action="store_true", help="Merge glob rules into root instructions when target lacks file-glob rules.")
    parser.add_argument("--allow-git-tracked-secrets", action="store_true", help="Allow writing literal secrets into Git-tracked files.")
    parser.add_argument("--strict-conflicts", action="store_true", help="Exit with code 3 when conflicts, deferred, or agent_handoff items remain.")
    parser.add_argument("--backup-dir", default=None, help="Opt-in private 0700 backup directory before overwriting existing files (none created by default).")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions with zero filesystem writes.")


def _add_output_format_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--format",
        dest="output_format",
        choices=("json", "pretty", "markdown", "sarif"),
        default=argparse.SUPPRESS,
        help="Output format: json (default), pretty (terminal summary), markdown (PR report), or sarif (SARIF 2.1.0 for doctor).",
    )
    parser.add_argument("--color", dest="force_color", action="store_const", const=True, default=argparse.SUPPRESS, help="Force ANSI colors in pretty output.")
    parser.add_argument("--no-color", dest="force_color", action="store_const", const=False, default=argparse.SUPPRESS, help="Disable ANSI colors in pretty output.")


def _use_ansi_color(force_color: bool | None) -> bool:
    if force_color is True:
        return True
    if force_color is False:
        return False
    if os.environ.get("NO_COLOR") is not None:
        return False
    return bool(getattr(sys.stdout, "isatty", lambda: False)())


def _ansi(text: str, code: str, enabled: bool) -> str:
    return f"\x1b[{code}m{text}\x1b[0m" if enabled else text


def _normalize_sarif_uri(raw_path: str) -> str:
    p = raw_path.replace("\\", "/")
    if p.startswith("$WORKSPACE/"):
        return p[len("$WORKSPACE/") :]
    return p


def _format_sarif(payload: dict[str, Any]) -> str:
    findings = payload.get("findings") or []
    rule_map: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []
    sev_map = {"error": "error", "warning": "warning", "info": "note"}
    for f in findings:
        rid = str(f.get("code") or "finding")
        level = sev_map.get(str(f.get("severity") or "warning"), "warning")
        msg = str(f.get("message") or f.get("suggestion") or rid)
        if rid not in rule_map:
            rule_map[rid] = {
                "id": rid,
                "shortDescription": {"text": rid.replace("_", " ")},
                "defaultConfiguration": {"level": level},
                **({"help": {"text": str(f["hint"])}} if f.get("hint") else {}),
            }
        entry: dict[str, Any] = {
            "ruleId": rid,
            "level": level,
            "message": {"text": msg},
        }
        raw_path = f.get("path")
        if raw_path:
            phys: dict[str, Any] = {"artifactLocation": {"uri": _normalize_sarif_uri(str(raw_path))}}
            try:
                start_line = int(f["line"]) if f.get("line") is not None else 0
            except (TypeError, ValueError):
                start_line = 0
            if start_line >= 1:
                reg: dict[str, Any] = {"startLine": start_line}
                try:
                    start_col = int(f["col"]) if f.get("col") is not None else 0
                except (TypeError, ValueError):
                    start_col = 0
                if start_col >= 1:
                    reg["startColumn"] = start_col
                phys["region"] = reg
            entry["locations"] = [{"physicalLocation": phys}]
        results.append(entry)
    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "agent-skills-setup",
                        "informationUri": "https://github.com/Luckycat133/skills-repo",
                        "version": SCHEMA_VERSION,
                        "rules": list(rule_map.values()),
                    }
                },
                "results": results,
            }
        ],
    }
    return json.dumps(sarif, indent=2, ensure_ascii=False)


def _format_pretty(subcmd: str, payload: dict[str, Any], elapsed_ms: float, *, color: bool) -> str:
    ms_str = f"{elapsed_ms:.0f}ms" if elapsed_ms >= 10 else f"{elapsed_ms:.1f}ms"
    bold = lambda s: _ansi(s, "1", color)
    dim = lambda s: _ansi(s, "2", color)
    red = lambda s: _ansi(s, "1;31", color)
    yellow = lambda s: _ansi(s, "1;33", color)
    cyan = lambda s: _ansi(s, "1;36", color)
    green = lambda s: _ansi(s, "1;32", color)

    lines: list[str] = [f"{bold('agent-skills-setup')} {cyan(subcmd)} {dim(f'(v{SCHEMA_VERSION}, {ms_str})')}"]
    if not payload.get("ok", True):
        lines.append(f"  {red('ERROR')} [{payload.get('error', 'error')}]: {payload.get('message', '')}")
        return "\n".join(lines)

    if subcmd == "doctor":
        c = payload.get("counts", {})
        status = green("HEALTHY") if payload.get("healthy") else red("ISSUES FOUND")
        sup = int(payload.get("suppressed_count") or 0)
        bsl = int(payload.get("baselined_count") or 0)
        extra_meta = ""
        if sup:
            extra_meta += f" | suppressed={sup}"
        if bsl:
            extra_meta += f" | baselined={bsl}"
        lines.append(
            f"  Status: {status} | errors={red(str(c.get('error', 0)))} "
            f"warnings={yellow(str(c.get('warning', 0)))} info={cyan(str(c.get('info', 0)))} "
            f"| profiles={payload.get('profiles_checked', 0)}{extra_meta}"
        )
        for f in payload.get("findings") or []:
            sev = str(f.get("severity", "info"))
            badge = red("✖ ERROR") if sev == "error" else (yellow("▲ WARN ") if sev == "warning" else cyan("i INFO "))
            code_id = str(f.get("code", ""))
            loc = str(f.get("path") or f.get("suggestion") or "")
            extra = f" [{f['server']}: {f['package']}]" if f.get("server") and f.get("package") else ""
            if f.get("pattern"):
                extra += f" [{f['server']}: {f['pattern']}]" if f.get("server") else f" [{f['pattern']}]"
            if f.get("codepoints"):
                extra += f" ({', '.join(f['codepoints'][:4])})"
            lines.append(f"  {badge}  {bold(code_id):<34}  {loc}{extra}")
        return "\n".join(lines)

    if subcmd == "diff":
        drifted = payload.get("drifted", False)
        badge = yellow("DRIFT") if drifted else green("IN SYNC")
        fp_mode = payload.get("fingerprint_mode", "ephemeral_hmac_sha256")
        lines.append(f"  Status: {badge} | source={bold(str(payload.get('source', '')))} | fingerprint={dim(str(fp_mode))}")
        for t in payload.get("targets") or []:
            tc = t.get("counts", {})
            tname = str(t.get("profile") or t.get("target") or "")
            lines.append(
                f"  Target {bold(tname)}: "
                f"identical={green(str(tc.get('identical', 0)))} "
                f"diverged={yellow(str(tc.get('diverged', 0)))} "
                f"only_source={cyan(str(tc.get('only_in_source', 0)))} "
                f"only_target={cyan(str(tc.get('only_in_target', 0)))}"
            )
            for item in t.get("diverged") or []:
                lbl = item.get("key", "") if isinstance(item, dict) else str(item)
                lines.append(f"    {yellow('~ DIVERGED')}   {lbl}")
            for item in t.get("only_in_source") or []:
                lbl = item.get("key", "") if isinstance(item, dict) else str(item)
                lines.append(f"    {cyan('+ SOURCE')}     {lbl}")
            for item in t.get("only_in_target") or []:
                lbl = item.get("key", "") if isinstance(item, dict) else str(item)
                lines.append(f"    {cyan('- TARGET')}     {lbl}")
        return "\n".join(lines)

    if subcmd in ("migrate", "import-device", "sync-skills", "patch-mcp", "copy-files"):
        actions = payload.get("actions") or []
        summary = payload.get("summary") or {}
        dry = " (dry-run)" if payload.get("dry_run") else ""
        parts = [f"{k}={v}" for k, v in summary.items()] if summary else [f"actions={len(actions)}"]
        lines.append(f"  Result{dry}: {green('OK')} | " + " ".join(parts))
        if isinstance(pb := payload.get("pre_backup"), dict):
            pb_state = "planned" if pb.get("dry_run_planned") else f"saved ({pb.get('exported_count', 0)} items)"
            lines.append(f"  Pre-backup: {bold(str(pb.get('dir', '')))} [{pb_state}]")
        for a in actions[:40]:
            outc = str(a.get("outcome", ""))
            tag = green("✓ MIGRATED") if outc == "migrated" else (
                dim("· NOOP    ") if outc == "noop" else (
                    yellow("! HANDOFF ") if outc == "agent_handoff" else red(f"✖ {outc.upper():<8}")
                )
            )
            sec_tag = dim(" [0600 secret]") if a.get("has_secrets") else ""
            dest = a.get("destination") or a.get("intended_target") or a.get("target") or a.get("reason") or ""
            lines.append(f"  {tag}  {a.get('category', '')}:{a.get('id', '')} -> {dest}{sec_tag}")
        return "\n".join(lines)

    if subcmd == "inspect":
        profs = payload.get("profiles") or []
        lines.append(f"  Profiles scanned: {len(profs)} | scope={payload.get('scope', 'all')}")
        for pr in profs:
            cnt = pr.get("counts") or {}
            nonzero = ", ".join(f"{k}={v}" for k, v in cnt.items() if v)
            if nonzero:
                lines.append(f"  {green('●')} {bold(str(pr.get('profile', ''))):<18} {nonzero}")
        return "\n".join(lines)

    if subcmd == "export-device":
        target_label = payload.get("archive_path") or payload.get("output_dir") or payload.get("output") or ""
        extra = ""
        if payload.get("archive_sha256"):
            extra += f" | sha256={str(payload['archive_sha256'])[:12]}..."
        if payload.get("encrypted"):
            extra += " | encrypted=AES-256-CBC"
        if payload.get("handoff_prompt_path"):
            extra += f" | handoff={payload['handoff_prompt_path']}"
        lines.append(
            f"  Bundle: {bold(str(target_label))} | entries={payload.get('exported_count', len(payload.get('entries') or []))} "
            f"| redact_secrets={payload.get('redact_secrets', False)}{extra}"
        )
        return "\n".join(lines)

    lines.append(json.dumps(payload, indent=2, ensure_ascii=False))
    return "\n".join(lines)


def _md_cell(val: Any) -> str:
    return str(val or "").replace("\r", " ").replace("\n", " ").replace("|", "\\|")


def _format_markdown(subcmd: str, payload: dict[str, Any], elapsed_ms: float) -> str:
    ms_str = f"{elapsed_ms:.0f}ms" if elapsed_ms >= 10 else f"{elapsed_ms:.1f}ms"
    lines: list[str] = [f"# agent-skills-setup: `{subcmd}` (`v{SCHEMA_VERSION}`, {ms_str})", ""]
    if not payload.get("ok", True):
        lines.append(f"- **Error**: `{payload.get('error', 'error')}` — {payload.get('message', '')}")
        return "\n".join(lines)

    if subcmd == "doctor":
        c = payload.get("counts", {})
        sup = int(payload.get("suppressed_count") or 0)
        bsl = int(payload.get("baselined_count") or 0)
        extra_md = ""
        if sup:
            extra_md += f" | **Suppressed**: `{sup}`"
        if bsl:
            extra_md += f" | **Baselined**: `{bsl}`"
        lines.append(f"- **Healthy**: `{payload.get('healthy')}` | **Errors**: `{c.get('error', 0)}` | **Warnings**: `{c.get('warning', 0)}` | **Info**: `{c.get('info', 0)}`{extra_md}")
        fnds = payload.get("findings") or []
        if fnds:
            lines.extend(["", "| Severity | Code | Path / Target | Details |", "| --- | --- | --- | --- |"])
            for f in fnds:
                detail = _md_cell(f.get("message") or f.get("suggestion") or "")
                lines.append(f"| `{_md_cell(f.get('severity', ''))}` | `{_md_cell(f.get('code', ''))}` | `{_md_cell(f.get('path', ''))}` | {detail} |")
        return "\n".join(lines)

    if subcmd == "diff":
        lines.append(f"- **Source**: `{payload.get('source', '')}` | **Drifted**: `{payload.get('drifted', False)}` | **Fingerprint Mode**: `{payload.get('fingerprint_mode', '')}`")
        targets = payload.get("targets") or []
        if targets:
            lines.extend(["", "| Target | Identical | Diverged | Only in Source | Only in Target |", "| --- | ---: | ---: | ---: | ---: |"])
            for t in targets:
                tc = t.get("counts", {})
                tname = _md_cell(t.get("profile") or t.get("target") or "")
                lines.append(f"| `{tname}` | {tc.get('identical', 0)} | {tc.get('diverged', 0)} | {tc.get('only_in_source', 0)} | {tc.get('only_in_target', 0)} |")
        return "\n".join(lines)

    if subcmd in ("migrate", "import-device", "sync-skills", "patch-mcp", "copy-files"):
        actions = payload.get("actions") or []
        lines.append(f"- **Dry Run**: `{payload.get('dry_run', False)}` | **Actions**: `{len(actions)}`")
        if actions:
            lines.extend(["", "| Outcome | Category | ID | Target / Reason |", "| --- | --- | --- | --- |"])
            for a in actions[:50]:
                dest = _md_cell(a.get("destination") or a.get("intended_target") or a.get("target") or a.get("reason") or "")
                lines.append(f"| `{_md_cell(a.get('outcome', ''))}` | `{_md_cell(a.get('category', ''))}` | `{_md_cell(a.get('id', ''))}` | `{dest}` |")
        return "\n".join(lines)

    if subcmd == "inspect":
        profs = payload.get("profiles") or []
        lines.append(f"- **Scope**: `{payload.get('scope', 'all')}` | **Profiles scanned**: `{len(profs)}`")
        rows = [(pr.get("profile", ""), ", ".join(f"{k}={v}" for k, v in (pr.get("counts") or {}).items() if v)) for pr in profs]
        active = [(p, d) for p, d in rows if d]
        if active:
            lines.extend(["", "| Profile | Discovered Context |", "| --- | --- |"])
            for p, d in active:
                lines.append(f"| `{p}` | {d} |")
        return "\n".join(lines)

    lines.append("```json")
    lines.append(json.dumps(payload, indent=2, ensure_ascii=False))
    lines.append("```")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    fmt_cls = argparse.RawDescriptionHelpFormatter
    p = argparse.ArgumentParser(
        prog="migrate_context.py", description=__doc__, formatter_class=fmt_cls,
        epilog=(
            "Examples:\n"
            "  python3 scripts/migrate_context.py inspect --workspace . --scope all\n"
            "  python3 scripts/migrate_context.py migrate --source cursor --target claude-code --workspace .\n"
            "  python3 scripts/migrate_context.py migrate --source cursor --target codex --redact-secrets --dry-run\n"
            "  python3 scripts/migrate_context.py export-device --output ~/context-transfer --profiles all\n"
            "  python3 scripts/migrate_context.py import-device --input ~/context-transfer --target same\n"
            "  python3 scripts/migrate_context.py sync-skills --src-profile claude --dst-dir ~/.trae-cn/skills\n"
            "  python3 scripts/migrate_context.py patch-mcp --src-file ~/.junie/mcp/mcp.json --src-key-path mcpServers --dst-file .vscode/mcp.json --dst-key-path servers\n"
            "  python3 scripts/migrate_context.py copy-files --src .forge/commands --dst .qoder/commands\n\n"
            + EPILOG_COMMON
        ),
    )
    _add_output_format_args(p)
    sub = p.add_subparsers(dest="subcommand", required=True)

    def _sub(name: str, help_text: str, example: str, handler: Any) -> argparse.ArgumentParser:
        sp = sub.add_parser(name, help=help_text, epilog=f"Example:\n  {example}\n\n" + EPILOG_COMMON, formatter_class=fmt_cls)
        _add_output_format_args(sp)
        sp.set_defaults(func=handler)
        return sp

    plp = _sub("list-profiles", "List supported canonical profile IDs and aliases as JSON.", "python3 scripts/migrate_context.py list-profiles --search claude", cmd_list_profiles)
    plp.add_argument("--search", default=None, help="Optional case-insensitive filter across profile IDs and aliases.")

    pdoc = _sub("doctor", "Read-only, zero-secret-leak diagnostics for workspace and profile context.", "python3 scripts/migrate_context.py doctor --workspace . --scope all --summary", cmd_doctor)
    _add_workspace_home_args(pdoc)
    pdoc.add_argument("--profiles", default="all", help="Comma-separated profile names or 'all'.")
    pdoc.add_argument("--scope", choices=("project", "user", "all"), default="all", help="Scope to diagnose.")
    pdoc.add_argument("--summary", action="store_true", help="Return counts without full findings list.")
    pdoc.add_argument("--fail-on-issues", action="store_true", help="Exit with code 4 when error-level findings are detected.")
    pdoc.add_argument("--fail-on", choices=("error", "warning"), default=None, help="Fail with exit code 4 on 'error' or 'warning' (and higher) findings.")
    pdoc.add_argument("--ignore-code", action="append", default=None, help="Comma-separated (or repeatable) finding code(s) to suppress.")
    pdoc.add_argument("--baseline", default=None, help="Zero-secret JSON baseline file of accepted finding fingerprints to exclude.")
    pdoc.add_argument("--write-baseline", default=None, help="Write current non-suppressed finding fingerprints to a zero-secret JSON baseline file.")

    pi = _sub("inspect", "Bounded discovery of profiles, context objects, secret key fingerprints, and exclusions.", "python3 scripts/migrate_context.py inspect --workspace . --profiles antigravity,claude-code,codex --summary", cmd_inspect)
    _add_workspace_home_args(pi)
    pi.add_argument("--profiles", default="all", help="Comma-separated profile names or 'all' (run inspect --list-profiles to view all 55).")
    _add_scope_and_categories_args(pi)
    pi.add_argument("--summary", action="store_true", help="Return compact category counts and secret key names instead of every item.")
    pi.add_argument("--list-profiles", action="store_true", help="Return all supported canonical profile IDs and aliases as JSON without scanning.")

    pd = _sub("diff", "Read-only, zero-secret-leak drift comparison between a source profile and target profile(s).", "python3 scripts/migrate_context.py diff --source cursor --target claude-code --scope all", cmd_diff)
    pd.add_argument("--source", required=True, help="Source profile name.")
    pd.add_argument("--target", required=True, help="Comma-separated target profile name(s).")
    _add_workspace_home_args(pd)
    _add_scope_and_categories_args(pd, "Scope to compare.")
    pd.add_argument("--summary", action="store_true", help="Return compact drift counts per target without item lists.")
    pd.add_argument("--fail-on-drift", action="store_true", help="Exit with code 3 when drift is detected.")

    pm = _sub("migrate", "Migrate context (and secrets out-of-band in 0600 mode by default) between profiles.", "python3 scripts/migrate_context.py migrate --source cursor --target claude-code --scope project", cmd_migrate)
    pm.add_argument("--source", required=True, help="Source profile name or 'all'.")
    pm.add_argument("--target", required=True, help="Comma-separated target profile name(s).")
    _add_workspace_home_args(pm)
    _add_scope_and_categories_args(pm, "Scope to migrate.")
    _add_write_safety_args(pm, include_hooks_and_scope=True)

    pe = _sub("export-device", "Prepare a 0700/0600 device-transfer bundle (folder or encrypted single-file archive) plus MIGRATION.md and HANDOFF-PROMPT.md.", "python3 scripts/migrate_context.py export-device --profiles antigravity,trae-cn,claude-code --archive ~/transfer.tar.gz.enc --encrypt-passphrase-env AGENT_SKILLS_PASSPHRASE --handoff-prompt ~/HANDOFF-PROMPT.md", cmd_export_device)
    pe.add_argument("--output", default=None, help="New output folder path (default: ~/context-transfer-<UTC> unless --archive is used; refuses overwrite).")
    pe.add_argument("--archive", default=None, help="Write a deterministic 0600 single-file .tar.gz (or encrypted .tar.gz.enc) archive; omits loose folder if --output is unset.")
    pe.add_argument("--encrypt-passphrase-env", default=None, help="Environment variable holding the OpenSSL AES-256-CBC PBKDF2 passphrase (requires --archive; never echoed).")
    pe.add_argument("--encrypt-passphrase-file", default=None, help="Private non-symlink file holding the OpenSSL AES-256-CBC PBKDF2 passphrase (requires --archive; never echoed).")
    pe.add_argument("--handoff-prompt", default=None, help="Write a zero-secret self-bootstrapping HANDOFF-PROMPT.md descriptor to this new path.")
    _add_workspace_home_args(pe)
    pe.add_argument("--profiles", default="all", help="Comma-separated profile names or 'all'.")
    _add_scope_and_categories_args(pe, "Scope to export.")
    pe.add_argument("--redact-secrets", action="store_true", help="Redact secrets into env placeholders inside the bundle.")
    pe.add_argument("--dry-run", action="store_true", help="Preview bundle as JSON with zero filesystem writes.")

    pimp = _sub("import-device", "Verify SHA-256 checksums and restore or cross-migrate a device-transfer folder or (.tar.gz / .tar.gz.enc) archive.", "python3 scripts/migrate_context.py import-device --input ~/transfer.tar.gz.enc --decrypt-passphrase-env AGENT_SKILLS_PASSPHRASE --pre-backup-dir ~/pre-snapshot --target same", cmd_import_device)
    pimp.add_argument("--input", required=True, help="Transfer folder or .tar.gz / .tar.gz.enc archive created by export-device.")
    pimp.add_argument("--expected-sha256", default=None, help="Expected 64-hex SHA-256 digest of the input archive file (verified before decrypting/unpacking).")
    pimp.add_argument("--decrypt-passphrase-env", default=None, help="Environment variable holding the decryption passphrase for an encrypted archive.")
    pimp.add_argument("--decrypt-passphrase-file", default=None, help="Private non-symlink file holding the decryption passphrase for an encrypted archive.")
    pimp.add_argument("--pre-backup-dir", default=None, help="Snapshot existing destination configs for affected profiles into this new 0700/0600 folder BEFORE modifying any file.")
    pimp.add_argument("--target", default="same", help="'same' (default) or comma-separated target profile(s).")
    pimp.add_argument("--profiles", default="all", help="Comma-separated source profiles from the bundle to restore, or 'all'.")
    _add_workspace_home_args(pimp)
    _add_scope_and_categories_args(pimp, "Scope filter.")
    _add_write_safety_args(pimp, include_hooks_and_scope=True)

    pp = _sub("patch-mcp", "Composable out-of-band MCP server + secret patcher for any JSON/JSONC/TOML client.", "python3 scripts/migrate_context.py patch-mcp --src-file ~/.bob/settings/mcp.json --src-key-path mcpServers --dst-file .codex/config.toml --dst-key-path mcp_servers", cmd_patch_mcp)
    pp.add_argument("--src-file", required=True, help="Source MCP config file.")
    pp.add_argument("--src-key-path", default="mcpServers", help="Dotpath or '/json/pointer' to source MCP map.")
    pp.add_argument("--dst-file", required=True, help="Destination MCP config file.")
    pp.add_argument("--dst-key-path", help="Dotpath or '/json/pointer' to destination MCP map.")
    pp.add_argument("--src-format", choices=("auto", "json", "jsonc", "toml"), default="auto", help="Source format.")
    pp.add_argument("--dst-format", choices=("auto", "json", "toml"), default="auto", help="Destination format.")
    pp.add_argument("--servers", default=None, help="Optional comma-separated server names.")
    _add_workspace_home_args(pp)
    _add_write_safety_args(pp)

    ps = _sub("sync-skills", "Composable SKILL.md folder copier from any profile or directory to any tool's skills dir.", "python3 scripts/migrate_context.py sync-skills --src-profile claude-code --dst-dir ~/.trae-cn/skills", cmd_sync_skills)
    ps.add_argument("--src-dir", default=None, help="Source directory containing <skill>/SKILL.md folders.")
    ps.add_argument("--src-profile", default=None, help="Alternative: discover skills from a built-in profile (e.g. claude-code, antigravity, codex, trae-cn).")
    ps.add_argument("--scope", choices=("project", "user", "all"), default="user", help="Scope filter when --src-profile is used (default: user).")
    ps.add_argument("--dst-dir", required=True, help="Destination skills directory for any cataloged tool.")
    ps.add_argument("--skills", default=None, help="Optional comma-separated skill names to sync.")
    ps.add_argument("--synthesize-frontmatter", action="store_true", help="Synthesize name/description frontmatter when missing in SKILL.md.")
    _add_workspace_home_args(ps)
    _add_write_safety_args(ps)

    pc = _sub("copy-files", "Generic out-of-band full-copy primitive (never symlinks) for any file or directory.", "python3 scripts/migrate_context.py copy-files --src .forge/commands --dst .qoder/commands", cmd_copy_files)
    pc.add_argument("--src", required=True, help="Source file or directory to full-copy.")
    pc.add_argument("--dst", required=True, help="Destination file or directory.")
    _add_workspace_home_args(pc)
    _add_write_safety_args(pc)
    return p


def main(argv: list[str] | None = None) -> int:
    t0 = _time.perf_counter()
    args = build_parser().parse_args(argv)
    out_fmt = getattr(args, "output_format", "json")
    force_color = getattr(args, "force_color", None)
    subcmd = getattr(args, "subcommand", "")
    if out_fmt == "sarif" and subcmd != "doctor":
        err = {
            "ok": False,
            "error": "unsupported_format",
            "message": f"--format sarif is only supported for 'doctor', not '{subcmd}'.",
        }
        print(json.dumps(err, indent=2, ensure_ascii=False))
        return 2
    try:
        payload, code = args.func(args)
    except SafetyRefusalError as exc:
        warn_err(f"ERROR [{exc.code}]: {exc}")
        err_payload = {"ok": False, "error": exc.code, "message": str(exc), "details": exc.details}
        elapsed_ms = (_time.perf_counter() - t0) * 1000.0
        if out_fmt == "pretty":
            print(_format_pretty(subcmd, err_payload, elapsed_ms, color=_use_ansi_color(force_color)))
        elif out_fmt == "markdown":
            print(_format_markdown(subcmd, err_payload, elapsed_ms))
        else:
            print(json.dumps(err_payload, indent=2, ensure_ascii=False))
        return 2
    except (json.JSONDecodeError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        loc = f" (line {getattr(exc, 'lineno', '?')}, col {getattr(exc, 'colno', '?')})" if hasattr(exc, "lineno") else ""
        warn_err(f"PARSE ERROR: {exc.__class__.__name__}{loc}")
        print(json.dumps({"ok": False, "error": "parse_error", "message": f"Configuration syntax error{loc}; inspect structure without printing secret values."}, indent=2))
        return 2
    elapsed_ms = (_time.perf_counter() - t0) * 1000.0
    if out_fmt == "sarif":
        print(_format_sarif(payload))
    elif out_fmt == "pretty":
        print(_format_pretty(subcmd, payload, elapsed_ms, color=_use_ansi_color(force_color)))
    elif out_fmt == "markdown":
        print(_format_markdown(subcmd, payload, elapsed_ms))
    else:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
