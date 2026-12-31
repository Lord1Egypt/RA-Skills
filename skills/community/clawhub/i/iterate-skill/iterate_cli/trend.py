"""Project health history (``iterate trend``).

``iterate report`` answers "how healthy is this project *right now*?".  Before
this module existed that was the only answer the CLI could give: every run
recomputed the same document and threw the previous one away, so a team could
not answer the question they actually ask after a refactor or a dependency
bump — *is the project getting better or worse than last time?*

``iterate trend`` records a small snapshot of the same read-only report into an
append-only JSONL file (``.iterate/health.jsonl`` in the project root) and
renders the history as a timeline plus a latest-vs-previous diff:

* which doctor checks started failing since the previous snapshot,
* which ones were fixed,
* how the pass/warn/error counts and the overall health verdict moved.

Design constraints (they are part of the contract):

* **Read-only by default.** ``list`` never writes. Only ``record``, ``prune``
  and ``clear`` touch the file, and each says exactly what it did.
* **Idempotent recording.** A snapshot whose comparable fields equal the last
  one is *not* appended again (``--force`` overrides). Running ``record`` in a
  loop therefore cannot grow the file with duplicate rows.
* **Tolerant reads.** A hand-edited or truncated JSONL line is skipped and
  counted, never a traceback: history is diagnostic data, not a gate.
* **Advisory exit code.** ``list`` always returns 0 (like ``scan``/``next``);
  a bad *usage* (e.g. ``clear`` without ``--yes``) is exit 2.
* **One JSON document.** ``--json`` emits exactly one document on stdout;
  warnings go to stderr, matching every other command.

The snapshot deliberately stores the *failing checks* by name (``check ->
severity``) instead of the full finding messages: the diff needs stable
identifiers, and messages are re-derivable from the current code.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from iterate_cli import __version__
from iterate_cli.report import build_report
from iterate_cli.tui import tui

#: Snapshot schema version. Bump when a stored field changes meaning; readers
#: keep accepting older rows (they only require the keys they render).
SCHEMA_VERSION = 1

#: Directory (relative to the project root) holding iterate's local state.
#: It matches the directory the dsh plugin already uses in a project, so the
#: ecosystem keeps one local-state location instead of two.
TREND_DIR = ".iterate"

#: Append-only history file, one JSON snapshot per line.
TREND_FILENAME = "health.jsonl"

#: How many snapshots ``list`` renders when ``--limit`` is not given.
DEFAULT_LIMIT = 20

#: Hard cap enforced by ``record``: older rows are dropped so a long-lived
#: project cannot grow the file without bound. ``prune --keep`` uses the same
#: ceiling as its default.
MAX_ENTRIES = 500

#: Fields that define "the project changed" for idempotent recording. The
#: timestamp and skill version are deliberately excluded: re-running the same
#: check after an upgrade is not a health change.
_DIGEST_FIELDS = (
    "health",
    "passed",
    "warnings",
    "errors",
    "blocking",
    "drift",
    "onboarded",
    "config_error",
    "dimensions",
    "features",
    "failing_checks",
)


def trend_path(project_root: Path) -> Path:
    """Return the history file path for ``project_root``."""
    return project_root / TREND_DIR / TREND_FILENAME


def _canonical(value: Any) -> str:
    """Stable JSON encoding used for hashing (sorted keys, no whitespace)."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(snapshot: dict[str, Any]) -> str:
    """Hash the comparable fields of ``snapshot`` (ignores timestamp/version)."""
    payload = {key: snapshot.get(key) for key in _DIGEST_FIELDS}
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


def _utc_now(now: datetime | None = None) -> datetime:
    """Return ``now`` normalised to UTC (defaults to the current time)."""
    return (now or datetime.now(timezone.utc)).astimezone(timezone.utc)


def _failing_checks(report: dict[str, Any]) -> dict[str, str]:
    """Extract ``{check: severity}`` for every non-ok doctor finding.

    A check can emit more than one finding; the highest severity wins so a
    check that gained an error is reported as an error, not silently kept as
    its previous warning.
    """
    result: dict[str, str] = {}
    doctor = report.get("doctor")
    findings = doctor.get("findings") if isinstance(doctor, dict) else None
    if not isinstance(findings, list):
        return result
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        severity = str(finding.get("severity") or "")
        check = str(finding.get("check") or "")
        if severity == "ok" or not check:
            continue
        if result.get(check) != "error":
            result[check] = severity
    return result


