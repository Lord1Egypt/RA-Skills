#!/usr/bin/env python3
"""Standalone 8Hats Task Telemetry Layer v1 CLI and importable library.

Zero dependency on Base (agent-setup/) and zero third-party packages (Python 3.9+ stdlib only).
Stores owner-private state in ~/.8hats/tasks.json and ~/.8hats/task-events.jsonl.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import posixpath
import re
import stat
import sys
import tempfile
import time
from typing import Any, BinaryIO, Iterable, Iterator, Optional

try:
    import fcntl  # type: ignore
except ImportError:  # pragma: no cover - Windows fallback
    fcntl = None

TASKS_SCHEMA = "tasks-v1"
EVENTS_SCHEMA = "task-events-v1"
WORK_SLICES_SCHEMA = "au-work-slices-1"
REWORK_PROFILE_SCHEMA = "au-rework-profile-1"
TASK_OUTCOMES_SCHEMA = "au-task-outcomes-1"

TASKS_FILENAME = "tasks.json"
EVENTS_FILENAME = "task-events.jsonl"
STORAGE_DIRNAME = ".8hats"

MAX_TASKS = 24
MIN_TASKS = 1
MAX_ANCHOR_ITEMS = 32

VALID_DOMAINS = frozenset(("business", "engineering", "mixed"))
VALID_SURFACES = frozenset(("app", "cli", "ide", "paseo", "bot"))
VALID_EVENTS = frozenset(("bind", "outcome"))
VALID_OUTCOMES = frozenset(("shipped", "edited_by_hand", "dropped"))
VALID_SOURCES = frozenset(("auto_anchor", "paseo_pill", "skill", "confirm"))

TASK_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")
HARNESS_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
SESSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
UTC_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z$")
TASK_CODE_RE = re.compile(r"^bt_(?:0[1-9]|1[0-9]|2[0-4])$")
WIN_DRIVE_RE = re.compile(r"^([A-Za-z]):[\\/](.*)$")

# Patterns that must never appear in telemetry events or anonymized share projections.
_SECRET_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{16,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
    re.compile(r"\bdev_8hats_[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}"),
    re.compile(r"-----BEGIN [A-Z0-9 ]+PRIVATE KEY-----"),
    re.compile(r"(?i)\b(?:bearer\s+[A-Za-z0-9._-]{16,}|(?:api[_-]?key|secret|password|token)\s*[:=]\s*\S+)"),
)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PATH_RE = re.compile(r"(?:^|[\s\"'])(?:/(?:Users|home|var|tmp|etc|opt|mnt|srv|root|private)/|~/|[A-Za-z]:\\|\\\\[^\s\\]+)")

_TASK_KEYS = frozenset(
    (
        "id",
        "title",
        "domain",
        "target_outcome",
        "hourly_value_usd",
        "anchors",
        "active",
        "created_at",
        "updated_at",
    )
)
_TASK_REQUIRED = frozenset(("id", "title", "domain", "anchors", "active"))
_ANCHOR_KEYS = frozenset(("paths", "paseo_workspaces", "skills"))
_TASKS_ROOT_KEYS = frozenset(("schema", "tasks", "updated_at"))
_EVENT_KEYS = frozenset(("schema", "ts", "session_id", "harness", "surface", "task_id", "event", "outcome", "source"))
_EVENT_REQUIRED = frozenset(("ts", "session_id", "harness", "task_id", "event", "source"))


class TaskTelemetryError(ValueError):
    """Fail-closed error raised by Task Telemetry storage, validation, or CLI."""

    def __init__(self, message: str, *, code: str = "telemetry_error") -> None:
        super().__init__(message)
        self.code = code


class TelemetrySecurityError(TaskTelemetryError):
    """Raised on symlink refusal, unsafe POSIX permissions, or secret/path violations."""


class TelemetryPrivacyError(TaskTelemetryError):
    """Raised when an anonymized share projection fails closed-schema or privacy checks."""


class EventLog(list):
    """List of validated events that also records skipped corrupt JSONL line counts."""

    def __init__(
        self,
        iterable: Iterable[dict[str, Any]] = (),
        *,
        corrupt_count: int = 0,
        corrupt_lines: Optional[list[int]] = None,
    ) -> None:
        super().__init__(iterable)
        self.corrupt_count = int(corrupt_count)
        self.corrupt_lines: list[int] = list(corrupt_lines or [])


def _is_windows() -> bool:
    return os.name == "nt"


def utc_now_iso() -> str:
    """Return current UTC timestamp in strict ISO-8601 Z format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_utc_ts(ts: str) -> datetime:
    if not isinstance(ts, str) or not UTC_TS_RE.fullmatch(ts):
        raise TaskTelemetryError(f"invalid UTC ISO-8601 timestamp: {ts!r}", code="invalid_timestamp")
    try:
        # Python 3.9 datetime.fromisoformat does not accept trailing 'Z'.
        seconds, _, fraction = ts[:-1].partition(".")
        return datetime.fromisoformat(seconds + "." + fraction.ljust(6, "0") + "+00:00")
    except ValueError as exc:
        raise TaskTelemetryError(f"invalid UTC timestamp: {ts!r}", code="invalid_timestamp") from exc


def _contains_secret(text: str) -> bool:
    return any(pattern.search(text) for pattern in _SECRET_PATTERNS)


def _contains_email_or_path(text: str) -> bool:
    if _EMAIL_RE.search(text):
        return True
    if "/" in text or "\\" in text:
        return True
    return False


def storage_dir(home: Optional[str | Path] = None) -> Path:
    """Resolve the ~/.8hats storage directory without following a symlink at the final component.

    Precedence:
    1. Explicit ``home`` argument -> ``Path(home).expanduser() / '.8hats'``
    2. Non-empty ``HATS_HOME`` environment variable -> ``Path(HATS_HOME).expanduser()``
    3. ``HOME`` environment variable (or ``Path.home()``) -> ``<home> / '.8hats'``
    """
    if home is not None:
        return Path(os.path.expanduser(str(home))) / STORAGE_DIRNAME
    hats_home = os.environ.get("HATS_HOME", "").strip()
    if hats_home:
        return Path(os.path.expanduser(hats_home))
    raw_home = str(Path.home()) if _is_windows() else os.environ.get("HOME", str(Path.home()))
    return Path(os.path.expanduser(raw_home)) / STORAGE_DIRNAME


def tasks_path(home: Optional[str | Path] = None) -> Path:
    return storage_dir(home) / TASKS_FILENAME


def events_path(home: Optional[str | Path] = None) -> Path:
    return storage_dir(home) / EVENTS_FILENAME


def _refuse_symlink_or_wrong_type(path: Path, *, expect_dir: bool) -> None:
    if not os.path.lexists(path):
        return
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode):
        raise TelemetrySecurityError(f"refusing symlink: {path}", code="symlink_refused")
    if expect_dir:
        if not stat.S_ISDIR(st.st_mode):
            raise TelemetrySecurityError(f"expected directory, found non-directory: {path}", code="unsafe_path")
    else:
        if not stat.S_ISREG(st.st_mode):
            raise TelemetrySecurityError(f"expected regular file, found special file: {path}", code="unsafe_path")


def _check_private_dir_read(dir_path: Path) -> None:
    _refuse_symlink_or_wrong_type(dir_path, expect_dir=True)
    if not os.path.lexists(dir_path):
        return
    if not _is_windows():
        mode = stat.S_IMODE(os.lstat(dir_path).st_mode)
        if mode & 0o077:
            raise TelemetrySecurityError(
                f"directory {dir_path} has overly permissive mode {oct(mode)} (expected 0o700)",
                code="unsafe_permissions",
            )


def _ensure_private_dir(dir_path: Path) -> None:
    if os.path.lexists(dir_path):
        _refuse_symlink_or_wrong_type(dir_path, expect_dir=True)
        if not _is_windows():
            mode = stat.S_IMODE(os.lstat(dir_path).st_mode)
            if mode & 0o077:
                os.chmod(dir_path, 0o700)
        return
    parent = dir_path.parent
    if os.path.lexists(parent):
        _refuse_symlink_or_wrong_type(parent, expect_dir=True)
    dir_path.mkdir(parents=True, mode=0o700, exist_ok=True)
    _refuse_symlink_or_wrong_type(dir_path, expect_dir=True)
    if not _is_windows():
        os.chmod(dir_path, 0o700)


