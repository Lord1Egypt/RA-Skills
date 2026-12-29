"""File B: every command, warning, error and output line of a run, one JSON record per line."""

from __future__ import annotations

import json
import os
import re
import shlex
import threading
from datetime import UTC, datetime
from pathlib import Path

from kudo.folders import make_private
from kudo.redact import Redactor

LONGEST_MESSAGE = 4_500
KEPT = 8_192  # characters of one line that are looked at
MARGIN = 1_000  # dropped at the end of a line that is longer: it could hold a part of a secret
FIELDS = (
    "event_id",
    "run_id",
    "attempt_id",
    "tool",
    "time",
    "target_id",
    "check_id",
    "level",
    "event_type",
    "message",
    "command",
    "exit_code",
    "duration",
    "raw",
)
# A word in brackets, or at the start of the line. [critical] in a result of Nuclei is a severity, not an error.
LEVELS = [
    (level, re.compile(rf"\[(?:{words})\]|^\W*(?:{words}):"))
    for level, words in (
        ("error", "ERR|ERRR|ERROR|FTL|FATAL|CRIT|CRITICAL|Error|error|Fatal|fatal"),
        ("warning", "WRN|WARN|WARNING|Warning|warning"),
        ("debug", "DBUG|DBG|DEBUG|VERB|VERBOSE|TRC|TRACE"),
    )
]


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def visible(text: str) -> str:
    """Control and invisible characters as codes, so that a tool's output can neither hide text nor move the cursor."""
    if text.isprintable():
        return text
    return "".join(c if c.isprintable() or c == "\t" else c.encode("unicode_escape").decode() for c in text)


def level_of(line: str) -> str:
    return next((level for level, pattern in LEVELS if pattern.search(line[:200])), "info")


class EventLog:
    """Several threads may write. Every record is on the disk before the next one starts."""

    def __init__(self, path: Path, run_id: str, redactor: Redactor, base: Path | None = None):
        self.path, self.run_id, self.redactor, self.base = path, run_id, redactor, base or path.parent
        self.lock = threading.Lock()
        make_private(path.parent)
        incomplete = self.repair()
        self.file = os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8")
        if incomplete:
            self.add(
                "note", "The last record was incomplete, because kudo was interrupted. It was removed.", level="warning"
            )

    def repair(self) -> bool:
        """Continues an existing log. Returns whether its last record had to be removed."""
        self.count = 0
        if not self.path.exists():
            return False
        content = self.path.read_bytes()
        complete = content[: content.rfind(b"\n") + 1]
        if complete:
            last = json.loads(complete.splitlines()[-1])
            self.count = int(last["event_id"].removeprefix("EV-"))
        if len(complete) == len(content):
            return False
        with self.path.open("r+b") as file:
            file.truncate(len(complete))
        return True

    def add(
        self,
        event_type: str,
        message: str = "",
        *,
        level: str | None = None,
        length: int | None = None,
        stream: str = "",
        command: list[str] | None = None,
        **fields: object,
    ) -> None:
        """length: the full length of a line of which only the start is given. stream: where a line comes from."""
        shown = self.redactor.mask_command(command) if command is not None else None
        message = message if shown is None else shlex.join(shown)
        whole = max(length or 0, len(message))
        missing, message = whole - LONGEST_MESSAGE, message[:KEPT]
        text = self.redactor.mask_line(message, stream) if stream else self.redactor.mask(message)
        text = visible(text[:-MARGIN] if whole > len(message) else text)
        if missing > 0:
            text = f"{text[:LONGEST_MESSAGE]} [{missing:,} characters more in the original]"
        record = {
            "run_id": self.run_id,
            "time": now(),
            "level": level or level_of(message),
            "event_type": event_type,
            "message": text,
            **fields,
        }
        record |= {name: visible(self.redactor.mask(one)) for name, one in fields.items() if isinstance(one, str)}
        if shown is not None:
            record["command"] = [visible(part) for part in shown]
        with self.lock:
            self.count += 1
            record["event_id"] = f"EV-{self.count:06}"
            kept = {name: record[name] for name in FIELDS if record.get(name) not in (None, "")}
            kept.setdefault("message", "")
            self.file.write(json.dumps(kept, ensure_ascii=False) + "\n")
            self.file.flush()

    def pointer(self, path: Path, line: int) -> str:
        inside = path.relative_to(self.base) if path.is_relative_to(self.base) else Path(path.name)
        return f"{inside}:{line}"