def build_snapshot(project_root: Path, *, now: datetime | None = None) -> dict[str, Any]:
    """Build one snapshot from the same data ``iterate report`` renders.

    Args:
        project_root: Project root directory.
        now: Timestamp override for deterministic tests.

    Returns:
        A JSON-serialisable snapshot. ``digest`` is the idempotency key.
    """
    report = build_report(project_root, now=now)
    summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
    config = report.get("config") if isinstance(report.get("config"), dict) else {}
    dimensions = config.get("dimensions")
    if not isinstance(dimensions, list):
        dimensions = []
    features = report.get("features")
    if not isinstance(features, list):
        features = []

    snapshot: dict[str, Any] = {
        "schema": SCHEMA_VERSION,
        "recorded_at": _utc_now(now).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "skill_version": __version__,
        "health": str(summary.get("health") or "unknown"),
        "passed": int(summary.get("passed") or 0),
        "warnings": int(summary.get("warnings") or 0),
        "errors": int(summary.get("errors") or 0),
        "blocking": bool(summary.get("blocking")),
        "drift": str(report.get("drift") or "unknown"),
        "onboarded": bool(report.get("onboarded")),
        "config_error": bool(report.get("config_error")),
        "dimensions": sorted(str(item) for item in dimensions),
        "features": sorted(str(item) for item in features),
        "failing_checks": _failing_checks(report),
    }
    snapshot["digest"] = _digest(snapshot)
    return snapshot


def _valid_entry(value: Any) -> bool:
    """Whether a parsed JSONL row has the minimum shape this module renders."""
    return (
        isinstance(value, dict)
        and isinstance(value.get("recorded_at"), str)
        and isinstance(value.get("health"), str)
        and isinstance(value.get("passed"), int)
        and isinstance(value.get("warnings"), int)
        and isinstance(value.get("errors"), int)
    )


def load_entries(project_root: Path) -> tuple[list[dict[str, Any]], int]:
    """Read the history file, tolerating missing files and corrupt lines.

    Args:
        project_root: Project root directory.

    Returns:
        ``(entries, skipped)`` where ``entries`` is oldest-first and ``skipped``
        counts lines that were not valid snapshots. A missing file is
        ``([], 0)``; an unreadable file raises ``OSError`` so the caller can
        report an actionable error instead of pretending history is empty.
    """
    path = trend_path(project_root)
    if path.parent.exists() and not path.parent.is_dir():
        # `.iterate` exists but is a file: without this, `list` would render an
        # empty history and tell the user to `record`, which then fails with a
        # raw "Not a directory" from the OS.
        raise OSError(f"{path.parent} exists but is not a directory")
    if not path.is_file():
        return [], 0
    text = path.read_text(encoding="utf-8", errors="replace")
    entries: list[dict[str, Any]] = []
    skipped = 0
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            skipped += 1
            continue
        if _valid_entry(value):
            entries.append(value)
        else:
            skipped += 1
    return entries, skipped