def _open_private(file_path: Path) -> BinaryIO:
    """Verify the opened object before reading any bytes from it."""
    _check_private_dir_read(file_path.parent)
    _refuse_symlink_or_wrong_type(file_path, expect_dir=False)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(file_path, flags)
    try:
        mode = os.fstat(fd).st_mode
        if not stat.S_ISREG(mode):
            raise TelemetrySecurityError(f"expected regular file: {file_path}", code="unsafe_path")
        if not _is_windows() and mode & 0o077:
            raise TelemetrySecurityError(
                f"file {file_path} has overly permissive mode {oct(stat.S_IMODE(mode))} (expected 0o600)",
                code="unsafe_permissions",
            )
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def _atomic_write_private(file_path: Path, data: bytes) -> None:
    _ensure_private_dir(file_path.parent)
    _refuse_symlink_or_wrong_type(file_path, expect_dir=False)
    fd, tmp_name = tempfile.mkstemp(prefix=".tt-tmp-", dir=str(file_path.parent), text=False)
    tmp_path = Path(tmp_name)
    try:
        if not _is_windows():
            os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if not _is_windows():
            os.chmod(tmp_path, 0o600)
        _refuse_symlink_or_wrong_type(file_path, expect_dir=False)
        os.replace(tmp_path, file_path)
    except BaseException:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise


def _remove_same_lock(path: Path, held: os.stat_result) -> None:
    try:
        if os.path.samestat(held, os.lstat(path)):
            path.unlink()
    except FileNotFoundError:
        pass


@contextmanager
def _append_lock(directory: Path) -> Iterator[None]:
    """Coordinate with Paseo writers, which cannot take a POSIX flock in Node."""
    path = directory / ".task-events.lock"
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    for _ in range(50):
        try:
            fd = os.open(path, flags, 0o600)
        except FileExistsError:
            try:
                lock = os.lstat(path)
            except FileNotFoundError:
                continue
            if not stat.S_ISREG(lock.st_mode) or (not _is_windows() and lock.st_mode & 0o077):
                raise TelemetrySecurityError("unsafe append lock", code="unsafe_path")
            if time.time() - lock.st_mtime > 60:
                _remove_same_lock(path, lock)
            else:
                time.sleep(0.01)
            continue
        try:
            held = os.fstat(fd)
        finally:
            os.close(fd)
        try:
            yield
        finally:
            _remove_same_lock(path, held)
        return
    raise TaskTelemetryError("timed out acquiring task-events lock", code="lock_timeout")


def _append_line_private(file_path: Path, line_bytes: bytes) -> None:
    _ensure_private_dir(file_path.parent)
    with _append_lock(file_path.parent):
        _append_locked(file_path, line_bytes)


def _append_locked(file_path: Path, line_bytes: bytes) -> None:
    _refuse_symlink_or_wrong_type(file_path, expect_dir=False)
    if os.path.lexists(file_path) and not _is_windows():
        mode = stat.S_IMODE(os.lstat(file_path).st_mode)
        if mode & 0o077:
            raise TelemetrySecurityError(
                f"file {file_path} has overly permissive mode {oct(mode)} (expected 0o600)",
                code="unsafe_permissions",
            )
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(str(file_path), flags, 0o600)
    except OSError as exc:
        if exc.errno == getattr(os, "ELOOP", 40):
            raise TelemetrySecurityError(f"refusing symlink: {file_path}", code="symlink_refused") from None
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise TelemetrySecurityError(f"expected regular file: {file_path}", code="unsafe_path")
        if not _is_windows() and st.st_mode & 0o077:
            raise TelemetrySecurityError("unsafe event log mode", code="unsafe_permissions")
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            view = memoryview(line_bytes)
            written = 0
            while written < len(line_bytes):
                n = os.write(fd, view[written:])
                if n <= 0:
                    raise OSError("short write appending telemetry event")
                written += n
            os.fsync(fd)
        finally:
            if fcntl is not None:
                fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_strict_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_task_id(task_id: str, *, allow_unassigned: bool = False) -> str:
    if not isinstance(task_id, str) or not TASK_ID_RE.fullmatch(task_id):
        raise TaskTelemetryError(
            f"invalid task_id {task_id!r}; expected ^[a-z0-9][a-z0-9_-]{{0,47}}$",
            code="invalid_task_id",
        )
    if task_id == "unassigned" and not allow_unassigned:
        raise TaskTelemetryError("task_id 'unassigned' is reserved", code="invalid_task_id")
    return task_id


def _validate_anchor_list(items: Any, *, field_name: str, max_len: int) -> list[str]:
    if not isinstance(items, list):
        raise TaskTelemetryError(f"anchors.{field_name} must be a list", code="invalid_tasks_doc")
    if len(items) > MAX_ANCHOR_ITEMS:
        raise TaskTelemetryError(
            f"anchors.{field_name} exceeds max {MAX_ANCHOR_ITEMS} items",
            code="invalid_tasks_doc",
        )
    seen: set[str] = set()
    cleaned: list[str] = []
    for item in items:
        if not isinstance(item, str) or not item.strip() or len(item) > max_len:
            raise TaskTelemetryError(
                f"anchors.{field_name} entries must be non-empty strings (<= {max_len} chars)",
                code="invalid_tasks_doc",
            )
        if item in seen:
            raise TaskTelemetryError(
                f"anchors.{field_name} contains duplicate entry: {item!r}",
                code="invalid_tasks_doc",
            )
        seen.add(item)
        cleaned.append(item)
    return cleaned


def validate_tasks_doc(doc: Any) -> dict[str, Any]:
    """Validate a tasks-v1 catalog document strictly against TT-02."""
    if not isinstance(doc, dict):
        raise TaskTelemetryError("tasks document must be a JSON object", code="invalid_tasks_doc")
    extra_root = set(doc.keys()) - _TASKS_ROOT_KEYS
    if extra_root:
        raise TaskTelemetryError(
            f"unknown root fields in tasks document: {sorted(extra_root)}",
            code="invalid_tasks_doc",
        )
    if doc.get("schema") != TASKS_SCHEMA:
        raise TaskTelemetryError(
            f"tasks document schema must be {TASKS_SCHEMA!r}",
            code="invalid_tasks_doc",
        )
    if "updated_at" in doc:
        _parse_utc_ts(doc["updated_at"])
    tasks = doc.get("tasks")
    if not isinstance(tasks, list):
        raise TaskTelemetryError("tasks must be an array", code="invalid_tasks_doc")
    if not (MIN_TASKS <= len(tasks) <= MAX_TASKS):
        raise TaskTelemetryError(
            f"tasks must contain between {MIN_TASKS} and {MAX_TASKS} items (got {len(tasks)})",
            code="invalid_tasks_doc",
        )

    seen_ids: set[str] = set()
    for idx, task in enumerate(tasks):
        if not isinstance(task, dict):
            raise TaskTelemetryError(f"task[{idx}] must be an object", code="invalid_tasks_doc")
        keys = set(task.keys())
        extra = keys - _TASK_KEYS
        if extra:
            raise TaskTelemetryError(
                f"task[{idx}] has unknown fields: {sorted(extra)}",
                code="invalid_tasks_doc",
            )
        missing = _TASK_REQUIRED - keys
        if missing:
            raise TaskTelemetryError(
                f"task[{idx}] missing required fields: {sorted(missing)}",
                code="invalid_tasks_doc",
            )
        tid = validate_task_id(task["id"], allow_unassigned=False)
        if tid in seen_ids:
            raise TaskTelemetryError(f"duplicate task id: {tid!r}", code="invalid_tasks_doc")
        seen_ids.add(tid)

        title = task["title"]
        if not isinstance(title, str) or not title.strip() or len(title) > 120:
            raise TaskTelemetryError(f"task {tid!r} title must be 1..120 chars", code="invalid_tasks_doc")

        if not isinstance(task["domain"], str) or task["domain"] not in VALID_DOMAINS:
            raise TaskTelemetryError(
                f"task {tid!r} domain must be one of {sorted(VALID_DOMAINS)}",
                code="invalid_tasks_doc",
            )

        if "target_outcome" in task and task["target_outcome"] is not None:
            to = task["target_outcome"]
            if not isinstance(to, str) or len(to) > 240:
                raise TaskTelemetryError(
                    f"task {tid!r} target_outcome must be string (<=240 chars) or null",
                    code="invalid_tasks_doc",
                )

        if "hourly_value_usd" in task and task["hourly_value_usd"] is not None:
            hv = task["hourly_value_usd"]
            if not _is_strict_number(hv) or not math.isfinite(hv) or hv < 0 or hv > 100000:
                raise TaskTelemetryError(
                    f"task {tid!r} hourly_value_usd must be a finite number in 0..100000 or null",
                    code="invalid_tasks_doc",
                )

        anchors = task["anchors"]
        if not isinstance(anchors, dict) or set(anchors.keys()) != _ANCHOR_KEYS:
            raise TaskTelemetryError(
                f"task {tid!r} anchors must have exact keys {sorted(_ANCHOR_KEYS)}",
                code="invalid_tasks_doc",
            )
        _validate_anchor_list(anchors["paths"], field_name="paths", max_len=512)
        _validate_anchor_list(anchors["paseo_workspaces"], field_name="paseo_workspaces", max_len=128)
        _validate_anchor_list(anchors["skills"], field_name="skills", max_len=128)

        if not isinstance(task["active"], bool):
            raise TaskTelemetryError(f"task {tid!r} active must be boolean", code="invalid_tasks_doc")

        if "created_at" in task:
            _parse_utc_ts(task["created_at"])
        if "updated_at" in task:
            _parse_utc_ts(task["updated_at"])

    return doc


def validate_event(event: Any) -> dict[str, Any]:
    """Validate a task-events-v1 record strictly against TT-03 (zero paths/secrets/free-text)."""
    if not isinstance(event, dict):
        raise TaskTelemetryError("event must be a JSON object", code="invalid_event")
    keys = set(event.keys())
    extra = keys - _EVENT_KEYS
    if extra:
        raise TaskTelemetryError(f"unknown event fields: {sorted(extra)}", code="invalid_event")
    missing = _EVENT_REQUIRED - keys
    if missing:
        raise TaskTelemetryError(f"missing required event fields: {sorted(missing)}", code="invalid_event")

    if "schema" in event and event["schema"] != EVENTS_SCHEMA:
        raise TaskTelemetryError(f"event schema must be {EVENTS_SCHEMA!r}", code="invalid_event")

    _parse_utc_ts(event["ts"])

    session_id = event["session_id"]
    if not isinstance(session_id, str):
        raise TaskTelemetryError("session_id must be a string", code="invalid_event")
    if _contains_secret(session_id) or _contains_email_or_path(session_id):
        raise TelemetrySecurityError("session_id contains forbidden path, email, or secret pattern", code="unsafe_event")
    if not SESSION_ID_RE.fullmatch(session_id):
        raise TaskTelemetryError(f"invalid session_id: {session_id!r}", code="invalid_event")

    harness = event["harness"]
    if not isinstance(harness, str):
        raise TaskTelemetryError("harness must be a string", code="invalid_event")
    if _contains_secret(harness) or _contains_email_or_path(harness):
        raise TelemetrySecurityError("harness contains forbidden path, email, or secret pattern", code="unsafe_event")
    if not HARNESS_RE.fullmatch(harness):
        raise TaskTelemetryError(f"invalid harness: {harness!r}", code="invalid_event")

    if "surface" in event and (not isinstance(event["surface"], str) or event["surface"] not in VALID_SURFACES):
        raise TaskTelemetryError("invalid surface", code="invalid_event")

    task_id = event["task_id"]
    if not isinstance(task_id, str):
        raise TaskTelemetryError("task_id must be a string", code="invalid_event")
    if _contains_secret(task_id) or _contains_email_or_path(task_id):
        raise TelemetrySecurityError("task_id contains forbidden path, email, or secret pattern", code="unsafe_event")
    validate_task_id(task_id, allow_unassigned=True)

    ev_type = event["event"]
    if not isinstance(ev_type, str) or ev_type not in VALID_EVENTS:
        raise TaskTelemetryError(f"event must be one of {sorted(VALID_EVENTS)}", code="invalid_event")

    if ev_type == "outcome":
        if not isinstance(event.get("outcome"), str) or event["outcome"] not in VALID_OUTCOMES:
            raise TaskTelemetryError(
                f"outcome event requires outcome in {sorted(VALID_OUTCOMES)}",
                code="invalid_event",
            )
        if task_id == "unassigned":
            raise TaskTelemetryError("outcome event cannot target 'unassigned'", code="invalid_event")
    else:
        if "outcome" in event:
            raise TaskTelemetryError("bind event must not contain outcome field", code="invalid_event")

    if not isinstance(event["source"], str) or event["source"] not in VALID_SOURCES:
        raise TaskTelemetryError(f"source must be one of {sorted(VALID_SOURCES)}", code="invalid_event")

    # Final safety sweep over all string values.
    for key, val in event.items():
        if isinstance(val, str) and _contains_secret(val):
            raise TelemetrySecurityError(f"event field {key!r} matched secret pattern", code="unsafe_event")

    return event