def _atomic_rewrite(path: Path, entries: list[dict[str, Any]]) -> None:
    """Rewrite ``path`` atomically with ``entries`` (one JSON object per line)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(_canonical(entry) + "\n" for entry in entries)
    tmp = path.with_name(f"{path.name}.tmp-{os.getpid()}")
    try:
        tmp.write_text(body, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def append_snapshot(project_root: Path, snapshot: dict[str, Any]) -> Path:
    """Append ``snapshot`` as one JSON line and return the history path.

    The write is a single ``write`` of a complete line on an ``O_APPEND``
    handle, so two processes recording at once cannot interleave bytes inside
    a row. Rows beyond :data:`MAX_ENTRIES` are trimmed afterwards (best effort:
    a trim failure leaves the just-recorded row in place).
    """
    path = trend_path(project_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = _canonical(snapshot) + "\n"
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        entries, _skipped = load_entries(project_root)
        if len(entries) > MAX_ENTRIES:
            _atomic_rewrite(path, entries[-MAX_ENTRIES:])
    except OSError:
        # The row is already durable; trimming is housekeeping, not the record.
        pass
    return path


def compare(previous: dict[str, Any] | None, current: dict[str, Any]) -> dict[str, Any]:
    """Compute the latest-vs-previous delta for rendering and ``--json``."""
    current_failures = current.get("failing_checks")
    if not isinstance(current_failures, dict):
        current_failures = {}
    previous_failures = (
        previous.get("failing_checks") if isinstance(previous, dict) else None
    )
    if not isinstance(previous_failures, dict):
        previous_failures = {}

    new_failures = sorted(set(current_failures) - set(previous_failures))
    resolved = sorted(set(previous_failures) - set(current_failures))
    escalated = sorted(
        check
        for check in set(current_failures) & set(previous_failures)
        if previous_failures.get(check) != current_failures.get(check)
        and current_failures.get(check) == "error"
    )

    if previous is None:
        return {
            "available": False,
            "health": {"from": None, "to": current.get("health")},
            "passed": 0,
            "warnings": 0,
            "errors": 0,
            "new_failures": [],
            "resolved": [],
            "escalated": [],
            "regression": False,
        }

    def _delta(key: str) -> int:
        try:
            return int(current.get(key) or 0) - int(previous.get(key) or 0)
        except (TypeError, ValueError):
            return 0

    health_from = str(previous.get("health") or "unknown")
    health_to = str(current.get("health") or "unknown")
    errors_delta = _delta("errors")
    warnings_delta = _delta("warnings")
    regression = bool(new_failures or escalated or errors_delta > 0) or (
        health_from in {"healthy", "warnings"} and health_to == "errors"
    )
    return {
        "available": True,
        "health": {"from": health_from, "to": health_to},
        "passed": _delta("passed"),
        "warnings": warnings_delta,
        "errors": errors_delta,
        "new_failures": new_failures,
        "resolved": resolved,
        "escalated": escalated,
        "regression": regression,
    }


def build_trend_payload(
    project_root: Path,
    *,
    limit: int = DEFAULT_LIMIT,
) -> dict[str, Any]:
    """Collect the history and the latest delta into one JSON-ready dict."""
    entries, skipped = load_entries(project_root)
    limit = max(limit, 1)
    shown = entries[-limit:]
    latest = entries[-1] if entries else None
    previous = entries[-2] if len(entries) > 1 else None
    delta = compare(previous, latest) if latest is not None else None
    return {
        "ok": True,
        "command": "trend",
        "project": str(project_root),
        "history_file": str(trend_path(project_root)),
        "schema": SCHEMA_VERSION,
        "entries": shown,
        "latest": latest,
        "delta": delta,
        "summary": {
            "count": len(entries),
            "shown": len(shown),
            "skipped": skipped,
            "limit": limit,
            "max_entries": MAX_ENTRIES,
        },
        "next_actions": _next_actions(entries),
    }


def _next_actions(entries: list[dict[str, Any]]) -> list[str]:
    """Actionable follow-ups for the payload (mirrors ``status``/``next``)."""
    if not entries:
        return ["iterate trend record"]
    actions: list[str] = []
    latest = entries[-1]
    if str(latest.get("health")) == "errors":
        actions.append("iterate doctor")
    if latest.get("config_error"):
        actions.append("iterate doctor --fix")
    return actions


def _entry_line(entry: dict[str, Any]) -> str:
    """Render one snapshot as a fixed-column timeline row."""
    recorded = str(entry.get("recorded_at") or "")
    # "2026-11-30T08:00:00Z" -> "2026-11-30 08:00": the time is what tells two
    # same-day snapshots apart, and a fixed width keeps the columns aligned.
    stamp = recorded[:16].replace("T", " ") if len(recorded) >= 16 else recorded
    version = str(entry.get("skill_version") or "?")
    health = str(entry.get("health") or "unknown")
    return (
        f"{stamp:<16}  {version:<8}  {health:<8}  "
        f"{int(entry.get('passed') or 0):>3} pass  "
        f"{int(entry.get('warnings') or 0):>3} warn  "
        f"{int(entry.get('errors') or 0):>3} err"
    )


def _signed(value: int) -> str:
    """Format a delta as ``+2`` / ``-1`` / ``0``."""
    return f"{value:+d}" if value else "0"


def render_trend(payload: dict[str, Any], *, json_output: bool = False) -> int:
    """Render a trend payload and return the exit code (always 0 for reads)."""
    summary = payload.get("summary") or {}
    entries = payload.get("entries") or []
    skipped = int(summary.get("skipped") or 0)
    if skipped:
        # Emit on stderr in BOTH modes: a script consuming the JSON document
        # still needs to know that rows were ignored, and stdout stays pure.
        tui.warning(
            f"skipped {skipped} corrupt line(s) in the history file "
            "(they are ignored; `iterate trend clear --yes` starts over)"
        )
    if json_output:
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
        return 0

    tui.intro("Iterate Skill — Health Trend", "项目健康度历史 / Project health history")
    tui.key_value("Project", str(payload.get("project") or ""))
    tui.key_value(
        "History",
        f"{payload.get('history_file')}  ({summary.get('count', 0)} snapshot(s))",
    )

    if not entries:
        tui.section("Timeline / 时间线")
        tui.hint("(no snapshots yet / 还没有快照)", indent=4)
        tui.hint(
            "Run `iterate trend record` to save the first snapshot. "
            "In CI, add it after `iterate report`.",
            indent=4,
        )
        return 0

    tui.section("Timeline / 时间线")
    for entry in entries:
        tui.bullet(_entry_line(entry), indent=4)

    delta = payload.get("delta")
    if isinstance(delta, dict) and delta.get("available"):
        tui.section("Latest vs previous / 与上次对比")
        health = delta.get("health") or {}
        transition = f"{health.get('from')} → {health.get('to')}"
        if delta.get("regression"):
            tui.warning(f"Health: {transition}  (regression)", indent=4)
        elif health.get("from") != health.get("to"):
            tui.success(f"Health: {transition}  (improved)", indent=4)
        else:
            tui.key_value("Health", f"{transition}  (unchanged)", indent=4)
        tui.key_value(
            "Counts",
            f"pass {_signed(int(delta.get('passed') or 0))}  "
            f"warn {_signed(int(delta.get('warnings') or 0))}  "
            f"err {_signed(int(delta.get('errors') or 0))}",
            indent=4,
        )
        new_failures = list(delta.get("new_failures") or [])
        escalated = list(delta.get("escalated") or [])
        resolved = list(delta.get("resolved") or [])
        if new_failures or escalated:
            label = ", ".join(
                [f"{check} (new)" for check in new_failures]
                + [f"{check} (worse)" for check in escalated]
            )
            tui.warning(f"New failures: {label}", indent=4)
        if resolved:
            tui.success(f"Resolved: {', '.join(resolved)}", indent=4)
        if not (new_failures or escalated or resolved):
            tui.hint("No check changed state.", indent=4)

    actions = payload.get("next_actions") or []
    if actions:
        tui.section("Next / 下一步")
        for action in actions:
            tui.command(str(action), indent=4)
    return 0


def record(
    project_root: Path,
    *,
    force: bool = False,
    now: datetime | None = None,
    json_output: bool = False,
) -> int:
    """Record one snapshot unless it duplicates the latest one.

    Returns 0 for both "recorded" and "unchanged" (idempotent by design); a
    write failure returns 1 with an actionable message.
    """
    try:
        snapshot = build_snapshot(project_root, now=now)
    except Exception as exc:  # noqa: BLE001 - report, never traceback
        message = f"could not build a health snapshot: {exc}"
        _fail(message, json_output)
        return 1

    try:
        entries, _skipped = load_entries(project_root)
        previous = entries[-1] if entries else None
        unchanged = (
            not force
            and previous is not None
            and previous.get("digest") == snapshot.get("digest")
        )
        if unchanged:
            payload = {
                "ok": True,
                "command": "trend record",
                "status": "unchanged",
                "project": str(project_root),
                "history_file": str(trend_path(project_root)),
                "entry": snapshot,
                "previous": previous,
                "count": len(entries),
            }
            if json_output:
                print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
            else:
                tui.success(
                    "No health change since the last snapshot; nothing recorded "
                    "(use `iterate trend record --force` to record anyway)."
                )
                tui.key_value(
                    "Last", str(previous.get("recorded_at") or ""), indent=2
                )
            return 0

        path = append_snapshot(project_root, snapshot)
        # Report the count actually stored: append_snapshot trims history to
        # MAX_ENTRIES and drops unreadable/corrupt lines, so len(entries)+1
        # overstates the real snapshot number once history is full.
        try:
            stored_entries, _stored_skipped = load_entries(project_root)
            stored_count = len(stored_entries)
        except OSError:
            stored_count = len(entries) + 1
        payload = {
            "ok": True,
            "command": "trend record",
            "status": "recorded",
            "project": str(project_root),
            "history_file": str(path),
            "entry": snapshot,
            "previous": previous,
            "count": stored_count,
        }
        if json_output:
            print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
        else:
            tui.success(
                f"Recorded snapshot #{stored_count} "
                f"(health: {snapshot['health']}) → {path}"
            )
        return 0
    except OSError as exc:
        _fail(f"could not write {trend_path(project_root)}: {exc}", json_output)
        return 1


def prune(project_root: Path, keep: int, *, json_output: bool = False) -> int:
    """Keep the newest ``keep`` snapshots and drop the rest."""
    if keep < 1:
        _fail("--keep must be at least 1", json_output, code=2)
        return 2
    try:
        entries, skipped = load_entries(project_root)
        removed = max(0, len(entries) - keep)
        if removed:
            _atomic_rewrite(trend_path(project_root), entries[-keep:])
    except OSError as exc:
        _fail(f"could not rewrite {trend_path(project_root)}: {exc}", json_output)
        return 1
    payload = {
        "ok": True,
        "command": "trend prune",
        "project": str(project_root),
        "history_file": str(trend_path(project_root)),
        "removed": removed,
        "kept": min(len(entries), keep),
        "skipped": skipped,
    }
    if json_output:
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
    else:
        tui.success(
            f"Pruned {removed} snapshot(s); kept the newest {min(len(entries), keep)}."
        )
    return 0


def clear(project_root: Path, *, yes: bool, json_output: bool = False) -> int:
    """Delete the history file. Refuses without ``yes`` (exit 2)."""
    entries, _skipped = load_entries(project_root)
    if not yes:
        message = (
            f"refusing to delete {len(entries)} snapshot(s); "
            "re-run with `iterate trend clear --yes`"
        )
        _fail(message, json_output, code=2)
        return 2
    path = trend_path(project_root)
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        _fail(f"could not delete {path}: {exc}", json_output)
        return 1
    payload = {
        "ok": True,
        "command": "trend clear",
        "project": str(project_root),
        "history_file": str(path),
        "removed": len(entries),
    }
    if json_output:
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
    else:
        tui.success(f"Cleared {len(entries)} snapshot(s) from {path}.")
    return 0


def _fail(message: str, json_output: bool, *, code: int = 1) -> None:
    """Emit a failure in the format the caller asked for."""
    if json_output:
        print(json.dumps({"error": message}, ensure_ascii=False))
    tui.error(message)


def run_trend(
    project_root: Path,
    action: str | None = None,
    *,
    limit: int = DEFAULT_LIMIT,
    keep: int | None = None,
    force: bool = False,
    yes: bool = False,
    json_output: bool = False,
) -> int:
    """Dispatch ``iterate trend <action>`` and return the exit code."""
    verb = (action or "list").strip().lower()
    if verb == "list":
        try:
            payload = build_trend_payload(project_root, limit=limit)
        except OSError as exc:
            _fail(
                f"could not read {trend_path(project_root)}: {exc} "
                "(check permissions, or `iterate trend clear --yes` to start over)",
                json_output,
            )
            return 1
        return render_trend(payload, json_output=json_output)
    if verb == "record":
        return record(project_root, force=force, json_output=json_output)
    if verb == "prune":
        return prune(
            project_root,
            keep=MAX_ENTRIES if keep is None else keep,
            json_output=json_output,
        )
    if verb == "clear":
        try:
            return clear(project_root, yes=yes, json_output=json_output)
        except OSError as exc:
            _fail(f"could not read {trend_path(project_root)}: {exc}", json_output)
            return 1
    _fail(
        f"unknown trend action '{action}' (expected list, record, prune or clear)",
        json_output,
        code=2,
    )
    return 2