def load_tasks(home: Optional[str | Path] = None) -> Optional[dict[str, Any]]:
    """Load and validate ~/.8hats/tasks.json, or return None if absent."""
    path = tasks_path(home)
    _check_private_dir_read(path.parent)
    if not os.path.lexists(path):
        return None
    try:
        with _open_private(path) as stream:
            doc = json.loads(stream.read().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TaskTelemetryError(f"failed to read {path}: {exc}", code="invalid_tasks_doc") from exc
    return validate_tasks_doc(doc)


def save_tasks(doc: dict[str, Any], home: Optional[str | Path] = None) -> dict[str, Any]:
    """Validate and atomically write ~/.8hats/tasks.json (0700 dir / 0600 file)."""
    to_save = dict(doc)
    to_save.setdefault("schema", TASKS_SCHEMA)
    to_save["updated_at"] = utc_now_iso()
    validate_tasks_doc(to_save)
    payload = (json.dumps(to_save, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8")
    _atomic_write_private(tasks_path(home), payload)
    return to_save


def load_events(home: Optional[str | Path] = None, *, strict: bool = False) -> EventLog:
    """Load ~/.8hats/task-events.jsonl.

    In non-strict mode (default), skips corrupt or schema-invalid JSONL lines and records
    their count on ``events.corrupt_count`` (and line numbers on ``events.corrupt_lines``).
    In strict mode, raises ``TaskTelemetryError`` on the first invalid line.
    """
    path = events_path(home)
    _check_private_dir_read(path.parent)
    if not os.path.lexists(path):
        return EventLog()

    events: list[dict[str, Any]] = []
    corrupt_lines: list[int] = []
    try:
        with _open_private(path) as stream:
            for lineno, raw_line in enumerate(stream, start=1):
                if not raw_line.strip(b" \t\r\n"):
                    continue
                try:
                    events.append(validate_event(json.loads(raw_line.decode("utf-8"))))
                except (ValueError, TaskTelemetryError) as exc:
                    if strict:
                        raise TaskTelemetryError(
                            f"corrupt event on line {lineno}: {exc}", code="corrupt_event",
                        ) from exc
                    corrupt_lines.append(lineno)
    except OSError as exc:
        raise TaskTelemetryError(f"failed to read {path}: {exc}", code="read_error") from exc

    return EventLog(events, corrupt_count=len(corrupt_lines), corrupt_lines=corrupt_lines)


def append_event(event: dict[str, Any], home: Optional[str | Path] = None) -> dict[str, Any]:
    """Validate and safely append a single micro-event to ~/.8hats/task-events.jsonl."""
    if not isinstance(event, dict):
        raise TaskTelemetryError("event must be a dict", code="invalid_event")
    record = dict(event)
    if "ts" not in record or not record["ts"]:
        record["ts"] = utc_now_iso()
    validate_event(record)
    line = (json.dumps(record, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8")
    _append_line_private(events_path(home), line)
    return record


def _normalize_path_parts(raw_path: str) -> Optional[tuple[str, tuple[str, ...], str]]:
    """Normalize a path into (root_key, segments_tuple, normalized_str) without touching disk."""
    if not isinstance(raw_path, str):
        return None
    text = raw_path.strip()
    if not text:
        return None
    if text == "~" or text.startswith("~/") or text.startswith("~\\"):
        text = os.path.expanduser(text)

    win_match = WIN_DRIVE_RE.match(text)
    if win_match:
        drive = win_match.group(1).lower()
        rest = win_match.group(2).replace("\\", "/")
        norm = posixpath.normpath("/" + rest)
        segs = tuple(part for part in norm.split("/") if part)
        return (f"{drive}:/", segs, f"{drive}:{norm}")

    slash_text = text.replace("\\", "/")
    if slash_text.startswith("/"):
        norm = posixpath.normpath(slash_text)
        # posixpath.normpath preserves '//' per POSIX; collapse leading slashes.
        while norm.startswith("//"):
            norm = norm[1:]
        segs = tuple(part for part in norm.split("/") if part)
        return ("/", segs, norm)

    norm = posixpath.normpath(slash_text)
    if norm == ".":
        return ("", (), ".")
    segs = tuple(part for part in norm.split("/") if part)
    return ("", segs, norm)


def _path_prefix_match(cwd_parts: tuple[str, tuple[str, ...], str], anchor_parts: tuple[str, tuple[str, ...], str]) -> bool:
    cwd_root, cwd_segs, _ = cwd_parts
    anc_root, anc_segs, _ = anchor_parts
    if cwd_root != anc_root:
        return False
    if len(cwd_segs) < len(anc_segs):
        return False
    return cwd_segs[: len(anc_segs)] == anc_segs


def _latest_matching_outcome(
    events: Iterable[dict[str, Any]],
    *,
    session_id: Optional[str],
    harness: Optional[str],
    task_id: str,
) -> Optional[str]:
    if not session_id or task_id == "unassigned":
        return None
    best_key: Optional[tuple[datetime, int]] = None
    best_outcome: Optional[str] = None
    for idx, ev in enumerate(events):
        if not isinstance(ev, dict):
            continue
        if ev.get("event") != "outcome":
            continue
        if ev.get("session_id") != session_id:
            continue
        if harness is not None and ev.get("harness") != harness:
            continue
        if ev.get("task_id") != task_id:
            continue
        outcome = ev.get("outcome")
        if not isinstance(outcome, str) or outcome not in VALID_OUTCOMES:
            continue
        try:
            ts = _parse_utc_ts(ev.get("ts", ""))
        except TaskTelemetryError:
            continue
        key = (ts, idx)
        if best_key is None or key >= best_key:
            best_key = key
            best_outcome = outcome
    return best_outcome


def resolve_session(
    tasks_doc: Optional[dict[str, Any]],
    events: Optional[Iterable[dict[str, Any]]],
    *,
    session_id: Optional[str] = None,
    harness: Optional[str] = None,
    surface: Optional[str] = None,
    cwd: Optional[str] = None,
    workspace: Optional[str] = None,
    skills: Optional[Iterable[str] | str] = None,
) -> dict[str, Any]:
    """Resolve a session deterministically via the TT-04 5-level cascade.

    Returns ``{"task_id": str, "source": str, "confidence": str, "outcome": str | None}``.
    """
    if surface is not None and (not isinstance(surface, str) or surface not in VALID_SURFACES):
        raise TaskTelemetryError("invalid surface", code="invalid_event")
    event_list = [
        ev for ev in (events or [])
        if surface is None or not isinstance(ev, dict) or ev.get("surface") in (None, surface)
    ]
    tasks = list(tasks_doc.get("tasks", [])) if isinstance(tasks_doc, dict) else []
    existing_ids = {t["id"] for t in tasks if isinstance(t, dict) and "id" in t}
    active_tasks = [t for t in tasks if isinstance(t, dict) and t.get("active") is True]

    # Level 1: Latest bind event for (harness, session_id) referencing an existing task (or explicit unassigned).
    if session_id:
        best_bind_key: Optional[tuple[datetime, int]] = None
        best_bind_ev: Optional[dict[str, Any]] = None
        for idx, ev in enumerate(event_list):
            if not isinstance(ev, dict):
                continue
            if ev.get("event") != "bind":
                continue
            if ev.get("session_id") != session_id:
                continue
            if harness is not None and ev.get("harness") != harness:
                continue
            tid = ev.get("task_id")
            if not isinstance(tid, str) or (tid != "unassigned" and tid not in existing_ids):
                continue
            try:
                ts = _parse_utc_ts(ev.get("ts", ""))
            except TaskTelemetryError:
                continue
            key = (ts, idx)
            if best_bind_key is None or key >= best_bind_key:
                best_bind_key = key
                best_bind_ev = ev
        if best_bind_ev is not None:
            resolved_id = best_bind_ev["task_id"]
            return {
                "task_id": resolved_id,
                "source": best_bind_ev.get("source", "confirm"),
                "confidence": "high",
                "outcome": _latest_matching_outcome(
                    event_list, session_id=session_id, harness=harness, task_id=resolved_id
                ),
            }

    # Level 2: Exact paseo_workspace anchor match among active tasks (tie-break by task_id).
    if workspace:
        ws_matches = [
            t["id"]
            for t in active_tasks
            if workspace in (t.get("anchors") or {}).get("paseo_workspaces", [])
        ]
        if ws_matches:
            resolved_id = sorted(ws_matches)[0]
            return {
                "task_id": resolved_id,
                "source": "auto_anchor:workspace",
                "confidence": "high" if len(ws_matches) == 1 else "medium",
                "outcome": _latest_matching_outcome(
                    event_list, session_id=session_id, harness=harness, task_id=resolved_id
                ),
            }

    # Level 3: Longest normalized cwd path prefix match among active tasks (strict segment boundary).
    if cwd:
        cwd_parts = _normalize_path_parts(cwd)
        if cwd_parts is not None:
            candidates: list[tuple[int, int, str]] = []
            for task in active_tasks:
                for raw_anchor in (task.get("anchors") or {}).get("paths", []):
                    anc_parts = _normalize_path_parts(raw_anchor)
                    if anc_parts is None:
                        continue
                    if _path_prefix_match(cwd_parts, anc_parts):
                        # Sort descending by (segment_count, normalized_len), ascending by task_id.
                        candidates.append((-len(anc_parts[1]), -len(anc_parts[2]), task["id"]))
            if candidates:
                candidates.sort()
                resolved_id = candidates[0][2]
                return {
                    "task_id": resolved_id,
                    "source": "auto_anchor:path",
                    "confidence": "medium",
                    "outcome": _latest_matching_outcome(
                        event_list, session_id=session_id, harness=harness, task_id=resolved_id
                    ),
                }

    # Level 4: Exact skill anchor match among active tasks (unique in catalog order, or tie-break by task_id).
    if skills:
        skill_set = {skills} if isinstance(skills, str) else {s for s in skills if isinstance(s, str) and s}
        if skill_set:
            skill_matches = [
                t["id"]
                for t in active_tasks
                if skill_set.intersection((t.get("anchors") or {}).get("skills", []))
            ]
            if skill_matches:
                resolved_id = skill_matches[0] if len(skill_matches) == 1 else sorted(skill_matches)[0]
                return {
                    "task_id": resolved_id,
                    "source": "auto_anchor:skill",
                    "confidence": "medium" if len(skill_matches) == 1 else "low",
                    "outcome": _latest_matching_outcome(
                        event_list, session_id=session_id, harness=harness, task_id=resolved_id
                    ),
                }

    # Level 5: Unassigned.
    return {
        "task_id": "unassigned",
        "source": "unassigned",
        "confidence": "none",
        "outcome": None,
    }


def _pct(n: int, d: int) -> Optional[float]:
    if d <= 0:
        return None
    return round(n * 100.0 / d, 1)


def _extract_rate_pair(session: dict[str, Any], prefix: str) -> tuple[int, int]:
    nested = session.get(prefix)
    if isinstance(nested, dict):
        n = int(nested.get("n", 0))
        d = int(nested.get("d", 0))
    else:
        n = int(session.get(f"{prefix}_n", 0))
        d = int(session.get(f"{prefix}_d", 0))
    if n < 0 or d < 0 or n > d:
        raise TaskTelemetryError(
            f"invalid {prefix} counts (n={n}, d={d})",
            code="invalid_metrics",
        )
    return n, d


def _collect_string_values(obj: Any) -> list[str]:
    found: list[str] = []
    if isinstance(obj, dict):
        for val in obj.values():
            found.extend(_collect_string_values(val))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(_collect_string_values(item))
    elif isinstance(obj, str):
        found.append(obj)
    return found


def assert_privacy_clean(share_doc: dict[str, Any], tasks_doc: Optional[dict[str, Any]] = None) -> None:
    """Assert closed-schema conformance and zero private leakage on an au-task-outcomes-1 payload."""
    expected_root = {
        "schema",
        "total_sessions",
        "assigned_sessions",
        "unassigned_sessions",
        "outcomes_total",
        "tasks",
    }
    if not isinstance(share_doc, dict) or set(share_doc.keys()) != expected_root:
        raise TelemetryPrivacyError("share payload failed closed root schema check", code="privacy_violation")
    if share_doc["schema"] != TASK_OUTCOMES_SCHEMA:
        raise TelemetryPrivacyError("unexpected share payload schema", code="privacy_violation")

    for int_field in ("total_sessions", "assigned_sessions", "unassigned_sessions"):
        if not _is_strict_int(share_doc[int_field]) or share_doc[int_field] < 0:
            raise TelemetryPrivacyError(f"invalid count for {int_field}", code="privacy_violation")
    if share_doc["assigned_sessions"] + share_doc["unassigned_sessions"] != share_doc["total_sessions"]:
        raise TelemetryPrivacyError("session counts do not sum to total_sessions", code="privacy_violation")

    outcome_keys = {"shipped", "edited_by_hand", "dropped", "unrecorded"}
    ot = share_doc["outcomes_total"]
    if not isinstance(ot, dict) or set(ot.keys()) != outcome_keys or not all(
        _is_strict_int(v) and v >= 0 for v in ot.values()
    ):
        raise TelemetryPrivacyError("invalid outcomes_total structure", code="privacy_violation")

    tasks = share_doc["tasks"]
    if not isinstance(tasks, list) or len(tasks) > MAX_TASKS:
        raise TelemetryPrivacyError("invalid tasks array in share payload", code="privacy_violation")

    expected_row = {
        "task_code",
        "domain",
        "active",
        "sessions",
        "turns",
        "share_pct",
        "outcomes",
        "sent_back",
        "no_proof",
        "attribution_sources",
    }
    seen_codes: set[str] = set()
    for row in tasks:
        if not isinstance(row, dict) or set(row.keys()) != expected_row:
            raise TelemetryPrivacyError("task row failed closed schema check", code="privacy_violation")
        code = row["task_code"]
        if not isinstance(code, str) or not TASK_CODE_RE.fullmatch(code) or code in seen_codes:
            raise TelemetryPrivacyError(f"invalid or duplicate task_code: {code!r}", code="privacy_violation")
        seen_codes.add(code)
        if not isinstance(row["domain"], str) or row["domain"] not in VALID_DOMAINS:
            raise TelemetryPrivacyError("invalid domain in share payload", code="privacy_violation")
        if not isinstance(row["active"], bool):
            raise TelemetryPrivacyError("invalid active flag in share payload", code="privacy_violation")
        for count_key in ("sessions", "turns"):
            if not _is_strict_int(row[count_key]) or row[count_key] < 0:
                raise TelemetryPrivacyError(f"invalid {count_key} count", code="privacy_violation")
        if row["share_pct"] is not None and (not _is_strict_number(row["share_pct"]) or not (0 <= row["share_pct"] <= 100)):
            raise TelemetryPrivacyError("invalid share_pct", code="privacy_violation")
        if not isinstance(row["outcomes"], dict) or set(row["outcomes"].keys()) != outcome_keys:
            raise TelemetryPrivacyError("invalid row outcomes", code="privacy_violation")
        if not all(_is_strict_int(v) and v >= 0 for v in row["outcomes"].values()):
            raise TelemetryPrivacyError("invalid row outcome counts", code="privacy_violation")
        for rate_key in ("sent_back", "no_proof"):
            triple = row[rate_key]
            if not isinstance(triple, dict) or set(triple.keys()) != {"n", "d", "pct"}:
                raise TelemetryPrivacyError(f"invalid {rate_key} triple", code="privacy_violation")
            if not (_is_strict_int(triple["n"]) and _is_strict_int(triple["d"]) and 0 <= triple["n"] <= triple["d"]):
                raise TelemetryPrivacyError(f"invalid {rate_key} counts", code="privacy_violation")
            if triple["pct"] is not None and (not _is_strict_number(triple["pct"]) or not (0 <= triple["pct"] <= 100)):
                raise TelemetryPrivacyError(f"invalid {rate_key} pct", code="privacy_violation")
        attr = row["attribution_sources"]
        if not isinstance(attr, dict) or set(attr.keys()) != {"bind", "auto_anchor"}:
            raise TelemetryPrivacyError("invalid attribution_sources", code="privacy_violation")
        if not all(_is_strict_int(v) and v >= 0 for v in attr.values()):
            raise TelemetryPrivacyError("invalid attribution_sources counts", code="privacy_violation")

    # Reject free text by value and position. Private catalog substrings can
    # coincide with required literals or anonymized codes.
    allowed_enum_strings = {TASK_OUTCOMES_SCHEMA} | set(VALID_DOMAINS)
    string_values = _collect_string_values(share_doc)
    for val in string_values:
        if val not in allowed_enum_strings and not TASK_CODE_RE.fullmatch(val):
            raise TelemetryPrivacyError(f"unexpected free-text string value in share payload: {val!r}", code="privacy_violation")
        if _contains_secret(val) or _EMAIL_RE.search(val) or _PATH_RE.search(val):
            raise TelemetryPrivacyError("secret, email, or path detected in share payload", code="privacy_violation")


def build_task_outcomes_share(
    tasks_doc: dict[str, Any],
    events: Iterable[dict[str, Any]],
    session_metrics: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    """Build a privacy-clean au-task-outcomes-1 share dict with anonymized bt_01..bt_24 codes."""
    validate_tasks_doc(tasks_doc)
    event_list = list(events or [])
    sessions_list = list(session_metrics or [])

    tasks = tasks_doc["tasks"]
    code_by_id: dict[str, str] = {}
    buckets: dict[str, dict[str, Any]] = {}
    for idx, task in enumerate(tasks, start=1):
        code = f"bt_{idx:02d}"
        tid = task["id"]
        code_by_id[tid] = code
        buckets[tid] = {
            "task_code": code,
            "domain": task["domain"],
            "active": bool(task["active"]),
            "sessions": 0,
            "turns": 0,
            "outcomes": {"shipped": 0, "edited_by_hand": 0, "dropped": 0, "unrecorded": 0},
            "sent_back_n": 0,
            "sent_back_d": 0,
            "no_proof_n": 0,
            "no_proof_d": 0,
            "attribution_sources": {"bind": 0, "auto_anchor": 0},
        }

    total_sessions = 0
    assigned_sessions = 0
    unassigned_sessions = 0
    outcomes_total = {"shipped": 0, "edited_by_hand": 0, "dropped": 0, "unrecorded": 0}

    for sess in sessions_list:
        if not isinstance(sess, dict):
            raise TaskTelemetryError("each session_metrics item must be a dict", code="invalid_metrics")
        total_sessions += 1
        res = resolve_session(
            tasks_doc,
            event_list,
            session_id=sess.get("session_id"),
            harness=sess.get("harness"),
            cwd=sess.get("cwd"),
            workspace=sess.get("workspace"),
            skills=sess.get("skills"),
        )
        tid = res["task_id"]
        outcome_key = res["outcome"] if isinstance(res["outcome"], str) and res["outcome"] in VALID_OUTCOMES else "unrecorded"
        outcomes_total[outcome_key] += 1

        if tid == "unassigned" or tid not in buckets:
            unassigned_sessions += 1
            continue

        assigned_sessions += 1
        bucket = buckets[tid]
        bucket["sessions"] += 1
        turns = int(sess.get("turns", 0))
        if turns < 0:
            raise TaskTelemetryError("session turns must be >= 0", code="invalid_metrics")
        bucket["turns"] += turns
        bucket["outcomes"][outcome_key] += 1

        sb_n, sb_d = _extract_rate_pair(sess, "sent_back")
        np_n, np_d = _extract_rate_pair(sess, "no_proof")
        bucket["sent_back_n"] += sb_n
        bucket["sent_back_d"] += sb_d
        bucket["no_proof_n"] += np_n
        bucket["no_proof_d"] += np_d

        if str(res["source"]).startswith("auto_anchor:"):
            bucket["attribution_sources"]["auto_anchor"] += 1
        else:
            bucket["attribution_sources"]["bind"] += 1

    task_rows: list[dict[str, Any]] = []
    for task in tasks:
        b = buckets[task["id"]]
        task_rows.append(
            {
                "task_code": b["task_code"],
                "domain": b["domain"],
                "active": b["active"],
                "sessions": b["sessions"],
                "turns": b["turns"],
                "share_pct": _pct(b["sessions"], total_sessions),
                "outcomes": b["outcomes"],
                "sent_back": {
                    "n": b["sent_back_n"],
                    "d": b["sent_back_d"],
                    "pct": _pct(b["sent_back_n"], b["sent_back_d"]),
                },
                "no_proof": {
                    "n": b["no_proof_n"],
                    "d": b["no_proof_d"],
                    "pct": _pct(b["no_proof_n"], b["no_proof_d"]),
                },
                "attribution_sources": b["attribution_sources"],
            }
        )

    share_doc = {
        "schema": TASK_OUTCOMES_SCHEMA,
        "total_sessions": total_sessions,
        "assigned_sessions": assigned_sessions,
        "unassigned_sessions": unassigned_sessions,
        "outcomes_total": outcomes_total,
        "tasks": task_rows,
    }
    assert_privacy_clean(share_doc, tasks_doc)
    return share_doc


def _slugify_id(raw: str, *, fallback_index: int) -> str:
    cleaned = re.sub(r"[^a-z0-9_-]+", "-", str(raw).strip().lower()).strip("-_")
    if not cleaned or cleaned == "unassigned" or not cleaned[0].isalnum():
        cleaned = f"task-{fallback_index:02d}"
    return cleaned[:48]


def _make_task(
    *,
    task_id: str,
    title: str,
    domain: str = "mixed",
    target_outcome: Optional[str] = None,
    hourly_value_usd: Optional[float] = None,
    paths: Optional[list[str]] = None,
    paseo_workspaces: Optional[list[str]] = None,
    skills: Optional[list[str]] = None,
    active: bool = True,
    now: Optional[str] = None,
) -> dict[str, Any]:
    ts = now or utc_now_iso()
    task: dict[str, Any] = {
        "id": validate_task_id(task_id, allow_unassigned=False),
        "title": title.strip()[:120],
        "domain": domain,
        "anchors": {
            "paths": list(dict.fromkeys(p for p in (paths or []) if isinstance(p, str) and p.strip())),
            "paseo_workspaces": list(
                dict.fromkeys(w for w in (paseo_workspaces or []) if isinstance(w, str) and w.strip())
            ),
            "skills": list(dict.fromkeys(s for s in (skills or []) if isinstance(s, str) and s.strip())),
        },
        "active": bool(active),
        "created_at": ts,
        "updated_at": ts,
    }
    if target_outcome is not None:
        task["target_outcome"] = target_outcome
    if hourly_value_usd is not None:
        task["hourly_value_usd"] = hourly_value_usd
    return task


def init_from_slices(slices_doc: dict[str, Any], home: Optional[str | Path] = None) -> dict[str, Any]:
    """Seed ~/.8hats/tasks.json from Checkup Level 1 detected slices, preserving existing tasks."""
    if not isinstance(slices_doc, dict) or not isinstance(slices_doc.get("slices"), list):
        raise TaskTelemetryError("slices_doc must be a JSON object with a 'slices' array", code="invalid_slices")

    existing_doc = load_tasks(home=home)
    tasks: list[dict[str, Any]] = list(existing_doc["tasks"]) if existing_doc else []
    existing_ids = {t["id"] for t in tasks}
    now = utc_now_iso()

    for idx, sl in enumerate(slices_doc["slices"], start=1):
        if len(tasks) >= MAX_TASKS:
            break
        if not isinstance(sl, dict):
            continue
        raw_id = sl.get("id") or sl.get("suggested_id") or sl.get("slice_id") or f"slice-{idx:02d}"
        tid = _slugify_id(str(raw_id), fallback_index=idx)
        if tid in existing_ids:
            continue

        raw_title = sl.get("title") or sl.get("label") or f"Work slice {sl.get('slice_id', tid)}"
        domain = sl.get("domain") if isinstance(sl.get("domain"), str) and sl["domain"] in VALID_DOMAINS else "mixed"

        anchors_in = sl.get("anchors") if isinstance(sl.get("anchors"), dict) else {}
        paths_in = list(anchors_in.get("paths") or sl.get("paths") or [])
        if isinstance(sl.get("cwd"), str) and sl["cwd"].strip():
            paths_in.append(sl["cwd"].strip())
        ws_in = list(anchors_in.get("paseo_workspaces") or sl.get("paseo_workspaces") or [])
        if isinstance(sl.get("workspace"), str) and sl["workspace"].strip():
            ws_in.append(sl["workspace"].strip())
        skills_in = list(anchors_in.get("skills") or sl.get("skills") or [])

        tasks.append(
            _make_task(
                task_id=tid,
                title=str(raw_title),
                domain=domain,
                target_outcome=sl.get("target_outcome"),
                hourly_value_usd=sl.get("hourly_value_usd"),
                paths=paths_in,
                paseo_workspaces=ws_in,
                skills=skills_in,
                active=True,
                now=now,
            )
        )
        existing_ids.add(tid)

    if not tasks:
        tasks.append(_make_task(task_id="general", title="General work", domain="mixed", now=now))

    doc = {"schema": TASKS_SCHEMA, "updated_at": now, "tasks": tasks}
    return save_tasks(doc, home=home)


def add_task(
    *,
    task_id: str,
    title: str,
    domain: str = "mixed",
    target_outcome: Optional[str] = None,
    hourly_value_usd: Optional[float] = None,
    paths: Optional[list[str]] = None,
    paseo_workspaces: Optional[list[str]] = None,
    skills: Optional[list[str]] = None,
    active: bool = True,
    home: Optional[str | Path] = None,
) -> dict[str, Any]:
    """Add a new task to ~/.8hats/tasks.json (creating the catalog if absent)."""
    existing_doc = load_tasks(home=home)
    tasks: list[dict[str, Any]] = list(existing_doc["tasks"]) if existing_doc else []
    if any(t["id"] == task_id for t in tasks):
        raise TaskTelemetryError(f"task already exists: {task_id!r}", code="duplicate_task")
    if len(tasks) >= MAX_TASKS:
        raise TaskTelemetryError(f"catalog already has max {MAX_TASKS} tasks", code="catalog_full")

    now = utc_now_iso()
    new_task = _make_task(
        task_id=task_id,
        title=title,
        domain=domain,
        target_outcome=target_outcome,
        hourly_value_usd=hourly_value_usd,
        paths=paths,
        paseo_workspaces=paseo_workspaces,
        skills=skills,
        active=active,
        now=now,
    )
    tasks.append(new_task)
    save_tasks({"schema": TASKS_SCHEMA, "updated_at": now, "tasks": tasks}, home=home)
    return new_task


def run_doctor(home: Optional[str | Path] = None) -> dict[str, Any]:
    """Run security, permission, schema, dangling-reference, and secret checks."""
    sdir = storage_dir(home)
    tpath = tasks_path(home)
    epath = events_path(home)

    issues: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    checks: dict[str, bool] = {
        "symlinks": True,
        "permissions": True,
        "tasks_schema": True,
        "events_schema": True,
        "dangling_references": True,
        "zero_secrets": True,
    }

    # 1. Symlink and file-type checks.
    for label, path, expect_dir in (
        ("storage_dir", sdir, True),
        ("tasks.json", tpath, False),
        ("task-events.jsonl", epath, False),
    ):
        if os.path.lexists(path):
            st = os.lstat(path)
            if stat.S_ISLNK(st.st_mode):
                checks["symlinks"] = False
                issues.append({"check": "symlinks", "detail": f"{label} is a symlink"})
            elif expect_dir and not stat.S_ISDIR(st.st_mode):
                checks["symlinks"] = False
                issues.append({"check": "symlinks", "detail": f"{label} is not a directory"})
            elif not expect_dir and not stat.S_ISREG(st.st_mode):
                checks["symlinks"] = False
                issues.append({"check": "symlinks", "detail": f"{label} is not a regular file"})
            elif not _is_windows():
                mode = stat.S_IMODE(st.st_mode)
                if mode & 0o077:
                    checks["permissions"] = False
                    expected = "0o700" if expect_dir else "0o600"
                    issues.append(
                        {
                            "check": "permissions",
                            "detail": f"{label} has mode {oct(mode)} (expected {expected})",
                        }
                    )

    # 2. Validate tasks.json and scan for secrets.
    tasks_doc: Optional[dict[str, Any]] = None
    known_ids: set[str] = set()
    if os.path.lexists(tpath) and checks["symlinks"]:
        try:
            with _open_private(tpath) as stream:
                raw_tasks = stream.read().decode("utf-8")
            if _contains_secret(raw_tasks):
                checks["zero_secrets"] = False
                issues.append({"check": "zero_secrets", "detail": "secret pattern detected in tasks.json"})
            tasks_doc = validate_tasks_doc(json.loads(raw_tasks))
            known_ids = {t["id"] for t in tasks_doc["tasks"]}
            if not (5 <= len(tasks_doc["tasks"]) <= 12):
                warnings.append(
                    {
                        "check": "recommended_count",
                        "detail": f"catalog has {len(tasks_doc['tasks'])} tasks (recommended 5..12)",
                    }
                )
        except (OSError, ValueError, TaskTelemetryError) as exc:
            checks["tasks_schema"] = False
            issues.append({"check": "tasks_schema", "detail": str(exc)})
    elif not os.path.lexists(tpath):
        warnings.append({"check": "tasks_missing", "detail": "tasks.json not initialized yet"})

    # 3. Validate task-events.jsonl, corrupt lines, dangling task_ids, and secrets.
    corrupt_count = 0
    dangling_ids: set[str] = set()
    event_count = 0
    if os.path.lexists(epath) and checks["symlinks"]:
        try:
            with _open_private(epath) as stream:
                for lineno, raw_line in enumerate(stream, start=1):
                    if not raw_line.strip(b" \t\r\n"):
                        continue
                    try:
                        line = raw_line.decode("utf-8")
                        if checks["zero_secrets"] and _contains_secret(line):
                            checks["zero_secrets"] = False
                            issues.append({"check": "zero_secrets", "detail": "secret pattern detected in task-events.jsonl"})
                        ev = validate_event(json.loads(line))
                        event_count += 1
                        tid = ev["task_id"]
                        if tasks_doc is not None and tid != "unassigned" and tid not in known_ids:
                            dangling_ids.add(tid)
                    except (ValueError, TaskTelemetryError) as exc:
                        corrupt_count += 1
                        checks["events_schema"] = False
                        issues.append({"check": "events_schema", "detail": f"line {lineno}: {exc}"})
        except (OSError, TaskTelemetryError) as exc:
            checks["events_schema"] = False
            issues.append({"check": "events_schema", "detail": str(exc)})

    if dangling_ids:
        checks["dangling_references"] = False
        issues.append(
            {
                "check": "dangling_references",
                "detail": f"events reference unknown task_id(s): {sorted(dangling_ids)}",
            }
        )

    return {
        "ok": len(issues) == 0,
        "storage_dir": str(sdir),
        "tasks_exists": os.path.lexists(tpath),
        "events_exists": os.path.lexists(epath),
        "tasks_count": len(tasks_doc["tasks"]) if tasks_doc else 0,
        "events_count": event_count,
        "corrupt_lines": corrupt_count,
        "dangling_task_ids": sorted(dangling_ids),
        "checks": checks,
        "issues": issues,
        "warnings": warnings,
    }


def _parse_add_task_spec(spec: str) -> tuple[str, str, str]:
    parts = spec.split(":")
    if len(parts) < 2 or len(parts) > 3:
        raise TaskTelemetryError(
            f"invalid --add-task format {spec!r}; expected <id>:<title>[:<domain>]",
            code="invalid_args",
        )
    tid = parts[0].strip()
    title = parts[1].strip()
    domain = parts[2].strip() if len(parts) == 3 and parts[2].strip() else "mixed"
    if not isinstance(domain, str) or domain not in VALID_DOMAINS:
        raise TaskTelemetryError(
            f"invalid domain {domain!r}; expected one of {sorted(VALID_DOMAINS)}",
            code="invalid_args",
        )
    return tid, title, domain


def _emit(payload: Any, *, as_json: bool, text: str) -> int:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        print(text)
    return 0


def _cmd_init(args: argparse.Namespace) -> int:
    home = args.home
    doc: Optional[dict[str, Any]] = None

    if args.from_slices:
        slice_path = Path(args.from_slices)
        try:
            slices_doc = json.loads(slice_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise TaskTelemetryError(f"failed to load slices file {slice_path}: {exc}", code="invalid_slices") from exc
        doc = init_from_slices(slices_doc, home=home)

    if args.add_task:
        for spec in args.add_task:
            tid, title, domain = _parse_add_task_spec(spec)
            existing = load_tasks(home=home)
            if existing and any(t["id"] == tid for t in existing["tasks"]):
                continue
            add_task(task_id=tid, title=title, domain=domain, home=home)
        doc = load_tasks(home=home)

    if doc is None:
        existing = load_tasks(home=home)
        if existing is not None:
            doc = existing
        else:
            now = utc_now_iso()
            doc = save_tasks(
                {
                    "schema": TASKS_SCHEMA,
                    "updated_at": now,
                    "tasks": [_make_task(task_id="general", title="General work", domain="mixed", now=now)],
                },
                home=home,
            )

    summary = {
        "ok": True,
        "path": str(tasks_path(home)),
        "tasks_count": len(doc["tasks"]),
        "task_ids": [t["id"] for t in doc["tasks"]],
    }
    return _emit(
        summary,
        as_json=args.json,
        text=f"Initialized {summary['path']} with {summary['tasks_count']} task(s): {', '.join(summary['task_ids'])}",
    )


def _cmd_add_task(args: argparse.Namespace) -> int:
    task = add_task(
        task_id=args.id,
        title=args.title,
        domain=args.domain,
        target_outcome=args.target_outcome,
        hourly_value_usd=args.hourly_value,
        paths=args.path or [],
        paseo_workspaces=args.workspace or [],
        skills=args.skill or [],
        active=not args.inactive,
        home=args.home,
    )
    return _emit(
        {"ok": True, "task": task},
        as_json=args.json,
        text=f"Added task {task['id']} ({task['domain']}): {task['title']}",
    )


def _cmd_bind(args: argparse.Namespace) -> int:
    home = args.home
    tid = validate_task_id(args.task_id, allow_unassigned=True)
    if tid != "unassigned":
        doc = load_tasks(home=home)
        if doc is None or not any(t["id"] == tid for t in doc["tasks"]):
            raise TaskTelemetryError(f"unknown task_id {tid!r} (not in tasks.json)", code="unknown_task")

    ev = append_event(
        {
            "session_id": args.session,
            "harness": args.harness,
            **({"surface": args.surface} if args.surface is not None else {}),
            "task_id": tid,
            "event": "bind",
            "source": args.source,
        },
        home=home,
    )
    return _emit(
        {"ok": True, "event": ev},
        as_json=args.json,
        text=f"Bound session {ev['session_id']} ({ev['harness']}) -> {ev['task_id']} [{ev['source']}]",
    )


def _cmd_outcome(args: argparse.Namespace) -> int:
    home = args.home
    doc = load_tasks(home=home)
    if doc is None:
        raise TaskTelemetryError("tasks.json is not initialized", code="missing_tasks")

    tid = args.task
    if not tid:
        events = load_events(home=home, strict=False)
        res = resolve_session(
            doc,
            events,
            session_id=args.session,
            harness=args.harness,
            surface=args.surface,
            cwd=args.cwd,
            workspace=args.workspace,
            skills=args.skill or None,
        )
        tid = res["task_id"]
        if tid == "unassigned":
            raise TaskTelemetryError(
                "session is unassigned; pass --task <id> or bind the session first",
                code="unassigned_session",
            )
    else:
        validate_task_id(tid, allow_unassigned=False)
        if not any(t["id"] == tid for t in doc["tasks"]):
            raise TaskTelemetryError(f"unknown task_id {tid!r} (not in tasks.json)", code="unknown_task")

    ev = append_event(
        {
            "session_id": args.session,
            "harness": args.harness,
            **({"surface": args.surface} if args.surface is not None else {}),
            "task_id": tid,
            "event": "outcome",
            "outcome": args.outcome,
            "source": args.source,
        },
        home=home,
    )
    return _emit(
        {"ok": True, "event": ev},
        as_json=args.json,
        text=f"Recorded outcome {ev['outcome']} for session {ev['session_id']} on {ev['task_id']}",
    )


def _cmd_resolve(args: argparse.Namespace) -> int:
    home = args.home
    doc = load_tasks(home=home)
    events = load_events(home=home, strict=False)
    res = resolve_session(
        doc,
        events,
        session_id=args.session,
        harness=args.harness,
        surface=args.surface,
        cwd=args.cwd,
        workspace=args.workspace,
        skills=args.skill or None,
    )
    text = (
        f"task_id={res['task_id']} source={res['source']} "
        f"confidence={res['confidence']} outcome={res['outcome'] or 'none'}"
    )
    return _emit(res, as_json=args.json, text=text)


def _cmd_list(args: argparse.Namespace) -> int:
    doc = load_tasks(home=args.home)
    if doc is None:
        return _emit(
            {"schema": TASKS_SCHEMA, "tasks": []},
            as_json=args.json,
            text="No tasks initialized (run 'init' or 'add-task').",
        )
    tasks = doc["tasks"] if args.all else [t for t in doc["tasks"] if t["active"]]
    lines = []
    for idx, t in enumerate(tasks, start=1):
        status = "active" if t["active"] else "inactive"
        lines.append(f"{idx:2d}. {t['id']} [{t['domain']}, {status}] - {t['title']}")
    text = "\n".join(lines) if lines else "No active tasks."
    return _emit({"schema": doc["schema"], "tasks": tasks}, as_json=args.json, text=text)


def _cmd_status(args: argparse.Namespace) -> int:
    home = args.home
    doc = load_tasks(home=home)
    events = load_events(home=home, strict=False)
    tasks = doc["tasks"] if doc else []
    active_count = sum(1 for t in tasks if t["active"])
    bind_count = sum(1 for e in events if e["event"] == "bind")
    outcome_counts = {"shipped": 0, "edited_by_hand": 0, "dropped": 0}
    for e in events:
        if e["event"] == "outcome" and e.get("outcome") in outcome_counts:
            outcome_counts[e["outcome"]] += 1

    payload = {
        "storage_dir": str(storage_dir(home)),
        "initialized": doc is not None,
        "tasks_total": len(tasks),
        "tasks_active": active_count,
        "tasks_inactive": len(tasks) - active_count,
        "events_total": len(events),
        "bind_events": bind_count,
        "outcome_events": sum(outcome_counts.values()),
        "outcomes": outcome_counts,
        "corrupt_lines": events.corrupt_count,
    }
    text = (
        f"Storage: {payload['storage_dir']}\n"
        f"Tasks: {payload['tasks_active']} active / {payload['tasks_total']} total\n"
        f"Events: {payload['events_total']} ({payload['bind_events']} bind, {payload['outcome_events']} outcome, "
        f"{payload['corrupt_lines']} corrupt)\n"
        f"Outcomes: shipped={outcome_counts['shipped']}, edited_by_hand={outcome_counts['edited_by_hand']}, "
        f"dropped={outcome_counts['dropped']}"
    )
    return _emit(payload, as_json=args.json, text=text)


def _cmd_doctor(args: argparse.Namespace) -> int:
    report = run_doctor(home=args.home)
    lines = [f"Doctor: {'OK' if report['ok'] else 'FAILED'} ({report['storage_dir']})"]
    for name, passed in report["checks"].items():
        lines.append(f"  [{'PASS' if passed else 'FAIL'}] {name}")
    for issue in report["issues"]:
        lines.append(f"  ISSUE ({issue['check']}): {issue['detail']}")
    for warn in report["warnings"]:
        lines.append(f"  WARN  ({warn['check']}): {warn['detail']}")
    _emit(report, as_json=args.json, text="\n".join(lines))
    return 0 if report["ok"] else 1


def load_capability_matrix() -> dict[str, Any]:
    """Load the canonical compatibility data distributed with this module."""
    return json.loads(Path(__file__).with_name("capability-matrix.json").read_text(encoding="utf-8"))


def _markdown_table(headers: list[str], rows: Iterable[Iterable[Any]]) -> str:
    def cell(value: Any) -> str:
        if isinstance(value, bool):
            return "Yes" if value else "No"
        return str(value) if value is not None else "-"
    return "\n".join([
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
        *("| " + " | ".join(cell(value) for value in row) + " |" for row in rows),
    ])


def render_user_supported_table(matrix: dict[str, Any]) -> str:
    """Collapse surface rows into one public-facing row per harness."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in matrix["rows"]:
        grouped.setdefault(row["harness"], []).append(row)
    return _markdown_table(
        ["Harness", "Surfaces", "Checkup L1", "Native buttons"],
        (
            (rows[0]["harness_name"], ", ".join(row["surface_name"] for row in rows),
             rows[0]["checkup_l1_tier"],
             ", ".join(row["surface"] for row in rows if row["bt_skill_native_buttons"]) or "-")
            for rows in grouped.values()
        ),
    )


def render_engineering_table(matrix: dict[str, Any]) -> str:
    keys = ["harness", "surface", "checkup_l1_tier", "zero_click_anchors",
            "bt_skill_native_buttons", "interactive_question_tool", "bt_skill_cli_fallback",
            "checkup_html_confirm", "optional_ui_plugin", "graceful_fallback"]
    return _markdown_table(keys, ([row[key] for key in keys] for row in matrix["rows"]))


def _cmd_matrix(args: argparse.Namespace) -> int:
    matrix = load_capability_matrix()
    if args.format == "json" or args.json:
        print(json.dumps(matrix, indent=2))
    elif args.format == "engineering":
        print(render_engineering_table(matrix))
    else:
        print(render_user_supported_table(matrix))
    return 0


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--home", default=argparse.SUPPRESS, help="Override HOME directory (stores under <dir>/.8hats)")
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="Emit JSON output")

    parser = argparse.ArgumentParser(
        prog="task_telemetry.py",
        description="Standalone 8Hats Task Telemetry Layer v1 CLI (zero Base dependency).",
    )
    parser.add_argument("--home", default=None, help="Override HOME directory (stores under <dir>/.8hats)")
    parser.add_argument("--json", action="store_true", default=False, help="Emit JSON output")

    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", parents=[common], help="Initialize ~/.8hats/tasks.json")
    p_init.add_argument("--from-slices", help="Seed tasks from a Checkup Level 1 slices JSON file")
    p_init.add_argument(
        "--add-task",
        action="append",
        help="Add task as <id>:<title>[:<domain>] (repeatable)",
    )
    p_init.set_defaults(func=_cmd_init)

    p_add = sub.add_parser("add-task", parents=[common], help="Add a business task to tasks.json")
    p_add.add_argument("id", help="Task slug matching ^[a-z0-9][a-z0-9_-]{0,47}$")
    p_add.add_argument("--title", required=True, help="Local human-readable task title")
    p_add.add_argument("--domain", default="mixed", choices=sorted(VALID_DOMAINS), help="Task domain")
    p_add.add_argument("--path", action="append", help="Anchor directory path (repeatable)")
    p_add.add_argument("--workspace", action="append", help="Anchor Paseo workspace ID (repeatable)")
    p_add.add_argument("--skill", action="append", help="Anchor skill name (repeatable)")
    p_add.add_argument("--target-outcome", default=None, help="Optional local target outcome note")
    p_add.add_argument("--hourly-value", type=float, default=None, help="Optional local hourly value in USD")
    p_add.add_argument("--inactive", action="store_true", help="Create task as inactive")
    p_add.set_defaults(func=_cmd_add_task)

    p_bind = sub.add_parser("bind", parents=[common], help="Append a bind event for a session")
    p_bind.add_argument("task_id", help="Task ID from tasks.json (or 'unassigned')")
    p_bind.add_argument("--session", required=True, help="Session identifier")
    p_bind.add_argument("--harness", default="cli", help="Harness slug (default: cli)")
    p_bind.add_argument(
        "--source",
        default="skill",
        choices=sorted(VALID_SOURCES),
        help="Event source enum (default: skill)",
    )
    p_bind.add_argument("--surface", choices=sorted(VALID_SURFACES))
    p_bind.set_defaults(func=_cmd_bind)

    p_out = sub.add_parser("outcome", parents=[common], help="Append an outcome event for a session")
    p_out.add_argument("outcome", choices=sorted(VALID_OUTCOMES), help="Outcome classification")
    p_out.add_argument("--session", required=True, help="Session identifier")
    p_out.add_argument("--task", default=None, help="Explicit task ID (auto-resolves from session if omitted)")
    p_out.add_argument("--harness", default="cli", help="Harness slug (default: cli)")
    p_out.add_argument(
        "--source",
        default="skill",
        choices=sorted(VALID_SOURCES),
        help="Event source enum (default: skill)",
    )
    p_out.add_argument("--cwd", default=None, help="Optional cwd for task auto-resolution if --task omitted")
    p_out.add_argument("--workspace", default=None, help="Optional workspace ID for task auto-resolution")
    p_out.add_argument("--skill", action="append", help="Optional skill anchor for task auto-resolution")
    p_out.add_argument("--surface", choices=sorted(VALID_SURFACES))
    p_out.set_defaults(func=_cmd_outcome)

    p_res = sub.add_parser("resolve", parents=[common], help="Resolve task and outcome for a session")
    p_res.add_argument("--session", default=None, help="Session identifier")
    p_res.add_argument("--harness", default=None, help="Optional harness filter")
    p_res.add_argument("--cwd", default=None, help="Working directory for path anchor match")
    p_res.add_argument("--workspace", default=None, help="Paseo workspace ID for workspace anchor match")
    p_res.add_argument("--skill", action="append", help="Skill name for skill anchor match (repeatable)")
    p_res.add_argument("--surface", choices=sorted(VALID_SURFACES))
    p_res.set_defaults(func=_cmd_resolve)

    p_list = sub.add_parser("list", parents=[common], help="List configured business tasks")
    p_list.add_argument("--all", action="store_true", help="Include inactive tasks")
    p_list.set_defaults(func=_cmd_list)

    p_status = sub.add_parser("status", parents=[common], help="Show task telemetry status summary")
    p_status.set_defaults(func=_cmd_status)

    p_doc = sub.add_parser("doctor", parents=[common], help="Verify storage permissions, symlinks, schemas, and privacy")
    p_doc.set_defaults(func=_cmd_doctor)

    p_matrix = sub.add_parser("matrix", parents=[common], help="Show harness and surface compatibility")
    p_matrix.add_argument("--format", choices=("user", "engineering", "json"), default="user")
    p_matrix.set_defaults(func=_cmd_matrix)

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except TaskTelemetryError as exc:
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "error": str(exc), "code": exc.code}, ensure_ascii=True))
        else:
            print(f"error ({exc.code}): {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
